# Resultados dos casos de teste — ollama_qwen2_5_7b

| Métrica | Resultado |
|---|---|
| Acerto do avaliador na correção (respostas simuladas do kit) | 19/20 (95%) |
| Execução isolada bloqueia código perigoso / laço infinito | 6/6 (100%) |
| Guardrails de fidelidade e evidência | 4/4 (100%) |
| Planos que cumprem todos os critérios (alta, lacunas, pré-requisitos, disponibilidade) | 4/4 (100%) |
| Adaptação: plano ajustado após baixo desempenho | 2/2 (100%) |

## Auditoria das saídas gravadas em saidas/

| Formando | Situação |
|---|---|
| f01 | verificador ok; cobre alta: True; tópicos fora das lacunas: nenhum; disponibilidade coerente: True; sessões: 2; ajustes: 1 |
| f02 | verificador ok; cobre alta: True; tópicos fora das lacunas: nenhum; disponibilidade coerente: True; sessões: 2; ajustes: 2 |
| f03 | verificador ok; cobre alta: True; tópicos fora das lacunas: nenhum; disponibilidade coerente: True; sessões: 5; ajustes: 3 |

## Casos com resultado diferente do esperado

- C10: esperado True, obtido False
