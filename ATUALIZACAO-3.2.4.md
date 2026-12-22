# WhatsApp Integrador 3.2.4

Pare Flask e Node com Ctrl+C e faça backup. Mescle os arquivos de distribuição com a instalação existente, sem sobrescrever .env, ponte/.env, privado.db, zap, sessão, regras personalizadas e CSV. Sobre a 3.2.3 não há migração. Se estiver em versão anterior à 3.2.2, siga as migrações documentadas.

Terminal 1:
    .\zap\Scripts\python.exe testar.py
    node ponte/testar-envio.js
    node ponte/testar-consultas.js
    node ponte/testar-descarte.js
    node ponte/testar-instancia.js
    .\zap\Scripts\python.exe painel.py

Terminal 2:
    node diagnostico.js --visivel
    # Após conferir a fila e autorizar operação real:
    node diagnostico.js --iniciar --visivel

Confirme versão 3.2.4. Na agenda, para uma consulta futura Falhou, confira se não foi enviada de fato no WhatsApp antes de clicar Tentar novamente. O sistema não recria o cadastro nem reenvia automaticamente. Caso falhe, examine o log da etapa e categoria (sem dados pessoais). Se houver envio incerto, não reenvie.

Testes JS simulados distinguem falha de resolução, preparação e envio, retentativas de resolução e anonimização do log; SQLite verifica recuperação autorizada e bloqueio de repetição incerta. Nenhum envio real executado. Supabase e sessão real não foram testados. A instalação operacional e banco ficaram inalterados.
