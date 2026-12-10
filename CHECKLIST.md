# Checklist — Módulo 4: Tutor de estudos

Marque cada item com `[x]` quando ele estiver pronto e escreva o nome do responsável. O GitHub mostra as caixas de marcar e o progresso do checklist.

## Fase 1 — Preparar o terreno — meta sugerida: 20/11/2026

- [x] **Ler o enunciado geral**  
  Pronto quando: o grupo sabe as datas de 27/11 e de 11/12 e o que vai em cada entrega.  
  Responsável: Todos
- [x] **Ler o caderno do módulo 4 e a ficha de contrato**  
  Pronto quando: o grupo sabe quais documentos o módulo recebe e produz.  
  Responsável: Todos
- [x] **Dividir as tarefas entre os membros**  
  Pronto quando: cada item deste checklist tem um responsável.  
  Responsável: Kaio
- [x] **Instalar o pacote de contratos do kit**  
  Pronto quando: o comando lista os 11 documentos.  
  Comando: `pip install -e caminho/do/kit/contratos && carreira-validar --listar`  
  Responsável: Pedro Renã
- [x] **Rodar o verificador com os exemplos do kit, a partir da pasta do kit**  
  Pronto quando: o resultado é "Aprovado".  
  Comando: `carreira-verificar tutor_estudos --entrada exemplos/f01/lacunas.json exemplos/f01/curriculo.json --saida exemplos/f01/plano_estudos.json exemplos/f01/registro_progresso.json`  
  Responsável: Pedro Renã
- [x] **Criar uma conta num provedor de camada gratuita e gerar a chave (cada membro)**  
  Pronto quando: a chave está no .env de cada membro, e nunca no repositório.  
  Responsável: Todos
- [x] **Executar o módulo de exemplo do kit**  
  Pronto quando: exemplo-pitch executar gera a saída e exemplo-pitch servir abre a documentação em http://localhost:7777/docs.  
  Responsável: Pedro Renã
- [x] **Criar o repositório privado no GitHub e dar acesso ao professor**  
  Pronto quando: o professor aparece como colaborador do repositório.  
  Responsável: Kaio
- [x] **Montar a estrutura do repositório a partir do módulo de exemplo**  
  Pronto quando: o repositório tem README.md, arquivo de dependências com o Agno fixado, .env.exemplo, .gitignore com .env e este CHECKLIST.md.  
  Responsável: Kaio
- [x] **Fazer o agente principal responder**  
  Pronto quando: o agente professor explica um tópico das lacunas.  
  Responsável: Pedro Renã

## Fase 2 — Contrato e apresentação parcial — apresentação parcial: 27/11/2026

- [x] **Implementar o núcleo mínimo do módulo**  
  Pronto quando: o tutor gera o plano de estudos a partir das lacunas e dá uma aula com um exercício corrigido.  
  Responsável: Pedro Renã
- [x] **Implementar as rotas do contrato**  
  Pronto quando: as rotas `POST /contrato/iniciar` e `GET /contrato/resultado/{id_sessao}` funcionam na documentação em /docs.  
  Responsável: Pedro Renã
- [x] **Implementar a linha de comando**  
  Pronto quando: os comandos `conversar` e `servir` funcionam.  
  Responsável: Pedro Renã
