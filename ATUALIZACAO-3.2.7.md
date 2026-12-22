# WhatsApp Integrador 3.2.7 — identidade da enquete

O teste real da versão anterior retornou identidade_divergente. Na biblioteca instalada, Utils.getMessageModel normaliza a propriedade interna $1 para _serialized. O adaptador de descarte acessava o modelo bruto e exigia _serialized. Agora as duas representações são aceitas, desde que coincidam com a chave original; se ambas estiverem presentes e divergirem, o comando é bloqueado. Tipo da mensagem, autoria, identificador individual, destinatário e capacidade de revogação permanecem verificados.

## Atualização sobre 3.2.6

Pare os dois terminais, faça backup privado com serviços parados, extraia o ZIP em outra pasta e copie os arquivos alterados, mesclando as subpastas: consultas.py, painel.py, ponte/descarte.js, ponte/index.js, ponte/testar-descarte.js, README.md, CONSULTAS.md, CONTEXTO.md, ATUALIZACAO-3.2.7.md. Preserve .env, ponte/.env, banco, ambiente zap, CSV, regras e sessão. Não há nova migração ou dependência.

## Terminal 1

```powershell
Set-Location "C:\Users\massa\Documents\Whatsapp_Integrador-3.2"
.\zap\Scripts\python.exe testar.py
node ponte/testar-descarte.js
.\zap\Scripts\python.exe painel.py
```

## Terminal 2

```powershell
Set-Location "C:\Users\massa\Documents\Whatsapp_Integrador-3.2"
node diagnostico.js --sondar-descarte --visivel
```

O comando termina sozinho após sondar a última falha elegível; é esperado que a janela do Chrome se feche. Não exclui, não envia, não consome a fila. Se a saída for Disponível; validacoes_aprovadas, as verificações atuais passaram. Se retornar id_serial_divergente, id_mensagem_divergente ou id_conversa_divergente, o campo correspondente não coincide. Se retornar revogacao_nao_permitida, o WhatsApp Web informa que o recurso não está disponível para essa mensagem. Não force exclusões.

O modo operacional é `node diagnostico.js --iniciar --visivel`, mas processa a fila de envios reais. Confira pendências antes de ativá-lo. Não há reexecução automática de excluões anteriores.

O erro de encerramento reportado pelo Windows durante o teste anterior não demonstra novo conflito de perfil: verifique os processos com verificar-perfil.ps1 antes de reiniciar. Não force o fechamento de todos os processos Chrome, não apague a sessão. A causa específica desse aviso não foi validada neste ambiente.

Testes simulados SQLite e Node passaram, inclusive chave $1, formato _serialized, conflito de representação e divergência de ID/conversa. A exclusão no WhatsApp e PostgreSQL/Supabase ainda não foram validados. Não foi realizado envio real.
