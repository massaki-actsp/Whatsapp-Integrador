# WhatsApp Integrador 3.2.8

## Validação da conversa por LID e telefone (3.2.8)

O teste real 3.2.7 retornou id_conversa_divergente. O cadastro da enquete contém dois endereços autorizados, @lid e @c.us. A versão 3.2.8 interpreta o objeto Wid e admite um alias distinto somente quando consta no cadastro e a função de resolução de LID/telefone da biblioteca confirma o par, mantendo a comparação exata da mensagem, autoria, tipo e capacidade de revogação. Não compara meramente os dígitos nem aceita grupos. A sondagem continua somente leitura; a exclusão real ainda precisa ser validada. Veja ATUALIZACAO-3.2.8.md.

## Normalização do identificador interno (3.2.7)

O teste real de sondagem 3.2.6 retornou identidade_divergente. Na dependência instalada, Utils.getMessageModel normaliza a representação interna $1 para _serialized. O descarte acessava diretamente o modelo bruto do navegador e exigia apenas _serialized para a chave da mensagem. A versão 3.2.7 verifica as duas representações, mantém a comparação exata da chave, ID, conversa e autoria e rejeita representações conflitantes. Novos motivos discriminam o campo divergente. Os testes simulados passaram; a sondagem real ainda precisa confirmar esta hipótese. Nenhuma exclusão anterior é repetida automaticamente. Veja ATUALIZACAO-3.2.7.md.

## Diagnóstico do descarte (3.2.6)

O resultado Indisponível agora inclui um código de causa, sem dados pessoais, no terminal e no Histórico. Para investigar a última falha atual de descarte sem repetir o envio ou a exclusão, pare a ponte operacional, inicie Flask 3.2.6 e execute `node diagnostico.js --sondar-descarte --visivel`. A sondagem não consome a fila, não envia mensagens, não solicita exclusão e não modifica o registro; valida o alvo, tipo, propriedade, capacidade de revogação e módulo de comando. Não combine com --iniciar. A disponibilidade verificada agora não comprova o que aconteceu no momento da falha anterior. Leia ATUALIZACAO-3.2.6.md. As proteções contra exclusão local ou não autorizada continuam intactas.

## Enquete descartável por tentativa de alteração (3.2.5)

Na agenda, antes de clicar em Revisar lista, escolha **Enquete descartável por tentativa de alteração**. A primeira resposta válida é definitiva, e o comprovante é enviado normalmente. A enquete permanece visível até a primeira tentativa de trocar ou remover o voto. Uma ocorrência válida aciona um único descarte persistente por enquete; se o comprovante ainda estiver pendente, o servidor espera o aceite do envio antes de disponibilizar o descarte à ponte. Eventos antigos, repetições da mesma escolha, remoções antes da resposta inicial e remetentes não vinculados não acionam o descarte.

As quatro modalidades são: Enquete no WhatsApp (padrão), Enquete descartável imediata, Enquete descartável por tentativa de alteração e Links com resposta preenchida. A escolha vale apenas para novos cadastros; os registros existentes mantêm o modo original. A reabertura com autorização invalida a enquete anterior, cancela trabalhos pendentes e mantém o modo escolhido para o novo ciclo.

O Histórico registra a primeira resposta, o evento "Descarte por alteração acionado" e o resultado do descarte. Solicitada significa aceite da solicitação pela biblioteca, não confirmação de remoção no celular; Indisponível e Verificar exclusão não são repetidos automaticamente. Sem aceite do envio do comprovante, não há descarte. O modo não trava os controles do WhatsApp diretamente; depende da disponibilidade de Apagar para todos.

Não há nova migração sobre a 3.2.4. Preserve banco, chaves, sessão, arquivos .env e ambiente zap. Atualize ponte e Flask juntos. Consulte ATUALIZACAO-3.2.5.md para o roteiro.

## Diagnóstico de envio e recuperação da fila (3.2.4)

A ponte indica a etapa destinatario, preparacao ou envio e a categoria de falha sem expor números, tokens ou conteúdo das mensagens. Exceções temporárias durante a resolução do destinatário permitem até três tentativas apenas de identificação, não do envio. Não há repetição automática de sendMessage. A causa exata da falha histórica 3.2.3 permanece desconhecida, pois o log antigo não registrava a etapa.

No painel, Tentar novamente está disponível para consultas futuras em Falhou, sem resposta nem identificador de enquete. O administrador deve confirmar no próprio WhatsApp que nenhuma mensagem foi recebida antes de autorizar; a nova tentativa preserva o formato original e a deduplicação. Envios com resultado incerto não podem ser repetidos por essa ação. A versão não exige nova migração sobre a 3.2.3.

