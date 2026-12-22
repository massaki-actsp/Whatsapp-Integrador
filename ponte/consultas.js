'use strict';
const {Poll}=require('whatsapp-web.js');
const serial=x=>typeof x==='string'?x:x?._serialized||x?.$1;
const numero=x=>/^[1-9]\d{7,14}@c\.us$/.test(x||'')?x.split('@')[0]:null;

async function aliases(client,jid){
    const ids=new Set([jid]);
    try{
        const [v]=await client.getContactLidAndPhone([jid]);
        if(v?.pn)ids.add(v.pn);
        if(v?.lid)ids.add(v.lid);
    }catch{}
    return [...ids];
}

async function enviar(client,jid,job,out){
    out.ids=await aliases(client,jid);
    let body;
    if(job.modo==='enquete'){
        body=new Poll(job.texto+' A primeira resposta será definitiva.'+
            (job.descarte_ao_alterar?' Se tentar alterar ou remover a resposta, a enquete poderá ser apagada.':
                job.descartavel?' Após o comprovante, a enquete poderá ser apagada.':''),job.opcoes,{allowMultipleAnswers:false});
    }else{
        const me=serial(client.info.wid);
        const retorno=numero(me)||(await aliases(client,me)).map(numero).find(Boolean);
        if(!retorno)throw Error('Não foi possível identificar o número conectado.');
        const codigo=job.id.slice(7);
        if(typeof job.nome!=='string'||!job.nome.trim())throw Error('Nome da consulta ausente.');
        const links=job.opcoes.map((op,i)=>{
            const resposta=i===0?'Confirmado - '+job.nome:op+' [AG-'+codigo+']';
            return op+'\nhttps://wa.me/'+retorno+'?text='+encodeURIComponent(resposta);
        });
        out.confirmacao_nome=true;
        body=job.texto+'\n\nEscolha uma opção e toque em Enviar sem alterar a resposta preenchida.\n\n'+links.join('\n\n');
    }
    out.estado='Sem confirmação';
    const msg=await client.sendMessage(jid,body,{sendSeen:false,linkPreview:false});
    if(msg?.id?.id){
        if(job.modo==='enquete'){
            out.enquete=msg.id.id;
            if(job.descartavel)out.enquete_serial=msg.id._serialized;
        }
        out.estado='Enviada';
    }
}

async function registrar(post,d){
    for(let i=0;i<6;i++){
        try{
            const r=await post('/ponte/retorno',d);
            if(!r?.repetir){
                if(r?.motivo==='bloqueado')console.log('Voto posterior ou remoção ignorados; resposta definitiva preservada.');
                if(r?.gatilho_descarte)console.log('Primeira tentativa de alteração detectada; descarte autorizado após o envio do comprovante.');
                if(!r?.aceita)console.warn(r?.motivo==='ambiguo'
                    ?'Confirmação ambígua: mais de uma consulta para o mesmo nome e remetente. Confira manualmente no WhatsApp.'
                    :'Resposta não vinculada. Confira o remetente e o prazo.');
                return;
            }
        }catch{}
        await new Promise(r=>setTimeout(r,1000*2**i));
    }
    console.warn('Não foi possível registrar a resposta da consulta.');
}

function vincular(client,post){
    client.on('vote_update',async vote=>{
        const pai=vote.parentMessage;
        const autor=serial(vote.voter)||vote.senderUserJid;
        if(!pai?.id?.fromMe||!pai.id.id||!autor||pai.to?.endsWith('@g.us')||vote.selectedOptions.length>1)return;
        if(!pai.pollName?.startsWith('Você poderá comparecer à consulta') && !pai.body?.startsWith('Você poderá comparecer à consulta'))return;
        const opcao=vote.selectedOptions.length?Number(vote.selectedOptions[0].localId):2;
        let quando=Number(vote.interractedAtTs||vote.timestamp||Date.now());
        if(quando<1e11)quando*=1000;
        await registrar(post,{enquete:pai.id.id,autor,opcao,quando:Math.trunc(quando)});
    });
}

async function resposta(m,post){
    const nome=m.body.trim().match(/^Confirmado - (.+)$/iu);
    if(nome){
        await registrar(post,{nome_confirmacao:nome[1],autor:m.from,opcao:0,quando:m.timestamp*1000});
        return true;
    }
    const a=m.body.trim().match(/^(Confirmar|Não poderei comparecer)\s+\[AG-([0-9a-f]{24})\]$/iu);
    if(!a)return false;
    await registrar(post,{codigo:a[2].toLowerCase(),autor:m.from,opcao:a[1].toLowerCase()==='confirmar'?0:1,quando:m.timestamp*1000});
    return true;
}
module.exports={vincular,resposta,enviar};
