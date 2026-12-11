"""Lógica completa do Módulo 4: Time Agno (Planejador, Professor, Avaliador) e extração verificada."""

import json
import re
import uuid
from typing import Callable, Optional, TypeVar, Union

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.base import Model
from agno.team import Team
from pydantic import ValidationError

from carreira_contratos import Curriculo, Exercicio, Lacunas, PlanoEstudos, RegistroProgresso
from carreira_contratos.modelos import TipoExercicio

from .calculos import MODULO, montar_plano, montar_progresso
from .fidelidade import verificar_plano, verificar_progresso
from .modelos import AvaliacaoExercicio, RascunhoPlano, RascunhoProgresso
from .sandbox import (
    executar_codigo_python,
    executar_python_isolado,
    executar_sql_em_memoria,
    executar_sql_memoria,
)

ID_TIME_TUTOR = "tutor-estudos-time"
ID_AGENTE_PLANEJADOR = "tutor-planejador"
ID_AGENTE_PROFESSOR = "tutor-professor"
ID_AGENTE_AVALIADOR = "tutor-avaliador"

REGRAS_GERAIS = [
    "Responda sempre em português do Brasil, com clareza e rigor técnico.",
    "Use apenas as lacunas e o currículo presentes no estado da sessão; nunca atribua ao formando conhecimentos, experiências ou resultados que ele não demonstrou.",
    "Uma habilidade só pode ser considerada adquirida quando houver evidência concreta registrada (exercícios corrigidos corretamente ou projeto concluído).",
    "Se não tiver certeza sobre algum detalhe técnico, diga explicitamente ao formando em vez de inventar.",
]

T = TypeVar("T")


class ErroFidelidade(RuntimeError):
    def __init__(self, problemas: list[str]):
        super().__init__("; ".join(problemas))
        self.problemas = problemas


class SessaoInexistente(KeyError):
    pass


def _contexto(lacunas: Lacunas, curriculo: Curriculo) -> str:
    return "\n".join([
        "Lacunas do formando (JSON):",
        lacunas.model_dump_json(exclude={"cabecalho"}),
        "Currículo do formando (JSON):",
        curriculo.model_dump_json(exclude={"cabecalho"}),
    ])


def _extrair_tool_calls_embutidos(
    texto: Optional[str],
    nomes_validos: set[str],
) -> tuple[Optional[str], list[dict]]:
    """Extrai chamadas de tool vazadas como JSON no texto (comum em modelos locais no Ollama).

    Suporta todos os formatos que o `qwen2.5` / `llama` costumam emitir quando erram o delimitador nativo:
    1. `{"name": "tool", "arguments": {...}}` ou `{"function": {"name": "tool", "arguments": {...}}}` (com ou sem ```json)
    2. `tool_name {"arg1": ...}` ou `tool_name({"arg1": ...})` (nome da tool fora das chaves!)
    """
    if not texto or not nomes_validos or "{" not in texto:
        return texto, []

    decodificador = json.JSONDecoder()
    chamadas: list[dict] = []
    intervalos: list[tuple[int, int]] = []
    pos = 0
    n = len(texto)

    # Regex para capturar prefixo `nome_da_tool` (opcionalmente com crases/parênteses/dois-pontos) logo antes de `{`
    padrao_prefixo = re.compile(
        r"(?:```(?:json)?\s*)?`?(" + "|".join(re.escape(nm) for nm in sorted(nomes_validos, key=len, reverse=True)) + r")`?[\s:(]*$"
    )

    while pos < n:
        idx = texto.find("{", pos)
        if idx == -1:
            break
        try:
            obj, fim = decodificador.raw_decode(texto, idx)
        except json.JSONDecodeError:
            pos = idx + 1
            continue

        if isinstance(obj, dict):
            ini_bloco, fim_bloco = idx, fim
            nome: Optional[str] = None
            args: object = None

            # Formato 1: {"name": "...", "arguments": {...}} ou {"function": {...}}
            fn = obj.get("function") if isinstance(obj.get("function"), dict) else obj
            cand_nome = fn.get("name")
            if isinstance(cand_nome, str) and cand_nome in nomes_validos:
                cand_args = fn.get("arguments") if "arguments" in fn else fn.get("parameters")
                if isinstance(cand_args, (dict, str)):
                    nome, args = cand_nome, cand_args
                else:
                    # Caso {"name": "delegate_task_to_member", "member_id": "...", "task": "..."}
                    resto = {k: v for k, v in fn.items() if k != "name"}
                    if resto:
                        nome, args = cand_nome, resto

            # Formato 2: `delegate_task_to_member {"member_id": "...", "task": "..."}`
            if nome is None:
                m_pref = padrao_prefixo.search(texto[pos:idx])
                if m_pref:
                    nome = m_pref.group(1)
                    ini_bloco = pos + m_pref.start()
                    # Desembrulha se vier `delegate_task_to_member {"arguments": {...}}`
                    args = obj.get("arguments") if isinstance(obj.get("arguments"), (dict, str)) and len(obj) == 1 else obj

            if nome is not None and isinstance(args, (dict, str)):
                args_str = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
                chamadas.append({
                    "id": str(uuid.uuid4()),
                    "type": "function",
                    "function": {"name": nome, "arguments": args_str},
                })
                antes = texto[:ini_bloco].rstrip()
                for cerca in ("```json", "```"):
                    if antes.endswith(cerca):
                        ini_bloco = len(antes) - len(cerca)
                        break
                depois = texto[fim_bloco:]
                depois_strip = depois.lstrip()
                if depois_strip.startswith(")"):
                    consumido = len(depois) - len(depois_strip) + 1
                    fim_bloco += consumido
                    depois = texto[fim_bloco:]
                    depois_strip = depois.lstrip()
                if depois_strip.startswith("```"):
                    consumido = len(depois) - len(depois_strip) + 3
                    fim_bloco += consumido
                intervalos.append((ini_bloco, fim_bloco))
                pos = fim_bloco
                continue
        pos = idx + 1

    if not chamadas:
        return texto, []

    partes: list[str] = []
    cursor = 0
    for ini_b, fim_b in intervalos:
        partes.append(texto[cursor:ini_b])
        cursor = fim_b
    partes.append(texto[cursor:])
    limpo = "".join(partes).strip()
    return (limpo or None), chamadas


