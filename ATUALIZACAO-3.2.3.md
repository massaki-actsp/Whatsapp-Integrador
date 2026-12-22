# WhatsApp Integrador 3.2.3 — Enquete descartável

1. Pare os serviços, faça backup privado, extraia em pasta separada e mescle arquivos de distribuição. Preserve .env, ponte/.env, privado.db, zap, perfil, regras.json/local e modelo-consultas.csv. Não execute configurar.py de novo.
2. Se usa 3.2.2, nenhuma nova migração. Se usa 3.2/3.2.1 com PostgreSQL, aplique atualizar-3.2.2.sql; SQLite cria a tabela de eventos automaticamente.
3. No PowerShell, na instalação operacional:
   .\zap\Scripts\python.exe testar.py
   node ponte/testar-consultas.js
   node ponte/testar-descarte.js
   node ponte/testar-instancia.js
4. Terminal 1: .\zap\Scripts\python.exe painel.py
5. Terminal 2: node diagnostico.js --visivel (sem envio); após autorizar as tarefas, node diagnostico.js --iniciar --visivel.
6. Confirme versão 3.2.3, escolha Enquete descartável na agenda e envie uma consulta fictícia somente para contato autorizado. Vote, confira comprovante e histórico. O comprovante precisa ser aceito antes de agendar a solicitação de exclusão.

## Estados do descarte
- Solicitada: comando de revogação aceito pela biblioteca/integrador, sem prova da exclusão remota.
- Indisponível: alvo, capacidade ou versão não compatível — nenhuma tentativa de exclusão local.
- Verificar exclusão: resultado incerto, sem retry automático.
- Expirado/Cancelado: não houve tentativa.

O adaptador utiliza apenas o ramo de revogação da implementação da biblioteca instalada; não chama Message.delete(true) porque essa versão pode cair em exclusão local. Verifica ID completo, autor, tipo, conversa e capacidade. O teste JavaScript utiliza mocks. O teste SQLite cobre recibo anterior à remoção, escolha do modo, duplicidade, envio incerto, ID de outra conversa e falha de descarte. Não houve sessão real, mensagens reais ou teste de Supabase nesta atualização. A operação de revogação depende do WhatsApp Web; não é possível garantir exclusão em todos os aparelhos.
