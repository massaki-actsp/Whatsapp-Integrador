'use strict';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const jidValido=x=>typeof x==='string'&&/^[0-9]+@(lid|c\.us)$/.test(x);
function classificarErro(e){
    const m=String(e?.message||e);
    if(/WAWeb|webpack|module not found|cannot find module|not a function|is undefined/i.test(m))return 'modulo_whatsapp';
    if(/execution context|target closed|session closed|detached frame|navigat/i.test(m))return 'contexto';
    if(/timeout|timed out/i.test(m))return 'tempo_limite';
    if(/network|ERR_|ENOTFOUND|ECONNRESET|offline/i.test(m))return 'rede';
    return 'outro';
}
async function executarEnvio(client,agenda,job,{ativo=()=>true,esperar=pause,log=console.warn}={}){
    const out={id:job.id,estado:'Falhou',ciclo_enquete:job.ciclo_enquete};
    let jid=null;
    let etapa='destinatario';
    const falha=(causa)=>{
        out.falha_etapa=etapa;
        out.falha_causa=causa;
        log('[ENVIO] etapa='+etapa+'; causa='+causa+'; estado='+out.estado);
        return out;
    };
    if(!ativo())return falha('interrompido');
    if(jidValido(job.telefone))jid=job.telefone;
    else if(typeof job.telefone==='string'&&/^[1-9][0-9]{7,14}$/.test(job.telefone)){
        for(let i=0;i<3;i++){
            try{
                if(!ativo())return falha('interrompido');
                const r=await client.getNumberId(job.telefone);
                if(!r){out.estado='Número inválido';return out;}
                jid=typeof r==='string'?r:r._serialized;
                if(!jidValido(jid))return falha('resultado_invalido');
                break;
            }catch(e){
                const causa=classificarErro(e);
                log('[DESTINATARIO] tentativa '+(i+1)+'/3; causa='+causa);
                if(i===2)return falha(causa);
                await esperar(i===0?2000:5000);
            }
        }
    }else{out.estado='Número inválido';return out;}
    etapa='preparacao';
    try{
        if(!ativo())return falha('interrompido');
        if(job.modo){
            await agenda.enviar(client,jid,job,out);
        }else{
            out.estado='Sem confirmação';
            etapa='envio';
            if(await client.sendMessage(jid,job.texto,{sendSeen:false}))out.estado='Enviada';
        }
        return out;
    }catch(e){
        if(out.estado==='Sem confirmação')etapa='envio';
        return falha(classificarErro(e));
    }
}
module.exports={executarEnvio,classificarErro};