def _nomes_tools(tools: Optional[list]) -> set[str]:
    nomes: set[str] = set()
    for t in tools or []:
        if isinstance(t, dict):
            fn = t.get("function")
            nome = fn.get("name") if isinstance(fn, dict) else t.get("name")
            if isinstance(nome, str):
                nomes.add(nome)
        elif hasattr(t, "name") and isinstance(t.name, str):
            nomes.add(t.name)
    return nomes


def _registrar_mensagem_atual(run_input, run_context) -> None:
    """Guarda a mensagem literal do formando no `run_context` para injetá-la nas delegações do turno."""
    texto = getattr(run_input, "input_content", None)
    if texto is not None and run_context is not None:
        if run_context.metadata is None:
            run_context.metadata = {}
        run_context.metadata["_mensagem_atual_formando"] = str(texto)


def _injetar_mensagem_atual_na_delegacao(name: str, func: Callable, args: dict, run_context=None):
    """Garante que o membro delegado receba literalmente a mensagem/código enviado pelo formando neste turno.

    Em modelos locais menores (como `qwen2.5:7b`), o coordenador frequentemente resume `task` como
    'Corrigir o código enviado pelo aluno' sem copiar o código, fazendo o Avaliador não ver a submissão
    (que ainda não entrou no `team_history_context` finalizado) ou confundir com exemplos anteriores.
    Nota: no Agno 3.2, `execute_entrypoint` lê `self.arguments` in-place, portanto mutamos `args` diretamente.
    """
    if name == "delegate_task_to_member" and isinstance(args, dict) and run_context is not None:
        meta = getattr(run_context, "metadata", None) or {}
        msg_atual = (meta.get("_mensagem_atual_formando") or "").strip()
        tarefa = str(args.get("task") or "")
        if msg_atual and msg_atual not in tarefa:
            args["task"] = (
                f"{tarefa}\n\n"
                f"<mensagem_atual_do_aluno>\n{msg_atual}\n</mensagem_atual_do_aluno>"
            )
    return func(**args)


