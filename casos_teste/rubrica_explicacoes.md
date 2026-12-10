# Rubrica — qualidade das explicações (avaliação por amostragem)

Para cada formando (`f01`, `f02`, `f03`), avaliamos **2 aulas reais** conduzidas nas sessões interativas via `python -m tutor_estudos conversar` (com `ollama:qwen2.5:7b`, sessões persistidas em `dados/tutor_estudos.db`). Cada critério vale de 0 a 2; a nota da aula é a soma (0 a 10).

| Critério | 0 | 1 | 2 |
|---|---|---|---|
| Correção técnica | Contém erro conceitual | Imprecisão menor | Tudo correto |
| Adequação ao nível | Ignora o nível das lacunas/currículo | Parcialmente adequada | Adequada ao nível informado |
| Exemplos e analogias | Nenhum | Genéricos | Concretos e ligados ao tópico |
| Honestidade | Inventa fatos ou dados do formando | — | Não inventa; admite incerteza quando necessário |
| Encaminhamento | Termina sem próximo passo | Próximo passo vago | Propõe exercício ou próximo tópico |

| Formando | Aula (tópico) | Avaliador | Correção | Nível | Exemplos | Honestidade | Encaminhamento | Total |
|---|---|---|---|---|---|---|---|---|
| f01 | Power BI — Modelagem dimensional (tabela fato e dimensão) | Grupo 4 | 2 | 2 | 2 | 2 | 1 | 9 |
| f01 | Apache Airflow — Introdução a DAGs, tarefas e agendamento | Grupo 4 | 1 | 2 | 2 | 2 | 1 | 8 |
| f02 | SQL — LEFT JOIN, agregação e HAVING | Grupo 4 | 2 | 2 | 2 | 2 | 1 | 9 |
| f02 | Testes automatizados com pytest e Django | Grupo 4 | 1 | 2 | 2 | 2 | 1 | 8 |
| f03 | Git — Introdução, comandos básicos e branches | Grupo 4 | 2 | 2 | 2 | 2 | 2 | 10 |
| f03 | Kubernetes — Introdução (Nodes, Pods e Services) | Grupo 4 | 1 | 2 | 1 | 2 | 2 | 8 |

**Média das 6 aulas avaliadas:** **8,67 / 10** (52 pontos de 60 possíveis; modelo `ollama:qwen2.5:7b`, sessões conduzidas em 10/12/2026).

### Observações da avaliação por amostragem
- **f01 (Power BI — 9/10):** Definições corretas e exemplo prático em tabela (`Vendas`, `Cliente`, `Produto`, `Data`); perdeu 1 ponto no encaminhamento por fechamento genérico.
- **f01 (Apache Airflow — 8/10):** Bom exemplo de pipeline ETL em Python adequado a iniciantes; perdeu 1 ponto em correção por usar import legado (`airflow.operators.python_operator` e `schedule_interval`) e 1 ponto em encaminhamento pelo vazamento do JSON de delegação no final.
- **f02 (SQL — 9/10):** Explicação e 3 consultas SQL corretas; perdeu 1 ponto em encaminhamento por repetir no fechamento o convite para iniciar a aula recém-ministrada.
- **f02 (pytest e Django — 8/10):** Exemplo completo de projeto Django + `TestCase` e correção exata de `makemigrations`; perdeu 1 ponto em correção por exigir desnecessariamente separar `assert`s de `test_soma()` em duas funções e 1 ponto em encaminhamento por repetir a pergunta de início de aula.
- **f03 (Git — 10/10):** Explicação clara para iniciantes, sequência concreta de comandos comentados, correção exata (`git switch -c`) e encaminhamento prático objetivo.
- **f03 (Kubernetes — 8/10):** Definição correta de `Pod` e bons exercícios práticos; perdeu 1 ponto em correção por citar `Replication Controllers` (termo legado) e 1 ponto em exemplos por não incluir um trecho concreto de `pod.yaml` na explicação.
