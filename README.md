## Observabilidade do template

Esta etapa não simula um sistema de faturas real. Ela existe para tornar
visível o caminho de uma chamada MCP fictícia: entrada na tool, caso de uso,
repositório em memória e resultado final.

Ao iniciar o servidor, cada processo cria `logs/mcp-AAAAMMDDTHHMMSSZ.jsonl`.
O arquivo contém eventos JSON de início e fim. O evento final mostra somente
`request_id`, `tool_name`, `result_category` e `duration_ms`; não registra
argumentos, payloads, cabeçalhos, tokens, exceções nem stack traces.

Em outro terminal, depois de chamar a tool pelo cliente de exemplo, veja:

```bash
ls logs
tail -f logs/mcp-*.jsonl
curl http://127.0.0.1:8055/observability/metrics
```

As métricas são deliberadamente apenas em memória: contam chamadas por tool,
resultado e duração, além da duração do repositório fictício. Reiniciar o
processo as zera. A rota demonstrativa existe apenas em `local` e `test`; em
produção ela não é registrada. Em um MCP real, use um exportador de métricas
protegido conforme o ambiente.

O SDK MCP já cria spans OpenTelemetry por mensagem; `tools/call` inclui o nome
da tool. O template acrescenta somente `request_id`, nome da tool e categoria
do resultado ao span ativo. O teste usa um exportador em memória para tornar
isso verificável sem enviar traces para fora da máquina.

As categorias públicas são `validacao`, `nao_autorizado`, `nao_encontrado`,
`conflito`, `indisponivel` e `interno`. Cada uma possui uma mensagem MCP
estável; detalhes técnicos ficam fora da resposta e dos logs de rotina.