Leia ATUALIZACAO-3.2.4.md.

## Enquete descartável (3.2.3)

Selecione Enquete descartável na agenda antes de revisar e autorizar o lote. Enquete no WhatsApp permanece o modo padrão e não solicita descarte. A confirmação é definitiva no banco. O recibo contém nome, data e horário do CSV; confirme que os contatos estão autorizados a receber esses dados. Depois de o envio do recibo ser aceito pela biblioteca (não implica entrega), a fila agenda uma tentativa única de revogar a enquete original para todos. O alvo deve ser uma mensagem de enquete enviada pela própria conta, com ID serializado e conversa individual correspondentes. Se a mensagem não puder ser revogada, o sistema não usa exclusão local, preserva a confirmação e registra Indisponível. Se a solicitação for aceita pelo cliente, registra Solicitada (não garante exclusão no dispositivo remoto). Falhas após iniciar a solicitação ficam Verificar exclusão, sem repetição automática. O modo depende de funções internas usadas pela versão instalada do WhatsApp Web e pode se tornar indisponível por mudanças da plataforma.

A versão 3.2.3 reutiliza a tabela agenda_eventos, sem migração extra sobre a 3.2.2. Consulte ATUALIZACAO-3.2.3.md.

## Enquetes com primeira resposta definitiva (3.2.2)

A primeira resposta válida registrada é definitiva (Confirmada ou Não comparecerá). Votos posteriores e remoções são ignorados e registrados no histórico. A enquete no WhatsApp pode continuar visualmente editável; o bloqueio ocorre no banco e não no aplicativo do destinatário. O primeiro voto registrado pelo servidor é a referência, não necessariamente o primeiro voto cronológico caso a conexão esteja interrompida.

A confirmação do registro gera um único recibo persistente na fila, com destino ao identificador autorizado que votou. Não há reenvio automático quando a entrega é incerta. O recibo expira após uma hora ou no horário do compromisso se ainda não retirado. Enviado significa aceite da biblioteca, não entrega. Respostas anteriores à atualização ficam definitivas e não recebem recibos retroativos.

O botão Reabrir (admin) solicita motivo e autorização explícita, cancela recibos ainda pendentes e cria uma nova enquete na fila, invalidando a anterior no banco. Aguarde a conclusão de recibos em envio antes de reabrir. O histórico mostra os 100 eventos mais recentes por consulta, inclusive o resultado da fila dos recibos; os eventos permanecem até a exclusão ou retenção da consulta. Não representa auditoria criptograficamente inviolável. Não escreva dados sensíveis no motivo.

Para atualizar 3.2/3.2.1, siga ATUALIZACAO-3.2.2.md. SQLite cria a tabela agenda_eventos automaticamente; PostgreSQL existente requer atualizar-3.2.2.sql como proprietário. Atualize Flask e Node conjuntamente.

## Confirmação de presença nominal

Ao abrir Confirmar no formato de links, a resposta preenchida será **Confirmado - Nome**, utilizando o nome cadastrado no CSV. O destinatário ainda deve tocar em Enviar. A recusa e os links antigos mantêm o código, e as enquetes permanecem inalteradas. A confirmação nominal verifica o identificador do contato e o nome contra os registros de links retidos, aceitando somente uma consulta identificada inequivocamente, anteriormente enviada com o novo formato e ainda futura. Em caso de múltiplos registros, não confirma automaticamente: confira no WhatsApp. Sem identificador na resposta, um link antigo reutilizado após exclusão/expiração da retenção pode ser indistinguível de outro novo; para rastreabilidade plena use enquete ou links com código. O nome vai no texto/URL recebido pelo titular.

Atualize Flask e Node em conjunto; nesta distribuição, o diagnóstico deve mostrar versão 3.2.8. A 3.2.2 exige a criação da tabela de eventos (automática em SQLite). Preserve o ambiente ativo, .env, banco, sessão, regras e CSV.

Atualização incremental da versão 3.1. Flask, SQLite/PostgreSQL, interface e fluxos existentes foram preservados. Veja DIAGNOSTICO-3.2.md para limites e resultados.

## Atualizar a instalação existente (Windows)

