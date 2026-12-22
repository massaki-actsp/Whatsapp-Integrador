# Diagnóstico técnico da versão 3.2

## Escopo
O ZIP não apareceu como anexo acessível nesta sessão; a fonte foi a pasta local indicada Whatsapp_Integrador-3.1 (35 arquivos de distribuição). A comparação por SHA-256 com whatsapp-flask mostrou que os arquivos de código compartilhados eram iguais; modelo-consultas.csv diferia, e CONTEXTO.md/PROMPT.txt estavam ausentes na instalação. Nenhum arquivo operacional, banco, CSV real, .env ou sessão foi modificado ou inspecionado. A consulta de processos Win32_Process estava indisponível nesta execução. Não foi possível afirmar se o Chrome estava ocupado naquele instante.

## Causas verificadas no código
1. Tanto diagnostico.js --iniciar quanto ponte/index.js possuíam seu próprio Client/LocalAuth, apontando para a mesma pasta %LOCALAPPDATA%\.integrador-privado\session. Não havia exclusão mútua. O conflito relatado é compatível com isso ou com um navegador órfão.
2. A fila de lembretes só é consumida após evento ready e chamadas autenticadas a /ponte/proxima; sem ready, permanece Na fila. O backend expira reservas ao completar uma hora ou atingir o horário de consulta.
3. A retirada original priorizava sempre respostas de mensagens antes da agenda. O timeout de Enviando usava criado (hora da importação), não a retirada efetiva. Não existia ação específica para renovar autorização de lembretes expirados.

## Correções
- Entrada única da ponte, mutex local, fechamento controlado, logs por etapa, teste sem consumo de tarefas e script de inventário sem encerramento de processos. Não há exclusão de sessão ou execução automática de Chrome real nos testes.
- Endpoint autenticado /ponte/status para diagnóstico, renovação explícita e restrita de expirados nunca reclamados, alternância de preferência e timestamp de retirada. Estados de envio incerto exigem conferência manual. Mantida janela de uma hora para evitar disparos antigos sem nova autorização.
- Migração SQLite aditiva automática, script PostgreSQL aditivo atualizar-3.2.sql, contadores operacionais no painel.

## Limites
Testes em Windows com Python 3.14.5 instalado no ambiente zap, Node 24.15.0 e biblioteca 1.34.8 da instalação. Testes SQLite e JavaScript usam dados fictícios. A suíte cobre login/perfis, regras, duplicidade, links/enquetes simulados, migração de tabela legada, validade da renovação e timeout de retirada. O teste do mutex usa diretório temporário e socket local, sem Chrome. Não houve teste de sessão WhatsApp real, envio real, recebimento real, confirmação de fechamento do Chrome real, Supabase ou Render. A auditoria npm incluída é histórica e não foi refeita. A biblioteca WhatsApp Web permanece não oficial.

## Próximas prioridades
1. Validar perfil livre, diagnóstico sem envio e encerramento no computador operacional.
2. Revisar fila e autorizar um envio individual de teste com dado fictício e contato autorizado; conferir resposta e rastreabilidade. Nunca reenvie automaticamente estados incertos.
3. Implementar agendamento 24/48 horas, com migração e janela explícita, cancelamento e idempotência.
4. Validar PostgreSQL/Supabase, segurança e privacidade, deploy do painel Render, HTTPS e domínio. A ponte permanece na máquina privada, com disco persistente e sessão protegida.