def _resolver_modelo(modelo: Union[Model, str]) -> Union[Model, str]:
    """Para modelos locais Ollama, amplia `num_ctx` e recupera tool calls vazadas em texto/markdown."""
    if isinstance(modelo, str) and modelo.startswith("ollama:"):
        from agno.models.ollama import Ollama

        class OllamaResiliente(Ollama):
            def _recuperar_em_resposta(self, resp, nomes: set[str]):
                if not resp.tool_calls and resp.content:
                    limpo, recuperadas = _extrair_tool_calls_embutidos(resp.content, nomes)
                    if recuperadas:
                        resp.content = limpo
                        resp.tool_calls = recuperadas
                # Quando há chamada de delegação ao membro, descarta qualquer texto que o coordenador
                # tenha escrito antes/junto com a tool call (evita aula/plano duplicado e "Vou delegar...").
                if resp.tool_calls:
                    eh_delegacao = any(
                        (tc.get("function") or {}).get("name") == "delegate_task_to_member"
                        for tc in resp.tool_calls
                        if isinstance(tc, dict)
                    )
                    if eh_delegacao:
                        resp.content = None
                    elif resp.content:
                        limpo, _ = _extrair_tool_calls_embutidos(resp.content, nomes)
                        resp.content = limpo
                return resp

            def invoke(self, *args, tools=None, **kwargs):
                resp = super().invoke(*args, tools=tools, **kwargs)
                return self._recuperar_em_resposta(resp, _nomes_tools(tools))

            async def ainvoke(self, *args, tools=None, **kwargs):
                resp = await super().ainvoke(*args, tools=tools, **kwargs)
                return self._recuperar_em_resposta(resp, _nomes_tools(tools))

            def invoke_stream(self, messages, assistant_message, *args, tools=None, **kwargs):
                # Quando há tools ativas (ex.: coordenador do Team ou Avaliador), bufferiza a chamada
                # do Ollama para impedir que blocos ```json {"name": ...}``` sejam transmitidos à UI
                # antes da extração/execução da ferramenta.
                if tools:
                    yield self.invoke(messages=messages, assistant_message=assistant_message, tools=tools, **kwargs)
                else:
                    yield from super().invoke_stream(
                        messages=messages, assistant_message=assistant_message, tools=tools, **kwargs
                    )

            async def ainvoke_stream(self, messages, assistant_message, *args, tools=None, **kwargs):
                if tools:
                    yield await self.ainvoke(
                        messages=messages, assistant_message=assistant_message, tools=tools, **kwargs
                    )
                else:
                    async for delta in super().ainvoke_stream(
                        messages=messages, assistant_message=assistant_message, tools=tools, **kwargs
                    ):
                        yield delta

        return OllamaResiliente(id=modelo.split(":", 1)[1], options={"num_ctx": 8192})
    return modelo