1. Revise a fila no painel e suspenda os lembretes que não devem ser enviados. Encerre a ponte e o Flask com Ctrl+C nos terminais originais. Aguarde o término. Faça um backup privado do projeto e do banco com os serviços parados. Preserve os dois .env, privado.db, regras.local.json, zap, perfil do Chrome e chaves. Não execute configurar.py nem corrigir_env.py novamente.
2. Extraia o ZIP em uma pasta separada; copie os arquivos distribuídos para a pasta existente, mesclando ponte e templates. O ZIP não contém arquivos de configuração reais, banco, perfil, dependências instaladas ou CSV de pacientes. Se regras.json ou modelo-consultas.csv foram personalizados, preserve sua cópia local antes de sobrescrever. Não copie por cima de uma instalação antiga de versão diferente sem revisão.
3. Se usa PostgreSQL 3.1, aplique atualizar-3.2.sql como proprietário do esquema antes de iniciar. Para SQLite, a coluna reclamado é criada automaticamente, sem apagar registros. Não execute supabase.sql de novo em banco existente.

### Terminal 1 — testes e Flask

    Set-Location 'C:\Users\massa\Documents\Whatsapp_Integrador-3.2'
    .\zap\Scripts\python.exe testar.py
    node ponte/testar-instancia.js
    node ponte/testar-consultas.js
    node ponte/testar-descarte.js
    node ponte/testar-envio.js
    .\zap\Scripts\python.exe painel.py

Os testes são isolados e não enviam WhatsApp. Se as dependências faltarem: use os comandos de instalação da seção abaixo; não é necessário recriar zap.

### Terminal 2 — inspeção e diagnóstico sem envio

    Set-Location 'C:\Users\massa\Documents\Whatsapp_Integrador-3.2'
    .\verificar-perfil.ps1
    node diagnostico.js --visivel

Se o script identificar processos, pare a ponte original normalmente. Se o perfil continuar ocupado, reinicie o Windows após salvar o trabalho; confira de novo. Não use taskkill /IM chrome.exe, não apague SingletonLock nem session, não execute duas pontes e não use logout para liberar o perfil. O script só imprime nomes/PIDs/PPIDs correspondentes e pode não detectar processos sem permissão de leitura.

Ao iniciar, espere Instância exclusiva adquirida e Painel autenticado. Se a sessão já estiver ligada, espere Sessão pronta. Teste encerrado sem consultar a fila. Se o QR for necessário, o diagnóstico termina sem vincular nem enviar. O diagnóstico não lê a fila de tarefas; consulta somente contagens agregadas via token. A janela do Chrome pode carregar conversas; não compartilhe imagens dela.

### Terminal 2 — operação real, somente após conferir e autorizar a fila

    node diagnostico.js --iniciar --visivel

OU, para o modo normal sem janela:

    node ponte/index.js

Escolha apenas um. Ambos usam exatamente a mesma implementação. A operação real pode enviar lembretes e respostas já autorizados, inclusive boas-vindas. Observe os logs e o painel http://127.0.0.1:5050. Para parar, Ctrl+C uma vez e aguarde até 95 s; não feche o terminal abruptamente. Se o Chrome ficar órfão, a mensagem de perfil ocupado pode persistir: o mutex só coordena as pontes 3.2 na mesma máquina; a proteção do próprio Chrome continua necessária.

## Alterações funcionais

- Bloqueio exclusivo local por perfil, compartilhado pelos dois comandos. Uma segunda instância é recusada antes de inicializar o Chrome. A porta de loopback é derivada do caminho canônico; uma colisão com outro serviço também bloqueia de forma segura.
- Encerramento com drenagem limitada e client.destroy(), sem logout ou exclusão da sessão. Falhas e desconexões encerram a ponte. Logs não exibem códigos QR, tokens, números ou textos.
- Consulta autenticada de status, sem consumir a fila. Alternância de preferência na fila evita que respostas programadas monopolizem lembretes.
- A janela de 1 hora foi preservada: não prolongamos autorizações silenciosamente. Lembretes futuros expirados e nunca retirados podem ser renovados individualmente pelo admin, com confirmação explícita. Não há renovação para envios incertos. Enviando fica em Verificar envio após 15 minutos da retirada; não reenvia automaticamente.
- Agendamento de 24/48 horas, integração real e implantação continuam pendentes.

# Integrador 3 · instalação privada

Uma conta de WhatsApp, um administrador e um leitor opcional. Comece em ambiente de teste. O Flask faz login local por senha mesmo com o banco no Supabase. Esta versão não usa Supabase Auth nem chaves de API do Supabase. Não publique o painel antigo.

## Windows PowerShell

1. Pare o painel e a ponte antigos com Ctrl+C. Guarde uma cópia protegida do projeto antigo. Extraia o ZIP em pasta nova, privada, fora de diretórios de sincronização. Entre na pasta que contém painel.py. Não copie o .env, o index.js, o fila.db ou o perfil do Chrome antigo. O banco novo começa vazio. As mensagens antigas e pendências da gestão continuam no banco antigo e precisam de tratamento separado.
2. Use Python 3.12 (versão testada), Node.js 24.15 ou mais recente da linha 24 e Chrome atualizado. Execute uma linha de cada vez.

