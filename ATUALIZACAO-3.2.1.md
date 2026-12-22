# Atualização 3.2.1

Ajuste pedido: substituir Confirmar [AG-...] por Confirmado - Nome na resposta preenchida do link. O nome vem do CSV. O texto de recusa, as enquetes e a compatibilidade com retornos antigos identificados por código foram preservados. A identificação nominal só confirma quando há uma única consulta identificada, enviada com o novo formato, futura e com remetente correspondente. Não há garantia de vinculação única de links antigos após remoção de registros; prefira enquete se isso for importante.

## Instalação sobre a 3.2

1. Pare a ponte e o Flask usando Ctrl+C. Faça backup privado.
2. Substitua somente consultas.py, painel.py, testar.py, ponte/consultas.js, ponte/index.js, ponte/testar-consultas.js e templates/agenda.js pelos arquivos deste ZIP. Atualize também README.md, CONSULTAS.md e PRIVACIDADE.md, se desejar.
3. Preserve os dois .env, o banco, o CSV, as regras personalizadas, sessão e zap; não reconfigure. Nenhuma migração nova para banco 3.2. 
4. No PowerShell, execute:
   .\zap\Scripts\python.exe testar.py
   node ponte/testar-consultas.js
   node ponte/testar-instancia.js
5. Terminal 1: .\zap\Scripts\python.exe painel.py
6. Terminal 2: node diagnostico.js --visivel
7. Após revisar a fila e autorizar o envio: node diagnostico.js --iniciar --visivel

Testes simulados aprovados com contatos fictícios: confirmação com nome, nome incorreto, remetente incorreto, ambiguidade entre consultas, recusa com código, enquetes. Nenhum envio real foi efetuado. A instalação ativa não foi modificada. A validação real do fluxo nominal ainda precisa ser feita com um contato autorizado.
