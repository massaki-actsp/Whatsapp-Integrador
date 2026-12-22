'use strict';
const path=require('node:path'), fs=require('node:fs'), os=require('node:os');
const base=__dirname;
const local=require('node:module').createRequire(path.join(base,'index.js'));
const {adquirir}=require('./instancia');
const {Client,LocalAuth}=local('whatsapp-web.js');
const sondarDescarte=process.argv.includes('--sondar-descarte');
if(sondarDescarte&&process.argv.includes('--iniciar')){
    console.error('Sondagem somente leitura: não combine --sondar-descarte com --iniciar.');
    process.exit(1);
}
const teste=sondarDescarte||(process.argv.includes('--diagnostico') && !process.argv.includes('--iniciar'));
const visivel=process.argv.includes('--visivel');
console.log(teste?'Diagnóstico sem envio de mensagens.':'Ponte ativa com processamento da fila.');
console.log('Node',process.version,'WhatsApp Web JS',local('whatsapp-web.js/package.json').version);

local('dotenv').config({path:path.join(base,'.env'),quiet:true});
process.umask(0o077);
const E=process.env, key=E.PONTE_TOKEN||'', origin=new URL(E.PAINEL);
if(key.length<48 || origin.username || origin.password || origin.pathname!=='/' ||
   (origin.protocol!=='https:' && origin.origin!=='http://127.0.0.1:5050')) throw Error('Confira PAINEL e PONTE_TOKEN');
const dir=path.join(E.LOCALAPPDATA||os.homedir(),'.integrador-privado');
fs.mkdirSync(dir,{recursive:true,mode:0o700});
if(fs.lstatSync(dir).isSymbolicLink()) throw Error('Perfil inválido');
if(process.platform!=='win32')fs.chmodSync(dir,0o700);
const chrome=[E.CHROME_PATH,...[E.ProgramFiles,E['ProgramFiles(x86)'],E.LOCALAPPDATA].filter(Boolean)
    .flatMap(p=>['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'].map(x=>path.join(p,x))),
    '/usr/bin/google-chrome','/usr/bin/chromium'].find(p=>p && path.isAbsolute(p) && fs.existsSync(p));
if(!chrome) throw Error('Configure CHROME_PATH em ponte/.env');
console.log('Navegador:',path.basename(chrome));
const client=new Client({takeoverOnConflict:false,authTimeoutMs:120000,authStrategy:new LocalAuth({dataPath:dir}),webVersionCache:{type:'none'},
    puppeteer:{headless:!visivel,timeout:60000,pipe:true,handleSIGINT:false,handleSIGTERM:false,handleSIGHUP:false,executablePath:chrome,env:Object.fromEntries(
    ['PATH','Path','SystemRoot','SYSTEMROOT','LOCALAPPDATA','APPDATA','USERPROFILE','TEMP','TMP','HOME','DISPLAY','LANG','WINDIR','XDG_RUNTIME_DIR'].filter(k=>E[k]).map(k=>[k,E[k]]))}});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function post(route,obj={}){
    const r=await fetch(origin.origin+route,{method:'POST',redirect:'error',signal:AbortSignal.timeout(12000),
        headers:{'Content-Type':'application/json',Authorization:'Bearer '+key},body:JSON.stringify(obj)});
    if(!r.ok){console.warn(route,'HTTP',r.status);throw Error('Falha HTTP '+r.status);}
    return r.status===204?null:r.json();
}
const agenda=local('./consultas');
const {avaliarDescarte}=local('./descarte');
const {executarEnvio}=local('./envio');
if(!teste)agenda.vincular(client,post);
let ready=false,busy=false,result=null,preferirAgenda=true,encerrando=false, liberar=null, iniciando=null;
let timer=null, limiteTeste=null;
async function polling(){
    if(teste||busy||encerrando||(!ready&&!result))return;
    busy=true;
    try{
        if(!result){
            const job=await post('/ponte/proxima',{agenda:true,preferir_agenda:preferirAgenda});
            preferirAgenda=!preferirAgenda;
            if(!job)return;
            if(job.acao==='descartar' && job.id.startsWith('descarte:')){
                console.log('Tentativa de apagar somente a enquete original para todos.');
                const {estado,motivo}=await avaliarDescarte(client,job.alvo,false,job.aliases);
                result={id:job.id,estado,motivo_descarte:motivo};
                console.log('Diagnóstico de descarte:',motivo);
            }else{
            console.log(job.id.startsWith('recibo:')?'Recibo de presença retirado da fila.':job.modo?'Consulta retirada da fila.':'Resposta programada retirada da fila.');
            result=await executarEnvio(client,agenda,job,{ativo:()=>ready&&!encerrando});
            }
        }
        await post('/ponte/resultado',result);
        console.log('Resultado registrado:',result.estado);
        result=null;
    }catch{console.warn('Verifique a conexão e o token da ponte.');}
    finally{busy=false;}
}
function publicar(codigo){
    if(teste)return;
    post('/ponte/qr',{codigo}).catch(()=>console.warn('Não foi possível atualizar o QR.'));
}
client.on('qr',code=>{if(teste)return fechar('QR necessário. Para vincular o aparelho use --iniciar e abra o painel.',0);ready=false;publicar(code);console.log('Consulte o QR no painel administrativo.');});
client.on('authenticated',()=>publicar(''));
client.on('ready',async ()=>{
    if(sondarDescarte){
        if(encerrando)return;
        try{
            const job=await post('/ponte/diagnostico-descarte');
            if(!job?.alvo)return fechar('Nenhuma falha de descarte atual elegível para sondagem.',0);
            const {estado,motivo}=await avaliarDescarte(client,job.alvo,true,job.aliases);
            console.log('Sondagem somente leitura:',estado,';',motivo);
            return fechar('Sondagem encerrada sem solicitar exclusão ou enviar mensagens.',0);
        }catch{return fechar('Não foi possível sondar a falha de descarte.',1);}
    }
    if(teste)return fechar('Sessão pronta. Teste encerrado sem consultar a fila.',0);
    ready=true;console.log('Ponte conectada.');polling();
});
client.on('disconnected',()=>{ready=false;publicar('');void fechar('Desconectada. Encerrando para liberar o perfil.',1);});
client.on('auth_failure',()=>{ready=false;console.warn('Autenticação falhou.');});

