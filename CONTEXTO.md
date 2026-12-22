# Continuidade 3.2.8

Sondagem real 3.2.7 confirmou chave e ID da mensagem, mas apontou divergência de conversa. O cadastro contém aliases @lid e @c.us. Agora a equivalência de conversa exige identificação individual, alias cadastrado e correspondência atual do par pela biblioteca. Testes simulados aprovados; sondagem real pendente.

# Continuidade 3.2.7

Sondagem real 3.2.6 retornou identidade_divergente. Corrigida a incompatibilidade encontrada entre o modelo bruto e a normalização de _serialized/$1 usada por whatsapp-web.js 1.34.8. Validação em teste simulado concluída, confirmação no WhatsApp pendente.

# Continuidade 3.2.6

O teste real 3.2.5 acionou corretamente o descarte, mas retornou Indisponível. O identificador do alvo armazenado estava consistente. A versão 3.2.6 discrimina a causa da indisponibilidade e inclui uma sondagem somente leitura. Não garante revogação nem desativa verificações de propriedade, tipo de mensagem, destinatário ou capacidade.

# Continuidade 3.2.5

Nova opção de descarte acionado pela primeira tentativa real de alteração/remoção de voto, com gatilho persistente e exigência de aceite do comprovante. As opções anteriores foram mantidas. Leia ATUALIZACAO-3.2.5.md.

# Continuidade 3.2

Leia README.md e DIAGNOSTICO-3.2.md primeiro. O histórico 3.1 abaixo foi preservado; o diagnóstico e a ponte agora têm implementação unificada. O conflito real ainda depende da verificação no ambiente Windows ativo.

# Continuidade do Integrador 3.1

O pacote contém a versão 3.1 fornecida na conversa e os utilitários posteriores corrigir_env.py e diagnostico.js na raiz. Não é um backup do computador Windows. Alterações locais posteriores precisam ser conferidas. A conta anterior não fez publicação no Render nem configurou um Supabase real.

## Execução no computador original

Windows PowerShell, pasta $HOME\Documents\whatsapp-flask, Python com ambiente zap (também apareceu .zap no prompt), Node 24.15.0, whatsapp-web.js 1.34.8 e Chrome. Preferir caminho explícito do Python. O reparador corrigiu a ausência de CHAVE_DADOS e o painel iniciou. Não executar configurar.py ou corrigir_env.py novamente em uma instalação funcional. Não substituir chaves nem misturar arquivos de versões antigas. Uma instalação do zero requer o procedimento do README.

Terminal 1 na raiz do projeto

    .\zap\Scripts\python.exe painel.py

Painel em http://127.0.0.1:5050/ com login admin. Terminal 2 para diagnóstico sem enviar mensagens, após confirmar que nenhuma ponte está usando o perfil

    node diagnostico.js --visivel

Para operação normal escolha uma única alternativa. Ambas podem consumir a fila e enviar mensagens reais. Confira as pendências antes.

    node diagnostico.js --iniciar --visivel

ou

    node ponte/index.js

O diagnóstico é uma cópia adaptada da ponte, com erros mais detalhados. Se alterar a ponte, mantenha os fluxos compatíveis ou unifique-os. Não usar os antigos app.py ou index-painel.js. O simulador de gestão não é necessário para a agenda.

## Último bloqueio sem resolução confirmada

O diagnóstico retornou “The browser is already running for … .integrador-privado/session”. No Windows, o diretório é %LOCALAPPDATA%\.integrador-privado\session. A consulta de processos mostrou um Chrome principal e oito filhos usando esse perfil. Não há confirmação de que o processo pai era Node, de que o perfil foi liberado ou de que a fila voltou a andar. Identificar os processos atuais e a ponte ativa antes de intervir. Não reutilizar PIDs de logs antigos, apagar o perfil, encerrar indiscriminadamente o Chrome ou duplicar sessões. Priorizar encerramento normal, proteção de instância única e saída limpa.

## Fluxos que devem ser preservados

- Flask/Waitress, SQLite local ou PostgreSQL no Supabase, login admin/leitor, QR com nova confirmação de senha, criptografia e retenção. Configuração separada do servidor e da ponte. NUVEM.md e PRIVACIDADE.md descrevem limites e configuração.
- Mensagens, regras por frase exata ou contida, número fixo ou resposta ao próprio remetente, boas-vindas opcionais e API de gestão configurável.
- Agenda do administrador por CSV UTF-8. Envio após revisão e confirmação, sem agendamento antecipado. Enquete de escolha única ou links wa.me com código individual e ação Enviar. Respostas Confirmar e Não poderei comparecer. Não há API oficial da Meta integrada.
- O telefone sem + é esperado. A ponte só consulta /ponte/proxima após ready, com agenda=true. Pendências expiram após uma hora ou no horário marcado. A mesma combinação de telefone e horário não é reinserida enquanto o registro existir. Não reenviar sem verificar entrega e autorização.
- Testes anteriores com dados simulados em SQLite, PostgreSQL local e navegador. Ver testar.py e ponte/testar-consultas.js. Envio de consultas e retorno no WhatsApp real seguem sem validação. Os relatórios npm são históricos. A biblioteca é não oficial.

Foram excluídos segredos, bancos, sessões, registros de pacientes e dependências instaladas. O modelo CSV está vazio. Não pedir ao usuário para compartilhar .env, token, senha, QR, histórico ou lista real.
