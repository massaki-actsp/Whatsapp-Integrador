let lote=null,agendaItens=[];
$('modelo').href='data:text/csv;charset=utf-8,'+encodeURIComponent('\uFEFFnome;telefone;data;hora\r\n');
function limparLote(){
 lote=null;$('revisao').hidden=true;$('autoriza').checked=false;$('disparar').disabled=true;
 $('msgAgenda').textContent='';
 $('explica').textContent=$('canal').value==='enquete_ao_alterar'?'A primeira resposta será definitiva. Na primeira tentativa de alteração ou remoção, após o envio do comprovante, o sistema tentará apagar a enquete para todos.':$('canal').value==='enquete_descartavel'?'Após a primeira resposta e o envio do comprovante, o sistema tentará apagar a enquete para todos. O resultado permanece no banco.':$('canal').value==='enquete'?'O destinatário toca em uma opção. A primeira resposta válida será definitiva; somente o administrador pode reabrir a consulta.':'Cada link abre uma resposta com o código da consulta. Para concluir, é preciso tocar em Enviar.';
}
limparLote();
$('arquivo').onchange=$('canal').onchange=limparLote;
$('revisar').onclick=async()=>{
 limparLote();
 try{
 const arquivo=$('arquivo').files[0];
 if(!arquivo||arquivo.size>100000)throw Error('Selecione um CSV UTF-8 de até 100 KB.');
 const csv=new TextDecoder('utf-8',{fatal:true}).decode(await arquivo.arrayBuffer());
 const modo=$('canal').value;
 const {itens}=await api('importar',{csv,modo});
 if(arquivo!==$('arquivo').files[0]||modo!==$('canal').value)return;
 lote={csv,modo};$('prev').replaceChildren();
 for(const m of itens){const tr=add($('prev'),'tr','');for(const k of ['nome','telefone','data','hora'])add(tr,'td',m[k])}
 $('amostra').textContent=itens[0].pergunta+'\n'+(modo.startsWith('enquete')?'◯ Confirmar\n◯ Não poderei comparecer':'Confirmado - '+itens[0].nome+'\nNão poderei comparecer → link individual com código');
 $('disparar').textContent='Enviar lembretes ('+itens.length+')';
 $('revisao').hidden=false;
 }catch(e){$('msgAgenda').textContent=e.message}
};
$('autoriza').onchange=()=>{$('disparar').disabled=!$('autoriza').checked};
$('disparar').onclick=async()=>{
 if(!lote||!$('autoriza').checked||!confirm('Enviar agora, individualmente, os lembretes da lista revisada? A data e a hora indicam a consulta, não o momento do envio.'))return;
 $('disparar').disabled=true;
 try{
 const r=await api('importar',{...lote,enviar:true,autorizado:true});
 limparLote();$('arquivo').value='';
 $('msgAgenda').textContent=r.total+' na fila · '+r.ignoradas+' já cadastradas. Mantenha a ponte ligada.';
 await atualizarAgenda();
 }catch(e){$('msgAgenda').textContent=e.message;$('disparar').disabled=false}
};
function montar(){
 const lista=agendaItens.filter(x=>(!$('filtroAgenda').value||x.resposta===$('filtroAgenda').value)&&(x.nome+' '+x.telefone).toLowerCase().includes($('buscaAgenda').value.toLowerCase()));
 $('historico').replaceChildren();$('semItens').hidden=!!lista.length;
 $('nTotal').textContent=agendaItens.length;
 const estados=['Na fila','Enviando','Falhou','Expirado','Verificar envio'];
 $('filaResumo').textContent=estados.map(e=>e+': '+agendaItens.filter(x=>x.envio===e).length).join(' · ');

 for(const [k,v] of [['nSim','Confirmada'],['nNao','Não comparecerá'],['nEspera','Aguardando']])$(k).textContent=agendaItens.filter(x=>x.resposta===v).length;
 for(const item of lista){
 const tr=add($('historico'),'tr','');
 for(const txt of [item.nome,'+'+item.telefone,item.data+' · '+item.hora,item.descarte_ao_alterar?'Descartável por alteração':item.descartavel?'Descartável imediata':item.modo])add(tr,'td',txt);
 const env=add(tr,'td',item.envio);
 if(item.falha_etapa)add(env,'small',' • '+item.falha_etapa+' / '+(item.falha_causa||'outro'));
 if(item.tentavel)add(env,'button','Tentar novamente').onclick=async()=>{
   if(!confirm('Confirme no WhatsApp que esta consulta não foi enviada. Autoriza uma nova tentativa individual?'))return;
   try{await api('tentar-novamente',{id:item.id,autorizado:true});await atualizarAgenda()}
   catch(e){$('msgAgenda').textContent=e.message}
 };
 if(item.renovavel)add(env,'button','Renovar fila').onclick=async()=>{
  if(!confirm('Autoriza uma nova janela de 1 hora para este lembrete nunca retirado da fila? A ponte ativa poderá enviar uma mensagem real.'))return;
  try{await api('renovar',{id:item.id,autorizado:true});await atualizarAgenda()}catch(e){$('msgAgenda').textContent=e.message}
 };
 if(item.envio==='Na fila')add(env,'button','Suspender').onclick=async()=>{await api('suspender',{id:item.id});await atualizarAgenda()};
 const pres=add(tr,'td','');
 add(pres,'span',item.resposta,'tag '+(item.resposta==='Confirmada'?'green':item.resposta==='Aguardando'?'':'warn'));
 if(item.modo==='enquete' && item.resposta!=='Aguardando')add(pres,'small',' • Definitiva');
 if(item.reabrivel)add(pres,'button','Reabrir').onclick=async()=>{
   const motivo=prompt('Motivo da reabertura (sem dados sensíveis):');
   if(!motivo?.trim()||motivo.trim().length>120)return;
   if(!confirm('Reabrir a resposta e autorizar o envio de uma nova enquete? A anterior não será mais aceita.'))return;
   try{await api('reabrir-consulta',{id:item.id,motivo:motivo.trim(),autorizado:true});await atualizarAgenda()}
   catch(e){$('msgAgenda').textContent=e.message}
 };
 if(item.modo==='enquete')add(pres,'button','Histórico').onclick=async()=>{
   try{
     const r=await api('historico-consulta',{id:item.id});
     $('histEventos').hidden=false;$('histLista').replaceChildren();
     for(const e of r.eventos){
       const tr=add($('histLista'),'tr','');
       for(const t of [new Date(e.momento).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}),e.evento,e.anterior,e.novo,e.recibo,e.motivo||'-',e.tentativa||'-'])add(tr,'td',t);
     }
     if(!r.eventos.length)add($('histLista'),'tr','Nenhum evento registrado nesta versão.');
     $('histEventos').scrollIntoView({behavior:'smooth',block:'nearest'});
   }catch(e){$('msgAgenda').textContent=e.message}
 };
 add(tr,'td',item.atualizado?new Date(item.atualizado).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}):'—');
 }
}
$('filtroAgenda').onchange=$('buscaAgenda').oninput=montar;
async function atualizarAgenda(){
 try{const r=await api('consultas');agendaItens=r.itens;montar()}
 catch(e){$('msgAgenda').textContent=e.message}
}
atualizarAgenda();setInterval(atualizarAgenda,5000);
