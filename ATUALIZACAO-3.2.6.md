# WhatsApp Integrador 3.2.6 — diagnóstico de descarte

O teste real com a versão 3.2.5 confirmou o gatilho, o comprovante e a resposta definitiva, mas retornou Indisponível antes de confirmar a execução de um comando de revogação. O alvo armazenado estava presente e coerente. A versão 3.2.6 detalha a etapa do bloqueio e permite sondar a última falha elegível sem repetir envio ou exclusão.

## Atualizar sobre 3.2.5

Pare a ponte e o Flask, faça backup privado com serviços parados e extraia o ZIP em outra pasta. Copie preservando a estrutura apenas os arquivos alterados: consultas.py, painel.py, testar.py, ponte/descarte.js, ponte/index.js, ponte/testar-descarte.js, README.md, CONSULTAS.md, CONTEXTO.md e ATUALIZACAO-3.2.6.md. Não substitua os arquivos .env, banco, sessão, zap, regras ou CSV. Não há migração de banco ou dependências novas.

## Terminal 1

```powershell
Set-Location "C:\Users\massa\Documents\Whatsapp_Integrador-3.2"
.\zap\Scripts\python.exe testar.py
node ponte/testar-descarte.js
.\zap\Scripts\python.exe painel.py
```

## Terminal 2 — sondagem somente leitura

```powershell
Set-Location "C:\Users\massa\Documents\Whatsapp_Integrador-3.2"
node diagnostico.js --sondar-descarte --visivel
```

O diagnóstico seleciona a última falha Indisponível ainda vinculada ao ciclo atual de uma consulta futura. Não seleciona uma nova mensagem, não envia, não revoga, não consome a fila e não reabre consulta. O navegador é encerrado ao final. Nunca combine com --iniciar. O diagnóstico é restrito à instalação local e autenticado pelo token da ponte. Não imprime nomes, contatos, IDs ou conteúdo de conversas.

| Código | Interpretação |
|---|---|
| revogacao_nao_permitida | A capacidade de revogar retornou falso. |
| mensagem_nao_encontrada | A mensagem não foi encontrada pelo identificador. |
| tipo_incompativel | O modelo interno não foi identificado como enquete. |
| autoria_invalida / identidade_divergente | Não é possível confirmar propriedade ou identidade. |
| conversa_nao_encontrada / conversa_divergente | A conversa não foi localizada ou não corresponde. |
| modulo_capacidade / modulo_comando / versao_web | Componente interno indisponível ou incompatível. |
| contexto_navegador / busca_mensagem / consulta_capacidade | Falha durante a inspeção. |
| validacoes_aprovadas | A sondagem está disponível agora, mas não prova que a exclusão funcionaria. |

Uma falha anterior não é reexecutada pela nova versão. Em operação normal, o motivo de cada nova tentativa é registrado no Histórico. Para teste manual, abra o menu da enquete no aparelho remetente e verifique se aparece Apagar para todos; não é necessário confirmar a exclusão.

Testes simulados SQLite e JavaScript passaram, incluindo o bloqueio do uso combinado da sondagem com --iniciar e verificações sem comando de revogação. Não houve envio real. PostgreSQL/Supabase e a sondagem real no WhatsApp permanecem pendentes de validação.
