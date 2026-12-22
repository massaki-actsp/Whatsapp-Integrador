const a=require('./consultas'), assert=require('node:assert/strict');
const {Poll}=require('whatsapp-web.js');
(async()=>{
 const jid='5511999990001@c.us';
 let mensagem,callback;
 const c={info:{wid:{_serialized:'5511999990002@c.us'}},
   on:(event,fn)=>{assert.equal(event,'vote_update');callback=fn;},
   getContactLidAndPhone:async()=>[{pn:jid,lid:'123@lid'}],
   sendMessage:async(who,body)=>{assert.equal(who,jid);mensagem=body;return {id:{id:'MEU-ID',_serialized:'true_'+jid+'_MEU-ID'}}}};
 const codigo='a'.repeat(24);
 const job={id:'agenda:'+codigo,texto:'Você poderá comparecer à consulta de 15/01 às 13:00?',modo:'links',nome:'Ana Teste',opcoes:['Confirmar','Não poderei comparecer']};
 const out={};
 await a.enviar(c,jid,job,out);
 assert.equal(out.estado,'Enviada');assert.equal(out.confirmacao_nome,true);
 let r;
 const post=async(url,d)=>{r=d;return {aceita:true}};
 const links=mensagem.split('\n').filter(x=>x.startsWith('https://'));
 assert.equal(links.length,2);
 for(const [i,l] of links.entries()){
  const u=new URL(l);
  assert.equal(u.pathname,'/5511999990002');
  assert(await a.resposta({body:u.searchParams.get('text'),from:jid,timestamp:123},post));
  assert.equal(r.opcao,i);assert.equal(r.autor,jid);
  if(i===0){
   assert.equal(u.searchParams.get('text'),'Confirmado - Ana Teste');
   assert.equal(r.nome_confirmacao,'Ana Teste');assert.equal(r.codigo,undefined);
  }else{assert.equal(r.codigo,codigo);assert(u.searchParams.get('text').includes('[AG-'));}
 }
 assert(await a.resposta({body:'Confirmar [AG-'+codigo+']',from:jid,timestamp:123},post));
 assert.equal(r.codigo,codigo);assert.equal(r.opcao,0);
 job.modo='enquete';
 await a.enviar(c,jid,job,out);
 assert(mensagem instanceof Poll);assert.equal(mensagem.options.allowMultipleAnswers,false);
 assert(!out.enquete_serial);
 const descartavel={};
 await a.enviar(c,jid,{...job,descartavel:true,descarte_ao_alterar:true},descartavel);
 assert.equal(descartavel.enquete_serial,'true_'+jid+'_MEU-ID');
 assert(mensagem.pollName.includes('Se tentar alterar ou remover a resposta'));
 const imediata={};
 await a.enviar(c,jid,{...job,descartavel:true},imediata);
 assert.equal(imediata.enquete_serial,descartavel.enquete_serial);
 assert(mensagem.pollName.includes('Após o comprovante'));
 a.vincular(c,post);
 await callback({parentMessage:{id:{fromMe:true,id:'MEU-ID'},to:jid,pollName:job.texto},voter:{_serialized:jid},selectedOptions:[{localId:1}]});
 assert.equal(r.enquete,out.enquete);assert.equal(r.opcao,1);assert.equal(r.autor,jid);
 console.log('Links e enquete validados sem conexão real.');
})();
