// Interactive overlays use the same graph projection as the D3 canvas.
function clearTraversal(){
 traversalRequest++;traceOverlay=null;
 $('#traversalStatus').textContent='Select a node, then trace its connections.';
 $('#traversalOutputs').replaceChildren();
 $('#pathInspector').hidden=true;
}
function renderTraversalPath(id){
 let box=$('#pathInspector');box.replaceChildren();box.hidden=true;
 if(!traceOverlay||!Object.hasOwn(traceOverlay.parents,id))return;
 let chain=[],current=id,seen=new Set();
 while(current&&!seen.has(current)){
  seen.add(current);chain.unshift(current);current=traceOverlay.parents[current]?.node
 }
 box.hidden=false;box.append(clean('strong','','Path from selected start'));
 for(let [i,key] of chain.entries()){
  let n=byId.get(key),b=clean('button','contextRow',(i+1)+'. '+(n?title(n):key));
  b.onclick=()=>{select(key);if(mode==='full')reveal(key);else openRoot(key)};
  box.append(b)
 }
}
async function runTraversal(){
 if(!selected)return;
 let request=++traversalRequest,start=selected,scope=currentScope(),field=$('#field').value;
 $('#traversalStatus').textContent='Tracing graph connections…';
 try{
  let params=new URLSearchParams({start,direction:$('#traverseDirection').value,scope,field});
  let r=await fetch('/traverse?'+params);if(!r.ok)throw Error('Traversal unavailable');
  let result=await r.json();if(request!==traversalRequest)return;
  traceOverlay=result;highlight();if(mode==='full')paintLabels(d3.zoomTransform(svg.node()));
  renderTraversalPath(selected);
  $('#traversalStatus').textContent=Object.keys(result.parents).length+' nodes reached · '+
   result.outputs.length+' calculated fields'+(result.truncated?' · Limit reached':'')+
   '. Select a field to inspect its path.';
  let list=$('#traversalOutputs');list.replaceChildren();
  for(let out of result.outputs.slice(0,100)){
   let n=byId.get(out.id);if(!n)continue;
   let b=clean('button','contextRow',title(n));b.append(clean('small','',reference(n)));
   b.onclick=()=>{select(out.id);if(mode==='full')reveal(out.id);else openRoot(out.id)};
   list.append(b)
  }
  if(result.outputs.length>100)list.append(clean('p','muted','Showing the first 100 fields. Select any highlighted node to inspect it.'));
  if(result.decisions.length){
   let b=clean('button','','Review '+result.decisions.length+' related decisions');
   b.onclick=()=>go('decisions',{node:start,scope,field});list.append(b)
  }
 }catch(e){if(request===traversalRequest)$('#traversalStatus').textContent=e.message}
}
async function verifySelected(){
 if(!selected||byId.get(selected)?.kind!=='calculation')return;
 let id=selected,request=++verificationRequest,box=$('#verification');
 box.replaceChildren(clean('p','muted','Checking synthetic execution…'));
 try{
  let r=await fetch('/verify?'+new URLSearchParams({identifier:id}));
  if(!r.ok)throw Error('Trace check unavailable');
  let result=await r.json();if(request!==verificationRequest||selected!==id)return;
  box.replaceChildren();
  if(result.blocked){box.append(clean('p','reviewFlag','Blocked · '+result.blocked));return}
  box.append(clean('p',result.trace_consistent?'reviewFlag':'notice',
   result.trace_consistent?'Trace consistent':'Trace check failed'));
  box.append(clean('p','muted',result.note));
  if(result.cents!=null)box.append(clean('p','',('Synthetic result · $'+(result.cents/100).toLocaleString())));
  if(result.evidence?.length){
   box.append(clean('div','subhead','Contributing synthetic evidence'));
   for(let evidence of result.evidence){
    let b=clean('button','contextRow',byId.has(evidence.concept)?title(byId.get(evidence.concept)):evidence.concept);
    b.onclick=()=>go('case',{node:evidence.fact,field:$('#field').value});box.append(b)
   }
  }
  for(let step of result.steps){
   let row=clean('div','insight');
   row.append(clean('strong','',byId.has(step.field)?title(byId.get(step.field)):step.field),
    clean('span','',step.state+(step.issue?' · '+step.issue:'')),
    clean('small','muted','Rule '+step.version+' · '+step.rule_status+' · '+step.valid_from+' to '+step.valid_to+' (exclusive)'));
   for(let operand of step.operands||[]){
    let name=byId.has(operand.field)?title(byId.get(operand.field)):operand.field;
    row.append(clean('small','muted',name+' · $'+(operand.cents/100).toLocaleString()))
   }
   if(step.source?.startsWith('https://www.irs.gov/')){
    let a=clean('a','linkButton','IRS reference ↗');a.href=step.source;a.target='_blank';a.rel='noopener noreferrer';row.append(a)
   }
   for(let source of step.additional_sources||[]){
    if(!source.startsWith('https://www.irs.gov/'))continue;
    let a=clean('a','linkButton','Supporting IRS reference ↗');a.href=source;a.target='_blank';a.rel='noopener noreferrer';row.append(a)
   }
   if(byId.has(step.field)){
    let b=clean('button','contextRow','Inspect step');b.onclick=()=>{select(step.field);if(mode==='full')reveal(step.field)};row.append(b)
   }
   box.append(row)
  }
  for(let error of result.errors||[])box.append(clean('p','notice',error.issue))
 }catch(e){if(request===verificationRequest)box.replaceChildren(clean('p','notice',e.message))}
}
let reviewSession=null;
async function reviewRequest(path,options={}){
 let r=await fetch(path,{credentials:'same-origin',...options});
 if(!r.ok){let body=await r.json().catch(()=>({}));throw Error(typeof body.detail==='string'?body.detail:'Review request failed')}
 return r
}
async function ensureReviewSession(token=''){
 if(reviewSession&&!token)return reviewSession;
 let r;
 if(!token){
  r=await fetch('/review/session',{credentials:'same-origin'});
  if(r.ok){reviewSession=await r.json();return reviewSession}
 }
 r=await reviewRequest('/review/session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token})});
 reviewSession=await r.json();return reviewSession
}
async function refreshReviewHistory(){
 let identity=$('#reviewIdentityStatus'),history=$('#reviewHistory');
 try{
  let current=await ensureReviewSession();
  identity.textContent=current.actor+' · '+current.identity_kind;
  let r=await reviewRequest('/review/decisions'),data=await r.json();
  history.replaceChildren();
  if(!data.events.length)history.append(clean('p','muted','No decisions recorded yet.'));
  for(let event of data.events){
   let item=clean('div','insight');
   item.append(clean('strong','',event.catalog.title),
    clean('span','','Selected · '+event.catalog.options[event.option_index].label),
    clean('small','muted',event.actor+' · '+event.identity_kind+' · '+new Date(event.created_at).toLocaleString()),
    clean('p','',event.rationale));
   let open=clean('button','contextRow','View decision in graph');
   open.onclick=()=>go('case',{node:event.graph_node,field:'1040 9',decision:event.id});
   item.append(open);history.append(item)
  }
 }catch(e){identity.textContent=e.message;history.replaceChildren()}
}
async function renderDecisionContext(id,request){
 let box=$('#decisionContext');box.hidden=true;box.replaceChildren();
 if(!id)return;
 try{
  let data=await (await reviewRequest('/review/decisions')).json();
  if(request!==navRequest)return;
  let event=data.events.find(e=>e.id===id);
  box.hidden=false;
  if(!event){box.append(clean('p','muted','Decision unavailable in this review session.'));return}
  let item=event.catalog,chosen=item.options[event.option_index];
  box.append(clean('strong','',item.title),
   clean('p','muted',event.actor+' · '+new Date(event.created_at).toLocaleString()),
   clean('p','','Selected · '+chosen.label),clean('p','',event.rationale));
  for(let [i,option] of item.options.entries()){
   box.append(clean('p',i===event.option_index?'reviewFlag':'muted',
    (i===event.option_index?'Selected · ':'Alternative · ')+option.label+' — '+option.implication))
  }
  let back=clean('button','contextRow','Open decision history');back.onclick=()=>go('decisions');box.append(back)
 }catch(e){if(request===navRequest){box.hidden=false;box.append(clean('p','muted',e.message))}}
}
async function publishReviewPdf(){
 let status=$('#publishStatus');
 try{
  await ensureReviewSession();
  let response=await reviewRequest('/review/publish.pdf'),blob=await response.blob();
  let url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download='TaxGram-2025-Review.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
  status.textContent='PDF generated with synthetic forms and decision history.';
 }catch(e){status.textContent=e.message}
}
async function renderDecisions(){
 let box=$('#decisionList');box.replaceChildren(clean('p','muted','Loading review prompts…'));
 try{
  let r=await fetch('/decisions');if(!r.ok)throw Error('Decision prompts unavailable');
  let data=await r.json();if(route!=='decisions')return;
  let params=parseRoute().params,start=params.get('node'),scope=params.get('scope');
  if(start&&['knowledge','case','trace'].includes(scope)){
   let n=knowledgeData?.nodes.find(x=>x.id===start);
   let direction=(n&&['input','source','evidence'].includes(n.kind))||start.startsWith('urn:taxgram:fact:')?'forward':'backward';
   let q=new URLSearchParams({start,scope,field:params.get('field')||'1040 9',direction});
   let related=await fetch('/traverse?'+q);
   if(related.ok){let result=await related.json();data.decisions=result.decisions}
  }
  await refreshReviewHistory();
  let notes={};
  try{let history=await (await reviewRequest('/review/decisions')).json();
   for(let event of history.events)notes[event.decision_id]={option:event.option_index,rationale:event.rationale};
  }catch{}
  box.replaceChildren();
  if(start){
   let all=clean('button','','Show all review prompts');all.onclick=()=>go('decisions');box.append(all)
  }
  if(!data.decisions.length)box.append(clean('p','muted','No curated review prompts match this path.'));
  for(let item of data.decisions){
   let card=clean('article','panel decisionCard');
   card.append(clean('div','eyebrow','Preparer review'),clean('h2','',item.title),
    clean('p','',item.question),clean('p','muted','Evidence to review · '+item.evidence));
   if(item.missing_inputs?.length)card.append(clean('p','reviewFlag','Missing model inputs · '+item.missing_inputs.join(', ')));
   let selectBox=clean('select','');selectBox.setAttribute('aria-label',item.title+' decision');
   selectBox.append(new Option('Choose a review action',''));
   item.options.forEach((o,i)=>selectBox.append(new Option(o.label,String(i))));
   if(notes[item.id])selectBox.value=String(notes[item.id].option);
   let implication=clean('p','insight','Select an option to see its implications.');
   function updateImplication(){
    implication.textContent=selectBox.value===''?'Select an option to see its implications.':
     item.options[Number(selectBox.value)].implication
   }
   selectBox.onchange=updateImplication;updateImplication();
   let rationale=clean('textarea','');rationale.placeholder='Explain the synthetic review decision';
   rationale.setAttribute('aria-label',item.title+' rationale');rationale.value=notes[item.id]?.rationale||'';
   let status=clean('p','muted',notes[item.id]?'Decision recorded.':'No decision recorded.');
   let save=clean('button','primary','Record decision');
   save.onclick=async()=>{
    if(selectBox.value===''||!rationale.value.trim()){status.textContent='Choose an action and add a reason.';return}
    save.disabled=true;
    try{
     let current=await ensureReviewSession();
     await reviewRequest('/review/decisions',{method:'POST',headers:{'Content-Type':'application/json','X-Review-CSRF':current.csrf},
      body:JSON.stringify({decision_id:item.id,option_index:Number(selectBox.value),rationale:rationale.value})});
     status.textContent='Decision recorded. Calculation unchanged.';await refreshReviewHistory();
    }catch(e){status.textContent=e.message}
    finally{save.disabled=false}
   };
   let source=clean('a','linkButton','Read IRS reference ↗');source.href=item.source;source.target='_blank';source.rel='noopener noreferrer';
   card.append(selectBox,implication,rationale,save,status,source);
   for(let anchor of item.anchors){
    let n=knowledgeData?.nodes.find(x=>x.label===anchor);if(!n)continue;
    let b=clean('button','contextRow','Explore · '+title(n));
    b.onclick=()=>go('case',{node:n.id});card.append(b);break
   }
   box.append(card)
  }
 }catch(e){box.replaceChildren(clean('p','notice',e.message))}
}
function initLineageUI(){
 $('#runTraversal').onclick=runTraversal;
 $('#clearTraversal').onclick=()=>{clearTraversal();highlight();if(mode==='full')paintLabels(d3.zoomTransform(svg.node()))};
 $('#verifyField').onclick=verifySelected;
 $('#publishPdf').onclick=publishReviewPdf;
 $('#reviewLogin').onclick=async()=>{
  let token=$('#reviewToken').value,status=$('#reviewLoginStatus');
  if(!token){status.textContent='Enter a configured reviewer token.';return}
  try{await ensureReviewSession(token);status.textContent='Reviewer signed in.';await refreshReviewHistory()}
  catch(e){status.textContent=e.message}
  finally{$('#reviewToken').value=''}
 };
}
