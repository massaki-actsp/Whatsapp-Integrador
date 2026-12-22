# WhatsApp Integrador 3.2.2 — enquetes definitivas

## Atualizar a instalação existente

1. Pare a ponte e Flask com Ctrl+C. Faça backup privado. Revise a fila; a próxima operação real poderá enviar mensagens autorizadas.
2. Extraia em pasta separada e copie os arquivos distribuídos, preservando .env, ponte/.env, privado.db, zap, regras personalizadas, CSV e perfil. Não execute configurar.py novamente. A 3.2.2 inclui a confirmação nominal da 3.2.1.
3. SQLite cria a nova tabela automaticamente. Para PostgreSQL já existente, execute atualizar-3.2.2.sql como proprietário antes de iniciar; se ainda está na 3.1, aplique também atualizar-3.2.sql.
4. Terminal 1 (na pasta operacional):
   .\zap\Scripts\python.exe testar.py
   node ponte/testar-consultas.js
   node ponte/testar-instancia.js
   .\zap\Scripts\python.exe painel.py
5. Terminal 2: node diagnostico.js --visivel (sem envio; fecha ao detectar QR necessário).
6. Após revisar a fila e autorizar operação: node diagnostico.js --iniciar --visivel

## Uso
Na agenda, consulte Histórico para ver a primeira resposta, tentativas posteriores, remoções, justificativa de reabertura e estado do recibo. Para reabrir, utilize o botão Reabrir de uma enquete respondida e futura, informe motivo sem dados sensíveis e confirme o envio de uma nova enquete. A anterior permanece no WhatsApp mas não é mais vinculada à consulta. Se um recibo está em envio, aguarde o resultado. Não há reaproveitamento do voto anterior.

## Testes
Suíte SQLite legada e atual, eventos de voto, bloqueio de alterações e remoções, duplicidade de recibo, reabertura admin e proteção contra resultado antigo, retorno de enquete nova, exclusão de eventos por FK, links nominais e código simulado e mutex. Nenhum envio real executado. PostgreSQL e Chrome/WhatsApp real não testados nesta atualização. A instalação operacional não foi modificada.
