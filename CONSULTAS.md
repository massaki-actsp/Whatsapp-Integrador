# Nota 3.2.8 - identidade da conversa

O descarte verifica o Wid de conversa e permite a representação LID/telefone alternativa apenas com o vínculo armazenado e confirmado no WhatsApp. O identificador completo da mensagem permanece obrigatório. Novos códigos explicam formato não reconhecido, alias não autorizado e vínculo não confirmado.

# Nota 3.2.7 - normalização da chave

O módulo de descarte considera a chave do modelo bruto em _serialized ou $1, sem ignorar a identidade da enquete. As divergências passam a indicar chave, ID ou conversa. A sondagem continua somente leitura e encerra ao final; não há repetição automática.

# Nota 3.2.6 - diagnóstico do descarte

Em caso de Indisponível, o histórico e terminal passam a registrar a etapa/categoria do impedimento. A sondagem `node diagnostico.js --sondar-descarte --visivel` verifica a última falha elegível no banco local, sem nova exclusão ou envio. Não altera os mecanismos de proteção, nem repete comandos.

# Nota 3.2.5 - descarte por tentativa de alteração

Escolha Enquete descartável por tentativa de alteração antes de revisar o CSV. O cadastro mantém a mesma resposta definitiva e o comprovante da modalidade imediata. Ao receber uma alteração real ou remoção posterior à primeira resposta, a fila registra um gatilho único para o ciclo da enquete. O descarte só é agendado após o aceite do comprovante; se falhar ou ficar incerto, não será solicitado. Consulte o Histórico. Uma reabertura invalida o identificador antigo e reinicia o controle do novo ciclo. Não há conversão automática de consultas anteriores, nem nova migração sobre 3.2.4. A remoção visual depende do WhatsApp.

# Nota 3.2.4 - diagnóstico e nova tentativa

Uma consulta futura em Falhou, sem enquete vinculada nem resposta, pode ser recolocada na fila pelo admin após conferência explícita do WhatsApp. O formato original é mantido e a nova autorização é registrada na auditoria da consulta. Estados de envio incerto não possuem essa opção. Os logs categorizam falhas, sem dados pessoais.

# Nota 3.2.3 — Enquete descartável

Ao optar pelo modo descartável, a primeira resposta gera comprovante nominal (nome, data, horário). Somente após o aceite do envio do comprovante será enfileirada uma tentativa de revogar para todos a enquete original. Não se tenta apagar outras mensagens, nem se usa exclusão local como alternativa. O histórico mostra Solicitada, Indisponível ou Verificar exclusão (além de estados operacionais da fila). Não há garantia de exclusão remota. A enquete comum e os links permanecem disponíveis. A reabertura cria nova enquete do mesmo formato, cancelando tarefas antigas ainda pendentes.

# Nota 3.2.2 — enquetes definitivas

A primeira resposta válida registrada no Integrador encerra a decisão no sistema, mesmo que o WhatsApp permita alterar ou remover o voto. A remoção sem voto inicial não registra presença. A primeira escolha cria um recibo assíncrono e único, sem reenvio automático de resultado incerto. O painel permite ao admin reabrir apenas respostas de consultas futuras, com motivo e confirmação de novo envio; a nova enquete fica na fila e a anterior é invalidada. Consulte o histórico para acompanhar decisões e estado dos recibos. O modo links mantém o comportamento da 3.2.1.

# Nota 3.2.1 — confirmação por nome

Ao escolher Links, Confirmar preenche a resposta "Confirmado - Nome" (nome do CSV). Recusar mantém o código individual, assim como as confirmações antigas já enviadas. A identificação usa o remetente e o nome, e só aceita uma correspondência única. Quando existir mais de um registro de envio retido para o mesmo nome e remetente, nenhuma consulta é confirmada automaticamente; confira o WhatsApp. A informação da consulta não está contida no texto nominal, portanto não é possível distinguir links antigos após a exclusão dos registros. Prefira enquetes quando houver consultas recorrentes ou simultâneas. A resposta nominal inclui o nome do cadastro no URL enviado ao contato autorizado.

# Atualização 3.2

Para atualizar a 3.1, siga o README.md e não o procedimento antigo da seção seguinte. A janela de autorização de uma hora continua vigente. O administrador pode renovar individualmente um lembrete futuro expirado e nunca retirado da fila. O sistema não repete automaticamente um envio incerto. A expiração de Enviando usa o instante da retirada (15 min; registros legados sem esse instante usam criado como referência conservadora). O estado Enviado indica aceite da biblioteca, não confirmação de entrega. Não há agendamento antecipado nesta versão.

# Consultas · Integrador 3.1

## Atualizar a versão 3.0 no Windows