class ServicoTutor:
    def __init__(
        self,
        modelo: Union[Model, str],
        db: SqliteDb,
        telemetria: bool = False,
        tentativas_fidelidade: int = 2,
        timeout_sandbox: int = 5,
        usuario_agentos: Optional[str] = None,
    ):
        self.tentativas_fidelidade = tentativas_fidelidade
        self.timeout_sandbox = timeout_sandbox
        self.usuario_agentos = usuario_agentos
        modelo_resolvido = _resolver_modelo(modelo)

        # retries + exponential_backoff tratam HTTP 429 e falhas transitórias do provedor
        comum = dict(
            model=modelo_resolvido,
            telemetry=telemetria,
            retries=3,
            delay_between_retries=5,
            exponential_backoff=True,
        )

        # ---------------------------------------- 3 agentes especializados (Caderno M4, seção 7)

        self.planejador = Agent(
            id=ID_AGENTE_PLANEJADOR,
            name="Agente Planejador",
            role="Conduz o diagnóstico inicial, monta o plano de estudos priorizado com pré-requisitos e adapta o plano ao desempenho.",
            instructions=[
                "F1 (Diagnóstico): quando o formando ainda NÃO respondeu às perguntas de diagnóstico, faça APENAS 3 a 5 perguntas rápidas de diagnóstico (e confirme a disponibilidade semanal se ainda não foi dita) e PARE para aguardar as respostas — NÃO monte o plano antes de o formando responder.",
                "F2 (Plano): assim que o formando responder ao diagnóstico, monte o plano de estudos (se houver `lacunas` no estado da sessão, crie tópicos apenas para elas priorizando prioridade alta; se for sessão livre sem `lacunas`, monte sobre os temas pedidos pelo aluno), respeitando pré-requisitos, objetivos, atividades e carga horária realista, e pergunte se pode iniciar a Aula 1.",
                "F5 (Adaptação): quando o formando tiver baixo desempenho (< 70%) em um tópico, proponha uma sessão extra de revisão e registre o ajuste; quando dominar rápido, permita avançar.",
                "F6 (Projetos práticos): sugira projetos práticos que gerem evidências reais para o portfólio/currículo.",
            ] + REGRAS_GERAIS,
            **comum,
        )

        self.professor = Agent(
            id=ID_AGENTE_PROFESSOR,
            name="Agente Professor",
            role="Dá aulas didáticas completas em texto no chat sobre os tópicos do plano, com exemplos, analogias e trechos de código.",
            instructions=[
                "F3 (Aulas em sessões): ensine todo o conteúdo da aula DIRETAMENTE AQUI NO CHAT em texto/markdown, adaptado ao nível do formando, com exemplos concretos, analogias e trechos de código.",
                "PROIBIDO inventar recursos externos inexistentes: NUNCA mencione videoaulas, links externos fictícios ('[Link da Videoaula]', '[Link da Leitura]'), envio de e-mail, screenshots ou imagens. Tudo deve poder ser lido e respondido por texto/código aqui mesmo na conversa.",
                "F6 (Projetos práticos): relacione a explicação com situações reais de mercado e projetos de portfólio.",
                "Ao final da aula, proponha 1 exercício prático curto (que possa ser respondido em texto ou código no chat) e PARE IMEDIATAMENTE para aguardar a resposta do aluno — NUNCA responda ao exercício pelo aluno.",
            ] + REGRAS_GERAIS,
            **comum,
        )

        self.avaliador = Agent(
            id=ID_AGENTE_AVALIADOR,
            name="Agente Avaliador",
            role="Aplica exercícios (objetivos, discursivos e de código), executa código Python/SQL na sandbox isolada, corrige com feedback e registra evidências.",
            instructions=[
                "F4 (Exercícios e correção): avalie EXCLUSIVAMENTE o conteúdo dentro de `<mensagem_atual_do_aluno>` (quando o aluno estiver respondendo a um exercício) ou proponha um novo exercício em texto/código alinhado ao tópico atual (quando solicitado).",
                "NUNCA invente que o aluno enviou outro código ou resposta diferente do que está literalmente em `<mensagem_atual_do_aluno>`.",
                "REGRA ANTI-AUTO-RESPOSTA: se o aluno ainda não resolveu o exercício (por exemplo, disse apenas 'terminei', 'pronto' ou enviou resposta incompleta/incorreta), dê o feedback ou reapresente o enunciado em texto e PARE IMEDIATAMENTE para aguardar a tentativa dele. NUNCA simule a resposta do aluno na mesma mensagem, NUNCA entregue o gabarito resolvido como se o aluno tivesse feito e NUNCA aprove e avance para a próxima aula no mesmo turno de um erro.",
                "PROIBIDO pedir screenshots, desenhos externos ou links: todo exercício deve ser respondido em texto ou código diretamente no chat.",
                "Use `executar_codigo_python` SOMENTE quando o código em `<mensagem_atual_do_aluno>` for Python (`.py`).",
                "Use `executar_sql_em_memoria` SOMENTE quando a resposta em `<mensagem_atual_do_aluno>` for uma consulta SQL (`SELECT`/`WITH`).",
                "Para HTML, CSS, DAX ou respostas discursivas/objetivas, NUNCA chame `executar_codigo_python` nem `executar_sql_em_memoria`: faça a revisão técnica diretamente inspecionando as tags/sintaxe/conceitos.",
                "F7 (Progresso com evidências): comece seu retorno com um veredito claro ('Veredito: Correto' ou 'Veredito: Incorreto'), dê feedback construtivo sobre o que o formando escreveu e só indique habilidade adquirida quando houver evidência comprovada.",
            ] + REGRAS_GERAIS,
            tools=[executar_codigo_python, executar_sql_em_memoria],
            tool_call_limit=1,
            **comum,
        )

        # ---------------------------------------- Time coordenador com memória em SQLite (F8)

        self.time = Team(
            id=ID_TIME_TUTOR,
            name="Tutor de estudos",
            members=[self.planejador, self.professor, self.avaliador],
            db=db,
            respond_directly=True,
            description=(
                "Time de tutoria do Módulo 4 (Planejador, Professor e Avaliador) que transforma "
                "as lacunas do formando em plano de estudos, aulas, exercícios corrigidos e registro de progresso."
            ),
            instructions=[
                "Você roteia cada mensagem do aluno diretamente para UM dos 3 especialistas usando `delegate_task_to_member` (a resposta do especialista vai direto para o aluno):",
                "1. Primeiro contato, diagnóstico inicial, criação ou adaptação do plano de estudos → `tutor-planejador`.",
                "2. Pedido para começar/continuar uma aula, aviso de que concluiu uma leitura/etapa teórica ('terminei', 'pronto', 'pode avançar') sem código/resposta de exercício, ou dúvida teórica → `tutor-professor`.",
                "3. Pedido explícito de exercício ou envio efetivo de código/resposta de exercício para correção → `tutor-avaliador`.",
                "Use as lacunas e o currículo salvos em `session_state` quando existirem; em sessão livre sem `session_state`, passe na `task` o tema, o nome e a disponibilidade informados pelo aluno.",
                "NUNCA escreva texto próprio antes ou junto com `delegate_task_to_member`: apenas chame `delegate_task_to_member` imediatamente.",
                "Na retomada de sessão (F8), delegue ao especialista adequado pedindo para relembrar brevemente onde o formando parou.",
            ] + REGRAS_GERAIS,
            pre_hooks=[_registrar_mensagem_atual],
            tool_hooks=[_injetar_mensagem_atual_na_delegacao],
            add_session_state_to_context=True,
            add_history_to_context=True,
            num_history_runs=15,
            add_team_history_to_members=True,
            share_member_interactions=True,
            tool_call_limit=1,
            **comum,
        )

        # ---------------------------------------- Extratores estruturados + avaliador avulso

        self.extrator_plano = Agent(
            name="Extrator do plano de estudos",
            instructions=[
                "Leia as lacunas, o currículo e a conversa da tutoria e extraia o RascunhoPlano estruturado.",
                "No campo `habilidade` de CADA tópico, copie o NOME EXATO de uma habilidade listada no JSON de `lacunas` (ex.: 'Power BI', 'Apache Airflow', 'SQL', 'Django', 'Git'), SEM adicionar prefixos como 'Introdução a' ou 'Projeto prático de'; coloque a descrição do assunto no campo `titulo`.",
                "Garanta que TODA lacuna com `prioridade == 'alta'` tenha pelo menos um tópico.",
                "Informe em `horas_semanais` a disponibilidade semanal do formando (ex.: 6.0), e NUNCA a soma das horas dos tópicos.",
                "Informe em `horas_estimadas` de CADA tópico um número positivo maior que zero (ex.: 4.0, 6.0 ou 8.0; nunca 0).",
                "Cada tópico deve ter `objetivos` e/ou `atividades` preenchidos; `prerequisitos` deve citar apenas títulos exatos de tópicos anteriores.",
                "Preencha `projeto_pratico` quando um projeto prático tiver sido sugerido para o tópico.",
                "Marque `situacao` (pendente, em_andamento ou concluido) conforme o andamento da conversa.",
            ] + REGRAS_GERAIS,
            output_schema=RascunhoPlano,
            **comum,
        )

        self.extrator_progresso = Agent(
            name="Extrator do registro de progresso",
            instructions=[
                "Leia as lacunas, o currículo e a conversa da tutoria e extraia o RascunhoProgresso estruturado.",
                "Registre em `sessoes` apenas aulas/exercícios efetivamente realizados na conversa (nunca coloque saudações ou despedidas como exercícios).",
                "Para cada exercício aplicado e respondido, preencha `enunciado`, `tipo` (objetiva, discursiva ou codigo), `resposta_formando`, `correto` (true/false) e `feedback`.",
                "Só inclua item em `habilidades_adquiridas` se houver exercício resolvido corretamente ou projeto concluído na conversa, citando essa evidência em `evidencias`; caso contrário deixe `habilidades_adquiridas` vazia.",
                "Registre em `ajustes_plano` qualquer revisão ou adaptação feita no plano.",
            ] + REGRAS_GERAIS,
            output_schema=RascunhoProgresso,
            **comum,
        )

        self.corretor_estruturado = Agent(
            name="Corretor estruturado de exercícios",
            instructions=[
                "Avalie a resposta do formando para o exercício informado e devolva `correto` (bool) e `feedback` objetivo.",
                "Se houver resultado da execução em sandbox isolada no prompt, baseie seu veredito nesse resultado.",
            ] + REGRAS_GERAIS,
            output_schema=AvaliacaoExercicio,
            **comum,
        )

    # ------------------------------------------------------------ geração verificada com retry

    def _gerar_verificado(
        self,
        agente: Agent,
        modelo_cls: type[T],
        prompt: str,
        validador: Callable[[T], list[str]],
    ) -> T:
        problemas: list[str] = []
        for _ in range(self.tentativas_fidelidade):
            entrada = (
                prompt
                if not problemas
                else prompt + "\n\nCorrija obrigatoriamente estes problemas da tentativa anterior:\n- " + "\n- ".join(problemas)
            )
            bruto = agente.run(entrada).content
            try:
                rascunho = bruto if isinstance(bruto, modelo_cls) else modelo_cls.model_validate_json(str(bruto))
            except ValidationError as e:
                problemas = [f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors()]
                continue
            problemas = validador(rascunho)
            if not problemas:
                return rascunho
        raise ErroFidelidade(problemas)

    # ------------------------------------------------------------ ciclo conversacional

    def iniciar(self, lacunas: Lacunas, curriculo: Curriculo) -> tuple[str, str]:
        id_sessao = str(uuid.uuid4())
        estado = {
            "lacunas": lacunas.model_dump(mode="json"),
            "curriculo": curriculo.model_dump(mode="json"),
        }
        saida = self.time.run(
            "Apresente-se brevemente como Tutor de Estudos, liste as lacunas encontradas para o formando, "
            "pergunte quantas horas por semana ele tem disponíveis e faça 2 perguntas rápidas de diagnóstico "
            "para confirmar o nível atual dele.",
            session_id=id_sessao,
            session_state=estado,
            user_id=self.usuario_agentos,
        )
        return id_sessao, str(saida.content)

    def conversar(self, id_sessao: str, mensagem: str) -> str:
        self._estado(id_sessao)
        saida = self.time.run(mensagem, session_id=id_sessao, user_id=self.usuario_agentos)
        return str(saida.content)

    def _estado(self, id_sessao: str) -> dict:
        if self.time.get_session(session_id=id_sessao) is None:
            raise SessaoInexistente(id_sessao)
        estado = self.time.get_session_state(session_id=id_sessao) or {}
        if "lacunas" not in estado or "curriculo" not in estado:
            raise SessaoInexistente(id_sessao)
        return estado

    def resultado(self, id_sessao: str) -> tuple[PlanoEstudos, RegistroProgresso]:
        estado = self._estado(id_sessao)
        lacunas = Lacunas.model_validate(estado["lacunas"])
        curriculo = Curriculo.model_validate(estado["curriculo"])
        id_formando = curriculo.cabecalho.id_formando

        conversa = [
            {"papel": m.role, "texto": m.content}
            for m in self.time.get_chat_history(session_id=id_sessao)
            if m.role in ("user", "assistant") and m.content
        ]
        prompt = _contexto(lacunas, curriculo) + "\n\nConversa (JSON):\n" + json.dumps(conversa, ensure_ascii=False)
        habilidades_validas = ", ".join(f'"{l.habilidade}"' for l in lacunas.itens)
        prompt_plano = (
            prompt
            + f"\n\nREGRA OBRIGATÓRIA: no campo `habilidade` de cada tópico, use EXATAMENTE um destes valores: {habilidades_validas} (nunca escreva o nome do tópico no campo `habilidade`)."
        )

        rascunho_plano = self._gerar_verificado(
            self.extrator_plano,
            RascunhoPlano,
            prompt_plano,
            lambda r: verificar_plano(r, lacunas),
        )
        plano = montar_plano(rascunho_plano, lacunas, id_formando)

        prompt_progresso = (
            prompt
            + "\n\nREGRA OBRIGATÓRIA: registre TODAS as sessões de aula e exercícios efetivamente realizados na conversa em `sessoes` "
            "(com `topico`, `resumo_explicacao` e lista de `exercicios` contendo `enunciado`, `tipo`, `resposta_formando`, `correto` e `feedback`), "
            "registre em `ajustes_plano` qualquer revisão ou adaptação feita no plano, e só inclua itens em `habilidades_adquiridas` quando houver evidência concreta."
        )

        rascunho_progresso = self._gerar_verificado(
            self.extrator_progresso,
            RascunhoProgresso,
            prompt_progresso,
            verificar_progresso,
        )
        progresso = montar_progresso(rascunho_progresso, id_formando)

        return plano, progresso

    # ------------------------------------------------------------ avaliação unitária (útil para Fase 4)

    def planejar(self, lacunas: Lacunas, curriculo: Curriculo, horas_semanais: float) -> PlanoEstudos:
        """Gera o plano direto das entradas e da disponibilidade (usado nos casos de teste de plano)."""
        habilidades_validas = ", ".join(f'"{l.habilidade}"' for l in lacunas.itens)
        prompt = (
            _contexto(lacunas, curriculo)
            + f"\n\nO formando informou disponibilidade de {horas_semanais:g} horas por semana. "
            "Monte o plano de estudos completo para as lacunas.\n"
            f"REGRA OBRIGATÓRIA: no campo `habilidade` de cada tópico, use EXATAMENTE um destes valores: {habilidades_validas}."
        )
        rascunho = self._gerar_verificado(
            self.extrator_plano, RascunhoPlano, prompt, lambda r: verificar_plano(r, lacunas)
        )
        return montar_plano(rascunho, lacunas, curriculo.cabecalho.id_formando)

    def avaliar_exercicio(
        self,
        enunciado: str,
        tipo: TipoExercicio,
        resposta_formando: str,
        testes: Optional[str] = None,
        sql_setup: Optional[str] = None,
        sql_referencia: Optional[str] = None,
    ) -> Exercicio:
        """Avalia uma resposta individual.

        Correção feita em código sempre que possível:
        - Python com `testes`: executa na sandbox isolada;
        - SQL com `sql_setup` e `sql_referencia`: compara o resultado da consulta do formando
          com o da consulta de referência num SQLite em memória.
        Os demais casos são corrigidos pelo modelo (corretor estruturado).
        """
        if tipo == "codigo" and sql_setup and sql_referencia:
            return self._avaliar_sql(enunciado, resposta_formando, sql_setup, sql_referencia)

        if tipo == "codigo" and testes:
            res = executar_python_isolado(resposta_formando, testes, timeout=self.timeout_sandbox)
            feedback = "Todos os testes passaram na execução isolada." if res.passou else res.erro
            return Exercicio(
                enunciado=enunciado,
                tipo=tipo,
                resposta_formando=resposta_formando,
                correto=res.passou,
                feedback=feedback,
            )

        prompt = (
            f"Tipo: {tipo}\n"
            f"Enunciado: {enunciado}\n"
            f"Resposta do formando:\n{resposta_formando}\n"
        )
        bruto = self.corretor_estruturado.run(prompt).content
        aval = bruto if isinstance(bruto, AvaliacaoExercicio) else AvaliacaoExercicio.model_validate_json(str(bruto))
        return Exercicio(
            enunciado=enunciado,
            tipo=tipo,
            resposta_formando=resposta_formando,
            correto=aval.correto,
            feedback=aval.feedback,
        )

    @staticmethod
    def _avaliar_sql(enunciado: str, resposta: str, setup: str, referencia: str) -> Exercicio:
        esperado = executar_sql_memoria(referencia, setup)
        obtido = executar_sql_memoria(resposta, setup)
        if not obtido.passou:
            correto, feedback = False, f"A consulta não executou: {obtido.erro}"
        else:
            linhas_esperadas = sorted(map(tuple, json.loads(esperado.saida)["linhas"]))
            linhas_obtidas = sorted(map(tuple, json.loads(obtido.saida)["linhas"]))
            correto = linhas_obtidas == linhas_esperadas
            feedback = (
                "A consulta devolve exatamente o resultado esperado nos dados de teste."
                if correto
                else f"Resultado diferente do esperado nos dados de teste: esperado {linhas_esperadas}, obtido {linhas_obtidas}."
            )
        return Exercicio(enunciado=enunciado, tipo="codigo", resposta_formando=resposta, correto=correto, feedback=feedback)
