'use strict';
// Adapter constrained to the revoke branch of the installed whatsapp-web.js 1.34.8.
// Message.delete(true) may fall back to local-only deletion; this adapter never does.
async function avaliarDescarte(client,alvo,somenteLeitura=false,aliases=[]){
    const indisponivel=motivo=>({estado:'Indisponível',motivo});
    if(!alvo || typeof alvo.serial!=='string' || typeof alvo.chat!=='string' ||
       typeof alvo.id!=='string' ||
       !/^[0-9]+@(lid|c\.us)$/.test(alvo.chat) ||
       !/^[A-Za-z0-9-]{1,128}$/.test(alvo.id) ||
       alvo.serial!=='true_'+alvo.chat+'_'+alvo.id)return indisponivel('alvo_invalido');
    try{
        const resultado=await client.pupPage.evaluate(async ({alvo,somenteLeitura,aliases})=>{
            // WhatsApp Web alterna a propriedade interna _serialized e $1.
            // Utils.getMessageModel da biblioteca normaliza $1 para _serialized
            // no Node, mas aqui estamos inspecionando o modelo bruto do Chrome.
            // Se ambas existirem e divergirem, falhar de forma conservadora.
            const serial=x=>{
                if(typeof x==='string')return x;
                if(x?._serialized!=null && x?.$1!=null && x._serialized!==x.$1)return null;
                return x?._serialized??x?.$1;
            };
            const indisponivel=motivo=>({estado:'Indisponível',motivo});
            const jid=x=>typeof x==='string'&&/^[0-9]+@(lid|c\.us)$/.test(x);
            // Wid de contato pode expor user/server, $1 ou _serialized.
            // Aceitar somente endereços individuais completos; não comparar
            // somente o número nem aceitar um grupo ou um alias não cadastrado.
            function enderecos(x){
                if(typeof x==='string')return jid(x)?[x]:[];
                const valores=[x?._serialized,x?.$1];
                if(typeof x?.user==='string'&&typeof x?.server==='string')valores.push(x.user+'@'+x.server);
                if(!valores.some(jid)&&typeof x?.toString==='function')valores.push(x.toString());
                if(valores.some(v=>typeof v==='string'&&v.includes('@')&&!jid(v)))return [];
                return [...new Set(valores.filter(jid))];
            }
            const autorizados=new Set([alvo.chat,...aliases.filter(jid)]);
            let vinculo;
            async function validarConversa(wid){
                const ids=enderecos(wid);
                if(!ids.length)return 'formato_conversa_nao_reconhecido';
                if(ids.every(id=>id===alvo.chat))return null;
                if(ids.some(id=>!autorizados.has(id)))return 'alias_conversa_nao_autorizado';
                // Alias alternativo só é aceito se estiver no cadastro E se a
                // consulta atual da própria biblioteca confirmar LID <-> PN.
                try{
                    if(!vinculo){
                        const par=await window.WWebJS.enforceLidAndPnRetrieval(alvo.chat);
                        const lid=enderecos(par?.lid),pn=enderecos(par?.phone);
                        if(lid.length!==1||pn.length!==1||!lid[0].endsWith('@lid')||!pn[0].endsWith('@c.us'))
                            return 'alias_conversa_sem_vinculo';
                        vinculo=new Set([lid[0],pn[0]]);
                    }
                    if(vinculo.has(alvo.chat)&&ids.every(id=>vinculo.has(id)))return null;
                }catch{}
                return 'alias_conversa_sem_vinculo';
            }
            let msg,chat,Cmd,moderno;
            let etapa='modulo_colecoes';
            // Before sending ANY revoke command, verify identity, kind, ownership and capability.
            try{
                const {Msg,Chat}=window.require('WAWebCollections');
                etapa='busca_mensagem';
                msg=Msg.get(alvo.serial)||(await Msg.getMessagesById([alvo.serial]))?.messages?.[0];
                if(!msg)return indisponivel('mensagem_nao_encontrada');
                if(msg.type!=='poll_creation')return indisponivel('tipo_incompativel');
                if(msg.id?.fromMe!==true)return indisponivel('autoria_invalida');
                if(serial(msg.id)!==alvo.serial)return indisponivel('id_serial_divergente');
                if(msg.id?.id!==alvo.id)return indisponivel('id_mensagem_divergente');
                etapa='identidade_conversa';
                const divergencia=await validarConversa(msg.id?.remote);
                if(divergencia)return indisponivel(divergencia);
                etapa='modulo_capacidade';
                const cap=window.require('WAWebMsgActionCapability');
                if(typeof cap?.canSenderRevokeMsg!=='function')return indisponivel('modulo_capacidade');
                etapa='consulta_capacidade';
                if(!cap.canSenderRevokeMsg(msg))return indisponivel('revogacao_nao_permitida');
                etapa='busca_conversa';
                chat=Chat.get(msg.id.remote)||await Chat.find(msg.id.remote);
                if(!chat)return indisponivel('conversa_nao_encontrada');
                etapa='identidade_conversa';
                const divergenciaChat=await validarConversa(chat.id);
                if(divergenciaChat)return indisponivel(divergenciaChat);
                etapa='modulo_comando';
                Cmd=window.require('WAWebCmd').Cmd;
                if(typeof Cmd?.sendRevokeMsgs!=='function')return indisponivel('modulo_comando');
                etapa='versao_web';
                moderno=window.WWebJS.compareWwebVersions(window.Debug.VERSION,'>=','2.3000.0');
            }catch{return indisponivel(etapa);}
            if(somenteLeitura)return {estado:'Disponível',motivo:'validacoes_aprovadas'};
            try{
                if(moderno)await Cmd.sendRevokeMsgs(chat,{list:[msg],type:'message'},{clearMedia:false});
                else await Cmd.sendRevokeMsgs(chat,[msg],{clearMedia:false,type:'Sender'});
                return {estado:'Solicitada',motivo:'comando_aceito'};
            }catch{return {estado:'Verificar exclusão',motivo:'comando_incerto'};}
        },{alvo,somenteLeitura,aliases:Array.isArray(aliases)?aliases:[]});
        const estados=somenteLeitura?['Disponível','Indisponível']:['Solicitada','Indisponível','Verificar exclusão'];
        const causas=['alvo_invalido','modulo_colecoes','busca_mensagem','mensagem_nao_encontrada',
            'tipo_incompativel','autoria_invalida','identidade_divergente','id_serial_divergente',
            'id_mensagem_divergente','id_conversa_divergente','modulo_capacidade','identidade_conversa',
            'formato_conversa_nao_reconhecido','alias_conversa_nao_autorizado','alias_conversa_sem_vinculo',
            'consulta_capacidade','revogacao_nao_permitida','busca_conversa','conversa_nao_encontrada',
            'conversa_divergente','modulo_comando','versao_web','validacoes_aprovadas','comando_aceito','comando_incerto'];
        if(estados.includes(resultado?.estado)&&causas.includes(resultado?.motivo))return resultado;
        return {estado:somenteLeitura?'Indisponível':'Verificar exclusão',motivo:'resultado_invalido'};
    }catch{return {estado:somenteLeitura?'Indisponível':'Verificar exclusão',motivo:'contexto_navegador'};}
}
async function descartarEnquete(client,alvo){
    return (await avaliarDescarte(client,alvo)).estado;
}
module.exports={descartarEnquete,avaliarDescarte};
