'use strict';
const assert=require('node:assert/strict');
const {descartarEnquete,avaliarDescarte}=require('./descarte');
(async()=>{
 const alvo={chat:'1000@lid',id:'POLL01',serial:'true_1000@lid_POLL01'};
 const msg={type:'poll_creation',id:{fromMe:true,_serialized:alvo.serial,id:alvo.id,remote:{_serialized:alvo.chat}}};
 const chat={id:{_serialized:alvo.chat}};
 let revoga=0,local=0,can=true,falha=false;
 const mod={WAWebCollections:{Msg:{get:()=>msg},Chat:{get:()=>chat}},
  WAWebMsgActionCapability:{canSenderRevokeMsg:()=>can},
  WAWebCmd:{Cmd:{sendRevokeMsgs:async(c,m)=>{assert.equal(c,chat);assert.equal(m.list[0],msg);revoga++;if(falha)throw Error('teste');},
   sendDeleteMsgs:()=>{local++;}}}};
 global.window={require:k=>mod[k],WWebJS:{compareWwebVersions:()=>true},Debug:{VERSION:'2.3000.0'}};
 const c={pupPage:{evaluate:async(fn,a)=>fn(a)}};
 assert.equal(await descartarEnquete(c,{...alvo,chat:'123@g.us'}),'Indisponível');
 can=false;assert.deepEqual(await avaliarDescarte(c,alvo,true),{estado:'Indisponível',motivo:'revogacao_nao_permitida'});
 assert.equal(await descartarEnquete(c,alvo),'Indisponível');can=true;
 assert.deepEqual(await avaliarDescarte(c,alvo,true),{estado:'Disponível',motivo:'validacoes_aprovadas'});
 assert.equal(revoga,0);
 mod.WAWebCollections.Msg.get=()=>null;
 mod.WAWebCollections.Msg.getMessagesById=async()=>({messages:[]});
 assert.equal((await avaliarDescarte(c,alvo,true)).motivo,'mensagem_nao_encontrada');
 mod.WAWebCollections.Msg.get=()=>msg;
 const originalCap=mod.WAWebMsgActionCapability;
 mod.WAWebMsgActionCapability={};
 assert.equal((await avaliarDescarte(c,alvo,true)).motivo,'modulo_capacidade');
 mod.WAWebMsgActionCapability=originalCap;
 assert.equal((await avaliarDescarte(c,{...alvo,chat:'123@g.us'},true)).motivo,'alvo_invalido');
 // Modelo bruto com $1, como documentado em Utils.getMessageModel do wwebjs.
 delete msg.id._serialized;
 delete msg.id.remote._serialized;
 delete chat.id._serialized;
 msg.id.$1=alvo.serial;msg.id.remote.$1=alvo.chat;chat.id.$1=alvo.chat;
 assert.deepEqual(await avaliarDescarte(c,alvo,true),{estado:'Disponível',motivo:'validacoes_aprovadas'});
 assert.equal(revoga,0);
 msg.id._serialized='true_1000@lid_OUTRA';
 assert.equal((await avaliarDescarte(c,alvo,true)).motivo,'id_serial_divergente');
 delete msg.id._serialized;
 msg.id.id='OUTRA';
 assert.equal((await avaliarDescarte(c,alvo,true)).motivo,'id_mensagem_divergente');
 msg.id.id=alvo.id;msg.id.remote.$1='9999@lid';
 assert.equal((await avaliarDescarte(c,alvo,true)).motivo,'alias_conversa_nao_autorizado');
 msg.id.remote.$1=alvo.chat;
 // Os dois aliases podem representar a mesma conversa, mas só com
 // vínculo confirmado pela biblioteca e presença no cadastro original.
 const pn='5511999990000@c.us';
 msg.id.remote={user:'5511999990000',server:'c.us'};
 chat.id={$1:pn};
 const aliases=[alvo.chat,pn];
 assert.equal((await avaliarDescarte(c,alvo,true)).motivo,'alias_conversa_nao_autorizado');
 window.WWebJS.enforceLidAndPnRetrieval=async()=>({lid:{$1:alvo.chat},phone:{$1:'5511999990001@c.us'}});
 assert.equal((await avaliarDescarte(c,alvo,true,aliases)).motivo,'alias_conversa_sem_vinculo');
 window.WWebJS.enforceLidAndPnRetrieval=async()=>({lid:{$1:alvo.chat},phone:{$1:pn}});
 assert.deepEqual(await avaliarDescarte(c,alvo,true,aliases),{estado:'Disponível',motivo:'validacoes_aprovadas'});
 assert.equal(revoga,0);
 assert.equal((await avaliarDescarte(c,alvo,false,aliases)).estado,'Solicitada');
 assert.equal(revoga,1);revoga=0;
 msg.id.remote={$1:alvo.chat};chat.id={$1:alvo.chat};
 assert.equal(await descartarEnquete(c,alvo),'Solicitada');
 assert.equal(revoga,1);revoga=0;
 delete msg.id.$1;delete msg.id.remote.$1;delete chat.id.$1;
 msg.id._serialized=alvo.serial;msg.id.remote._serialized=alvo.chat;chat.id._serialized=alvo.chat;
 msg.type='chat';assert.equal(await descartarEnquete(c,alvo),'Indisponível');msg.type='poll_creation';
 msg.id.fromMe=false;assert.equal(await descartarEnquete(c,alvo),'Indisponível');msg.id.fromMe=true;
 msg.id._serialized='true_1000@lid_ALHEIA';assert.equal(await descartarEnquete(c,alvo),'Indisponível');msg.id._serialized=alvo.serial;
 assert.equal(revoga,0);
 assert.equal(await descartarEnquete(c,alvo),'Solicitada');
 falha=true;assert.equal(await descartarEnquete(c,alvo),'Verificar exclusão');
 assert.equal(revoga,2);assert.equal(local,0);
 delete global.window;
 console.log('Descarte simulado: ID/autor/tipo/capacidade verificados; sem exclusão local.');
})().catch(e=>{console.error(e);process.exitCode=1});