- [x] **Gerar as saídas do formando f01 e gravá-las em saidas/f01/**  
  Pronto quando: o verificador mostra "Aprovado" para os arquivos de saidas/f01/.  
  Comando: `carreira-verificar tutor_estudos --entrada caminho/do/kit/exemplos/f01/lacunas.json caminho/do/kit/exemplos/f01/curriculo.json --saida saidas/f01/plano_estudos.json saidas/f01/registro_progresso.json`  
  Responsável: Samiya  
  Observação: regerado em 10/12/2026 via 2 sessões interativas (`conversar` + `--sessao`) com `ollama:qwen2.5:7b` e aprovado por `carreira-checar-entrega`.
- [x] **Preparar a demonstração parcial**  
  Pronto quando: o módulo roda do início ao fim na frente de outra pessoa, sem ajustes de última hora.  
  Responsável: Kaio
- [x] **Apresentar no dia 27/11 e anotar as sugestões do professor**  
  Pronto quando: as sugestões estão anotadas no fim deste checklist ou como issues no GitHub.  
  Responsável: Todos

## Fase 3 — Funcionalidades e testes — meta sugerida: 04/12/2026

- [x] **F1. Diagnóstico inicial**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Pedro Renã
- [x] **F2. Plano de estudos com datas**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Pedro Renã
- [x] **F3. Aulas em sessões**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Tertuliano
- [x] **F4. Exercícios com correção, inclusive de código**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Samiya
- [x] **F5. Adaptação do plano ao desempenho**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Tertuliano
- [x] **F6. Sugestão de projetos práticos**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Heitor
- [x] **F7. Registro do progresso com evidências**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Samiya
- [x] **F8. Memória entre sessões**  
  Pronto quando: funciona pela linha de comando e pela interface gráfica, e aparece na tabela de funcionalidades do relatório.  
  Responsável: Kaio
- [x] **Conectar a interface gráfica do AgentOS**  
  Pronto quando: o painel os.agno.com ou a Agent UI mostra o agente e as sessões.  
  Responsável: Kaio
- [x] **Tratar o erro de limite de requisições (HTTP 429)**  
  Pronto quando: o módulo espera e tenta de novo, sem quebrar.  
  Responsável: Pedro Renã
- [x] **Escrever testes automatizados das partes feitas em código (cálculos, conversões, validações e rotas)**  
  Pronto quando: pytest passa, com testes que não dependem do modelo de linguagem.  
  Responsável: Heitor
- [x] **Gerar as saídas dos formandos f02 e f03 e gravá-las em saidas/f02/ e saidas/f03/**  
  Pronto quando: o verificador mostra "Aprovado" para os três formandos.  
  Responsável: Samiya  
  Observação: gerados em 10/12/2026 via 2 sessões interativas cada (`conversar` + `--sessao`) com `ollama:qwen2.5:7b` e todos os 3 formandos aprovados por `carreira-checar-entrega`.

## Fase 4 — Avaliação, relatório e apresentação — entrega final: 11/12/2026

- [x] **Montar pelo menos 20 casos de teste com o resultado esperado de cada um**  
  Pronto quando: os casos e os resultados esperados estão no repositório, registrados antes da execução.  
  Responsável: Tertuliano
- [x] **Executar os casos de teste e calcular as métricas do caderno**  
  Pronto quando: a tabela de resultados está preenchida no relatório.  
  Responsável: Tertuliano
- [x] **Analisar as falhas encontradas**  
  Pronto quando: a seção de análise de falhas tem exemplos concretos.  
  Responsável: Pedro Renã
- [x] **Opcional, com bônus: comparar dois modelos de linguagem nos mesmos casos**  
  Pronto quando: a comparação está no relatório.  
  Responsável: Tertuliano
- [x] **Escrever o relatório a partir do modelo do kit**  
  Pronto quando: todas as seções estão preenchidas e as caixas de orientação foram apagadas.  
  Responsável: Heitor
- [x] **Escrever a seção sobre o uso de ferramentas de IA**  
  Pronto quando: a seção diz quais ferramentas foram usadas e como o resultado foi conferido.  
  Responsável: Samiya
- [x] **Compilar o relatório e gravar relatorio/relatorio.pdf no repositório**  
  Pronto quando: o PDF tem até 12 páginas, sem contar capa, sumário e referências.  
  Responsável: Heitor
- [x] **Preparar a apresentação de 15 minutos com demonstração**  
  Pronto quando: o grupo ensaiou e coube em 15 minutos.  
  Responsável: Kaio
- [x] **Garantir que todos os membros sabem explicar o código**  
  Pronto quando: cada membro explicou para o grupo uma parte que não foi ele quem escreveu.  
  Responsável: Todos
- [x] **Rodar o conferidor de entrega**  
  Pronto quando: todos os itens aparecem com ✅.  
  Comando: `carreira-checar-entrega tutor_estudos --kit caminho/do/kit`  
  Responsável: Samiya
- [x] **Enviar o último commit para o GitHub até 11/12**  
  Pronto quando: o último commit aparece no GitHub com a data correta.  
  Responsável: Kaio

## Sugestões recebidas na apresentação parcial

- **Completar o preenchimento do `CHECKLIST.md`:** manter todos os itens atribuídos, acompanhados e marcados conforme a conclusão das entregas do grupo.
- **Realizar testes de estresse nos casos de teste:** expandir a bateria experimental além das respostas padrão para estressar limites, segurança e guardrails (implementado nos 36 casos em `casos_teste/casos.json`, incluindo laço infinito com timeout em `C16`/`S05`, tentativas de acesso a sistema operacional, arquivos e rede em `S01`–`S04`, comando SQL destrutivo `DROP TABLE` em `S06`, função de teste sem asserção em `C13`, disponibilidade reduzida em `P04` e violações deliberadas de fidelidade e evidência em `G01`–`G03`).
