# Nota 3.2.3

No modo descartável, o comprovante contém nome, data e horário de consulta do CSV. Os IDs técnicos da enquete associados ao descarte ficam no corpo cifrado dos registros de consulta/evento. A tentativa de revogação no WhatsApp não equivale a eliminação de todas as cópias, notificações ou backups. O histórico no banco é preservado até a retenção/exclusão prevista, independentemente do descarte.

# Nota 3.2.2

Os eventos de enquete ficam associados ao ID interno da consulta até a exclusão ou retenção da própria consulta. O motivo de reabertura e identificador do destinatário do recibo ficam cifrados; estados, horários e tipo de evento ficam em claro. A exportação inclui os 100 eventos mais recentes da consulta (histórico operacional), a exclusão remove todos os eventos correlatos. Não coloque dados sensíveis na justificativa. A resposta antiga não é corrigida na interface do WhatsApp. Recibos são enviados ao contato autorizado após registro válido.

# Nota 3.2.1

No formato de links, o nome cadastrado no CSV passa a constar na resposta preenchida de confirmação e na URL do WhatsApp. Utilize contatos autorizados e avalie o compartilhamento de aparelhos. A confirmação nominal não tem um identificador por consulta, portanto possui menor precisão que a confirmação com código ou enquete.

# Nota 3.2

A consulta de diagnóstico autenticada informa apenas contagens de status da agenda, sem dados de titulares. A renovação de uma autorização expirada requer confirmação do administrador e não se aplica a envios incertos. O instante operacional de retirada fica em claro.

# Privacidade e operação

Estes recursos apoiam a LGPD. A adequação depende da finalidade, do controlador e de como o serviço é operado. Antes de usar a conta pessoal, separe contatos privados dos atendimentos. Prefira um número exclusivo. Toda mensagem individual de texto ou legenda elegível chega ao servidor, mesmo sem regra. Não use esta configuração para conteúdo sensível sem análise específica.

- Registre finalidade, hipótese legal e necessidade por tratamento. Informe o titular sobre automação, dados coletados, destinatários, prazos e canal para direitos. Documente operadores, contratos, regiões e transferências internacionais. Avalie a necessidade de relatório de impacto e valide as decisões com o encarregado ou assessor jurídico.
- Título, conteúdo, identificadores, telefone, resposta e regras são cifrados com Fernet. Os índices de identificação usam HMAC. Horários, estado e contadores ficam em claro. O servidor autorizado tem a chave. Não é criptografia ponta a ponta entre WhatsApp e gestão. Não habilite captura de corpos, cabeçalhos, QR, exportações ou variáveis em logs e ferramentas de monitoramento.
- A retenção padrão de 7 dias é uma escolha operacional ajustável, não um prazo legal. Mensagens e fila de gestão expiram juntas. Limpeza na abertura e a cada minuto enquanto o serviço funciona. As reservas de boas-vindas expiram em 24 h. A auditoria registra horário, perfil e tipo de evento por 30 dias. Não registra cada consulta individual. Regras são mantidas até exclusão. Revise regras, contas e acessos periodicamente. Controle os prazos dos backups separadamente, inclusive após restauração.
- Após verificar a identidade do solicitante, use admin e o ID exato para exportar ou excluir mensagens. Confira aliases @lid, @c.us, grupos e outros identificadores. Exportação é material de revisão interna. Remova dados de terceiros antes de entregar. A exclusão também remove pendências associadas, mas não cancela envios em andamento. Revise separadamente destinatários fixos em regras, textos que mencionem o titular, arquivos anteriores, perfil do navegador, WhatsApp, gestão externa, logs de infraestrutura e cópias de segurança. Documente exceções de conservação obrigatória. Exclua exportações locais após uso.
- Incidentes exigem contenção, revogação do dispositivo e credenciais, preservação de evidências mínimas, avaliação de risco e comunicação à ANPD e aos titulares quando aplicável no prazo regulamentar. Antes de trocar CHAVE_DADOS, planeje a recifragem e reindexação. Não basta substituir a chave. Treine restauração em ambiente separado.
- whatsapp-web.js é uma biblioteca não oficial, sujeita a bloqueio e mudanças de compatibilidade. Avalie a plataforma oficial para operação empresarial.
