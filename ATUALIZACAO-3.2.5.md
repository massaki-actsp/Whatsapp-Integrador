# WhatsApp Integrador 3.2.5

Atualização incremental da versão 3.2.4. Não há alteração do esquema do banco nem dependências novas. A aplicação continua local e usa a biblioteca não oficial whatsapp-web.js.

## Atualização da instalação existente

1. No painel, confira a fila e suspenda os lembretes que não devam ser enviados.
2. Pare a ponte e o Flask com Ctrl+C e aguarde o encerramento.
3. Faça backup privado do projeto e banco com os serviços parados. Preserve os dois .env, privado.db, zap, regras personalizadas, CSV e perfil do Chrome. Não execute configurar.py novamente e não apague sessões.
4. Extraia o ZIP em outra pasta. Para atualizar especificamente a 3.2.4, copie apenas os arquivos de código e documentação abaixo, mantendo as subpastas:
   - consultas.py, painel.py, testar.py
   - ponte/consultas.js, ponte/index.js, ponte/testar-consultas.js
   - templates/agenda.html, templates/agenda.js
   - README.md, CONSULTAS.md, CONTEXTO.md, ATUALIZACAO-3.2.5.md
5. Não substitua os arquivos de dados ou configurações. Não é necessário recriar o ambiente Python nem reinstalar o Node.

## Terminal 1 — testes e Flask

```powershell
Set-Location "C:\Users\massa\Documents\Whatsapp_Integrador-3.2"
.\zap\Scripts\python.exe testar.py
node ponte/testar-instancia.js
node ponte/testar-consultas.js
node ponte/testar-descarte.js
node ponte/testar-envio.js
.\zap\Scripts\python.exe painel.py
```

## Terminal 2 — diagnóstico

```powershell
Set-Location "C:\Users\massa\Documents\Whatsapp_Integrador-3.2"
# Caso a política bloqueie o script original, após verificar sua procedência:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
Unblock-File -LiteralPath ".\verificar-perfil.ps1"
.\verificar-perfil.ps1
node diagnostico.js --visivel
```

O diagnóstico não processa a fila. Para operar de verdade, depois de conferir a fila:

```powershell
node diagnostico.js --iniciar --visivel
```

Confirme que o painel autenticado mostra versão 3.2.5.

## Teste real — somente com autorização

- Abra http://127.0.0.1:5050 e pressione Ctrl+F5.
- Selecione **Enquete descartável por tentativa de alteração** antes de revisar e autorizar uma nova consulta fictícia, usando apenas um contato de teste autorizado e horário futuro não duplicado.
- Vote uma vez. Confira a resposta definitiva e o comprovante detalhado. A enquete deve permanecer.
- Troque a opção ou retire o voto. O terminal deve registrar "Voto posterior ou remoção ignorados" e "Primeira tentativa de alteração detectada".
- Se o comprovante já tiver sido aceito, haverá uma tentativa de apagar a enquete para todos. No Histórico, procure "Descarte por alteração acionado" e "Descarte de enquete". Confira a conversa no celular; Solicitada não comprova a exclusão remota.
- Se não for possível apagar, a resposta no banco permanece intacta. Não há exclusão local alternativa, nem repetição automática.

## Validação

Testes simulados em SQLite e Node: descarte antes/depois do aceite do comprovante, remoção antes da primeira escolha, eventos repetidos/antigos, autor indevido, alvo inválido, aceite incerto, reabertura e proteção contra exclusões duplicadas. Também são preservados os testes anteriores de fila, recibo, autenticação e instância exclusiva. Não foram enviadas mensagens reais. PostgreSQL/Supabase, Render e revogação no telefone não foram validados neste ambiente.
