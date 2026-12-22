# WhatsApp Integrador 3.2.8 — identidade da conversa

A sondagem real 3.2.7 retornou id_conversa_divergente. Os registros confirmam a presença do par @lid/@c.us no cadastro original. A atualização trata as representações de Wid e valida o alias alternativo pelo vínculo armazenado e pela função enforceLidAndPnRetrieval da biblioteca. O código jamais aceita apenas a coincidência de dígitos, grupos, endereços não cadastrados ou vínculos divergentes. A chave e o ID original da enquete permanecem obrigatórios.

## Atualizar sobre 3.2.7

Pare a ponte e Flask. Faça backup privado e extraia o ZIP em outra pasta. Copie apenas consultas.py, painel.py, testar.py, ponte/descarte.js, ponte/index.js, ponte/testar-descarte.js, README.md, CONSULTAS.md, CONTEXTO.md e ATUALIZACAO-3.2.8.md, preservando as subpastas. Não substitua os .env, banco, sessão, zap, regras ou CSV. Não há migração de banco ou novas dependências.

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
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
Unblock-File -LiteralPath ".\verificar-perfil.ps1"
.\verificar-perfil.ps1
node diagnostico.js --sondar-descarte --visivel
```

Desbloqueie somente o script confiável do pacote. A política alterada vale apenas para este processo PowerShell e não modifica políticas administrativas. A sondagem encerra automaticamente o Chrome. Não envia mensagens, nem solicita exclusão ou consome a fila. Verifique a versão 3.2.8 no log.

| Código | Significado |
|---|---|
| validacoes_aprovadas | As verificações atuais passaram, não prova exclusão. |
| formato_conversa_nao_reconhecido | Nenhum endereço individual válido foi extraído do Wid. |
| alias_conversa_nao_autorizado | O endereço não consta nos aliases autorizados. |
| alias_conversa_sem_vinculo | Não foi possível confirmar o par atual LID/telefone. |
| revogacao_nao_permitida | O WhatsApp não permite a revogação da mensagem conforme a verificação interna. |

As falhas anteriores não são repetidas automaticamente. Antes de utilizar --iniciar, confira as mensagens pendentes na fila. A sondagem pode consultar a resolução de identificadores do próprio WhatsApp, mas não envia mensagens ao destinatário. Nenhum identificador é impresso. Os testes de SQLite e JavaScript simulados passaram (vínculo correto, alias indevido e divergências); a sondagem real, a exclusão efetiva e PostgreSQL/Supabase seguem pendentes.