Pare o Flask e a ponte com Ctrl+C, faça backup privado e extraia o ZIP em outra pasta. Copie o conteúdo da pasta integrador-3.1 sobre a raiz do projeto 3.0, mesclando templates e ponte. Preserve .env, ponte/.env, privado.db, regras.local.json e o ambiente zap. Se personalizou regras.json faça uma cópia como regras.local.json antes. Não execute configurar.py de novo. Se estiver usando PostgreSQL 3.0, aplique atualizar-agenda.sql uma vez com o proprietário no banco de destino antes de reiniciar. Para SQLite a tabela é criada ao iniciar. Na instalação do zero use o README, inclusive o supabase.sql completo se for usar Supabase.

No PowerShell, na raiz do projeto atualizado:

    .\zap\Scripts\python.exe -m pip install -r requirements.txt
    .\zap\Scripts\python.exe testar.py
    node ponte/testar-consultas.js
    .\zap\Scripts\python.exe painel.py

Em outro terminal na mesma pasta:

    node ponte/index.js

Abra http://127.0.0.1:5050/ e entre como admin. Confira se a ponte está conectada. A versão anterior da ponte não consome a fila de lembretes. Para começar, teste com outro telefone autorizado, uma consulta futura e sem dados reais.

## CSV e envio

Abra modelo-consultas.csv no Excel, mantendo telefone como texto. Preencha as colunas nome, telefone (DDI, DDD e número, sem zero de operadora), data (DD/MM/AAAA) e hora (HH:MM). Salve como CSV UTF-8, com ponto e vírgula ou vírgula. Uma linha por consulta, de 1 a 200 linhas e no máximo 100 KB por arquivo. Datas futuras até 366 dias. Horário de Brasília. Horários simultâneos para o mesmo telefone são tratados como duplicados, inclusive quando o nome é diferente. O nome serve para conferência interna.

Em Presença nas consultas escolha o arquivo e o formato, clique em Revisar lista e confira todos os destinatários e horários. O arquivo não dispara mensagens ao ser selecionado. Marque a autorização e confirme o envio. As mensagens entram imediatamente na fila em ordem de horário. A data informada é a do compromisso. Não há agendamento do disparo. Cada mensagem é enviada em uma conversa individual. Não inclua diagnósticos, documentos ou especialidades. O lembrete menciona a existência de uma consulta, o que pode ser sensível, inclusive em notificações e aparelhos compartilhados.

* Enquete no WhatsApp permite um toque em Confirmar ou Não poderei comparecer. É de escolha única. Uma alteração do voto pode atualizar a presença e retirar o voto volta a Aguardando. Depende do suporte a enquetes e eventos de voto na versão do WhatsApp Web. Não utiliza botões da API Business.
* Links com resposta preenchida usam o número da conta ligada à ponte, sem página pública própria. O WhatsApp abre a conversa e preenche a resposta com um código [AG-…] único. O destinatário precisa tocar em Enviar e manter o código. Abrir ou pré-visualizar o link não registra presença. O link pode ser encaminhado, mas o sistema confere o identificador do contato. Se o WhatsApp não resolver a correspondência entre número e @lid, confira manualmente. As respostas reconhecidas seguem diretamente para Consultas, sem acionar saudações e regras da caixa de entrada.

Confira as colunas Envio e Presença. Enviado é o aceite da biblioteca e não comprova entrega ou leitura. Sem resposta inclui itens ainda não enviados. O painel consulta o servidor a cada cinco segundos. Suspenda itens que ainda estejam na fila, se necessário. Pendências expiram após uma hora ou ao chegar o horário da consulta. Não há reenvio automático de envios incertos. Verifique os casos suspensos, com erro ou sem confirmação diretamente no WhatsApp. A mesma combinação de telefone, data e hora já importada será ignorada enquanto permanecer no banco. As respostas deixam de valer no horário da consulta. Recusa não cancela o compromisso no software de gestão. Fique com a ponte em execução. Respostas durante desconexões podem exigir conferência manual.

## Privacidade

Use somente com destinatários que autorizaram esse canal. Consulte PRIVACIDADE.md antes do uso. A agenda é restrita ao admin. O conteúdo cadastral fica cifrado no banco. Horários e estados operacionais ficam em claro. A tabela conserva os dados até RETENCAO_DIAS após a consulta, além do período anterior ao compromisso. A exportação ou exclusão por titular no painel inclui registros da agenda pelo telefone em dígitos ou ID de conversa conhecido. Proteja e descarte separadamente o CSV original, backups e conversas conforme sua política. A ponte é não oficial. Para uso em escala, avalie a API oficial e seus requisitos de autorização e modelos.
