# Nota 3.2

Em banco já existente 3.1, aplique atualizar-3.2.sql antes do deploy. Atualize Flask e ponte em conjunto. A ponte local mantém sua sessão; o mutex não é distribuído entre máquinas. Nenhum serviço externo foi criado ou validado nesta atualização.

# Configuração do ambiente na nuvem

1. Crie um projeto Supabase dedicado em região aprovada. Ative MFA para administradores, restrições de rede quando disponíveis e revisão de backups. Execute supabase.sql uma vez como proprietário. Ele cria o esquema zap_privado fora dos esquemas expostos pela API e o login restrito zap_app. Não inclua o esquema na Data API. Defina senha aleatória para zap_app por conexão administrativa com TLS, usando o comando interativo do psql abaixo. Não registre senha em SQL versionado ou histórico.

    \password zap_app

2. Utilize a conexão direta ou o pooler em modo sessão (porta 5432). Baixe a CA oficial do banco. O driver usa sslmode=verify-full. Use o hostname correspondente ao certificado. Nunca desligue a validação. Restrinja origens no firewall ao ambiente aprovado. A política RLS permite ao backend acessar o conjunto inteiro desta única conta. O controle de admin/leitor ocorre no Flask. Para múltiplas empresas, isole projetos e segredos. Não há isolamento entre empresas em um só banco.

3. Publique apenas os arquivos distribuídos, em repositório privado novo. No Render, crie um Web Service Python 3.12, uma única instância, comando de build `pip install -r requirements.txt` e início `python painel.py`. Não use múltiplos processos. As sessões, os limites de tentativas e o QR ficam em memória e são descartados ao reiniciar. Em produção use HTTPS obrigatório, controle de acesso adicional com MFA no proxy e limite de tráfego na borda. O limite interno de 10 tentativas por minuto é global e pode bloquear usuários legítimos. Restrinja a origem para evitar acesso direto fora do proxy.

4. Defina variáveis secretas no Render, sem copiar aspas do .env. Nunca envie os arquivos .env ao GitHub. Configure o certificado CA em Secret Files como supabase.crt. Use credenciais de produção próprias.

| Variável | Valor |
| --- | --- |
| NUVEM | 1 |
| HOST_PUBLICO | domínio exato do painel, sem https, porta ou barra |
| PGHOST | nome DNS fornecido pelo Supabase |
| PGUSER | zap_app na conexão direta ou zap_app.<referência> no pooler |
| PGPASSWORD | senha exclusiva de zap_app |
| PGPORT | 5432 |
| PGDATABASE | postgres |
| PGSSLROOTCERT | /etc/secrets/supabase.crt |
| ADMIN_HASH | hash scrypt produzido pelo configurador |
| LEITOR_HASH | opcional, omita para desabilitar |
| CHAVE_DADOS | chave Fernet gerada pelo configurador, separada do banco |
| PONTE_TOKEN | segredo aleatório exclusivo compartilhado somente com a ponte |
| RETENCAO_DIAS | 7 por padrão, permitido 1 a 90 |
| URL_GESTAO e TOKEN_GESTAO | opcionais, conforme contrato com a gestão |

Nunca use a conta postgres, service_role ou dados de acesso ao banco na ponte. Para produção gere os segredos com configurar.py em pasta privada separada, transfira via gerenciador de segredos e guarde a chave fora do banco. O banco local não é sincronizado com o Supabase. Para importar regras diretamente, configure o cliente local com as variáveis PG apontando ao destino e a chave de produção, restrinja a rede e execute o importador uma vez.

5. Mantenha a ponte em computador protegido ou máquina privada dedicada com Chrome, disco persistente criptografado e usuário sem privilégios. Instale apenas a pasta ponte e execute npm ci conforme README. Em ponte/.env defina PAINEL=https://seu-dominio, PONTE_TOKEN idêntico ao Flask e, se necessário, CHROME_PATH absoluto. O endereço deve ser a origem final, sem redirecionamentos. Não há servidor HTTP na ponte. Não exponha portas do Chrome. A ponte precisa estar ligada para receber mensagens. O token permite inserir mensagens e consumir tarefas, portanto trate-o como senha. A sessão não é transferida para o Render nesta configuração.

6. Antes de usar em produção, confirme a rejeição de acesso anônimo, certificado TLS, restrição de usuário do banco, cookies Secure, logout e expiração em 30 minutos. Faça teste com um número autorizado, verifique os logs e restauração de backup. Em domínio próprio, vincule o domínio no Render e somente depois configure o CNAME www para o hostname do serviço. Não sobrescreva uma entrada de site em uso. Altere HOST_PUBLICO e PAINEL para o mesmo domínio.