```powershell
python -m venv zap
.\zap\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python testar.py
python configurar.py
.\proteger.ps1
npm.cmd --prefix ponte ci --omit=optional --ignore-scripts
npm.cmd --prefix ponte audit --include=optional
```

Se não puder ativar o ambiente, após criá-lo use .\zap\Scripts\python.exe no lugar de python. Se a execução de proteger.ps1 estiver restrita, configure as permissões manualmente nas propriedades de segurança do Windows antes de conectar. Use uma conta de sistema exclusiva sem privilégios de administrador. Restrinja a pasta do projeto e %LOCALAPPDATA%\.integrador-privado à conta de execução. O script substitui as permissões nos dois arquivos .env, no perfil e no privado.db quando existir. Repita-o com os serviços parados após a primeira criação do banco. Use BitLocker ou proteção equivalente, inclusive para cópias de segurança.

3. O configurador solicita a senha de admin (mínimo 14 caracteres) e oferece ativar leitor. Use senhas únicas e um gerenciador. O leitor vê todas as mensagens retidas pelo painel, sem permissão para regras, QR, exportação ou exclusão. Não compartilhe as contas. Para revogar o leitor, remova LEITOR_HASH e reinicie o Flask. Para trocar senha, gere o novo hash com python configurar.py --hash e atualize o campo entre aspas simples. Reinicie para invalidar sessões. Não altere CHAVE_DADOS em banco existente sem migrar os dados. Perder a chave inviabiliza a leitura. Armazene uma cópia separada em cofre.
4. Opcionalmente importe regras antigas. Antes, selecione o banco de destino (local por padrão, ou configure Supabase). O importador abre a origem em modo leitura. Ajuste o caminho.

```powershell
python importar_regras.py "C:\Users\massa\Documents\whatsapp-flask\fila.db"
```

As regras entram pausadas. Valide os destinos antes de ativar. Para gestão externa, revise regras.json e guarde sua cópia privada como regras.local.json. Defina URL_GESTAO e TOKEN_GESTAO no .env do Flask apenas com destino autorizado. Sem URL, a integração com a gestão fica desligada. Um destino HTTPS recebe os dados completos das mensagens que correspondem às regras. O modo local permite também o simulador anterior em http://127.0.0.1:5051/api. Pendências usam a URL vigente em cada tentativa. Não troque o destino com pendências sem revisá-las.

5. Em dois terminais separados na raiz:

```powershell
.\zap\Scripts\python.exe painel.py
```

```powershell
node ponte/index.js
```

6. Abra http://127.0.0.1:5050 e entre como admin. Em Privacidade e conexão, confirme a senha e clique em Ver QR Code. Na primeira vez, vincule o aparelho pelo WhatsApp. Se o QR expirar, solicite o atual. Não envie capturas. Revogue o aparelho antigo pelo celular após validar o novo. O QR fica apenas em memória no servidor por até 25 s e na tela por até 20 s. A validade real é determinada pelo WhatsApp. Em caso de suspeita de exposição desconecte o dispositivo pelo celular e troque PONTE_TOKEN nos dois serviços. A sessão LocalAuth é uma credencial de alto risco. O perfil é mantido no disco do usuário, fora do repositório, sem criptografia adicional do aplicativo. Proteja o volume e restrinja o acesso. Não use o mesmo perfil simultaneamente em duas instâncias.

7. Use outro número autorizado para testar uma regra. Responder ao remetente aceita IDs individuais @lid e @c.us. Buscar dentro da mensagem compara palavras completas. Cada ID novo pode gerar um envio, com prioridade à frase mais longa. Grupos ficam desativados. Para receber grupos, avalie a base legal e defina GRUPOS=1 nos dois .env. Grupos não recebem respostas. Para boas-vindas, configure RESPOSTA_AUTOMATICA=1 e MENSAGEM_AUTOMATICA no .env da ponte. A reserva dura 24 h mesmo se o envio falhar. As boas-vindas podem ocorrer junto com a regra. Evite textos que gerem ciclos com outros robôs. Não há recuperação de mensagens durante indisponibilidade e uma falha depois de seis tentativas pode perder uma mensagem. Enviada significa aceite da biblioteca, não leitura.

## Render e Supabase

Consulte NUVEM.md antes da implantação e PRIVACIDADE.md antes de usar dados pessoais. Nenhum serviço externo é criado pelo ZIP.