client.on('message',async m=>{
    if(teste||encerrando||m.fromMe||m.isStatus||m.broadcast||!/@(c\.us|lid|g\.us)$/.test(m.from)||
       !['chat','image','video','document'].includes(m.type)||!m.body?.trim())return;
    const grupo=m.from.endsWith('@g.us');
    if(!grupo && await agenda.resposta(m,post))return;
    if(grupo && E.GRUPOS!=='1')return;
    for(let i=0;i<6&&!encerrando;i++){
        try{
            const chat=await m.getChat();
            await post('/mensagens',{id:m.id._serialized,titulo:chat.name||m.from,conversa:m.from,
                remetente:m.author||m.from,conteudo:m.body.trim(),data:new Date(m.timestamp*1000).toISOString()});
            if(!encerrando && !grupo && E.RESPOSTA_AUTOMATICA==='1'){
                try{
                    const r=await post('/ponte/saudacao',{contato:m.from});
                    if(r.permitido)await client.sendMessage(m.from,E.MENSAGEM_AUTOMATICA||'Bem vindo(a)! Em breve retornarei seu contato!',{sendSeen:false});
                }catch{console.warn('Saudação sem confirmação.');}
            }
            return;
        }catch{if(i<5)await sleep(1000*2**i);}
    }
    console.warn('Mensagem não registrada após seis tentativas.');
});
for(const sig of ['SIGINT','SIGTERM','SIGHUP'])process.on(sig,()=>void fechar('Encerramento solicitado.',0));
async function fechar(msg,code=1){
    if(encerrando)return;
    encerrando=true;
    ready=false;
    console.log(msg);
    clearInterval(timer);
    clearTimeout(limiteTeste);
    // Mantém o mutex durante a drenagem e o fechamento. Não faz logout.
    const limite=setTimeout(()=>{
        console.error('Tempo limite no encerramento. Confira o perfil antes de reiniciar.');
        process.exit(1);
    },95000);
    try {
        if(iniciando) await Promise.race([iniciando.catch(()=>{}),sleep(65000)]);
        const ate=Date.now()+15000;
        while(busy&&Date.now()<ate) await sleep(100);
        if(busy) console.warn('Envio em curso sem confirmação; não reenvie automaticamente.');
        await client.destroy();
        if(!busy && result){
            try { await post('/ponte/resultado',result); result=null; }
            catch { console.warn('Resultado não registrado. Confira a fila antes de novo envio.'); }
        }
    }catch{
        console.warn('Não foi possível confirmar o encerramento do Chrome. Verifique o perfil.');
        code=1;
    }finally{
        if(liberar) await liberar();
        clearTimeout(limite);
        process.exit(code);
    }
}
function falha(e){
    const bruto=String(e?.message||e);
    let causa='Erro durante a inicialização';
    if(/ProcessSingleton|profile.*in use|already running|SingletonLock/i.test(bruto))causa='Perfil ocupado pelo Chrome. Pare a outra ponte, use verificar-perfil.ps1 e, se necessário, reinicie o Windows. Não apague a sessão.';
    else if(/EACCES|EPERM|access denied|permission denied/i.test(bruto))causa='Acesso negado ao navegador ou ao perfil.';
    else if(/ERR_[A-Z_]+|ENOTFOUND|ECONNRESET/.test(bruto))causa='Falha de rede ou certificado. Confira o acesso a web.whatsapp.com.';
    else if(/timeout|timed out/i.test(bruto))causa='Tempo limite. Confira o carregamento com --visivel.';
    else if(/launch|spawn|ENOENT/i.test(bruto))causa='Falha ao abrir o navegador. Confira CHROME_PATH em ponte/.env.';
    else if(/execution context|target closed|session closed/i.test(bruto))causa='A página foi fechada ou recarregada durante a inicialização.';
    fechar('[ERRO] '+causa);
}
client.on('authenticated',()=>console.log('Autenticado. Aguardando inicialização.'));
client.on('loading_screen',pct=>console.log('Carregamento:',pct+'%'));
client.on('auth_failure',()=>fechar('Falha de autenticação.'));
process.on('unhandledRejection',falha);
async function iniciar(){
    try {
        liberar=await adquirir(dir);
    } catch {
        console.error('[PERFIL OCUPADO] Outra instância do Integrador ou serviço usa o mutex local. Não abra outro Chrome.');
        process.exitCode=1;
        return;
    }
    if(encerrando){await liberar();return;}
    console.log('Instância exclusiva adquirida.');
    try {
        const status=await post('/ponte/status');
    if(status?.versao!=='3.2.8')throw Error('Versão incompatível.');
        console.log('Painel autenticado; versão:',status.versao,'; fila:',JSON.stringify(status.agenda));
    } catch {
        console.error('Não foi possível validar painel/token ou versão. Nenhuma tarefa retirada.');
        await fechar('Confira se o Flask 3.2.8 está rodando.',1);return;
    }
    if(encerrando)return;
    timer=setInterval(polling,2500);
    if(teste)limiteTeste=setTimeout(()=>fechar('Tempo limite de diagnóstico. Repita com --visivel.'),160000);
    iniciando=client.initialize();
    iniciando.catch(falha);
}
iniciar().catch(falha);
