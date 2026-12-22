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
const decisionStorageKey='taxgram.research.decision-notes.v1';
function readDecisionNotes(){
 try{return JSON.parse(sessionStorage.getItem(decisionStorageKey)||'{}')||{}}catch{return {}}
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
  let notes=readDecisionNotes();box.replaceChildren();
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
   let rationale=clean('textarea','');rationale.placeholder='Add a synthetic review note';
   rationale.setAttribute('aria-label',item.title+' rationale');rationale.value=notes[item.id]?.rationale||'';
   let status=clean('p','muted',notes[item.id]?'Session note saved.':'No session note saved.');
   let save=clean('button','primary','Save session note');
   save.onclick=()=>{
    if(selectBox.value===''){status.textContent='Choose a review action first.';return}
    let latest=readDecisionNotes();latest[item.id]={option:Number(selectBox.value),rationale:rationale.value};
    try{sessionStorage.setItem(decisionStorageKey,JSON.stringify(latest));status.textContent='Session note saved. Calculation unchanged.'}
    catch{status.textContent='Unable to save the session note.'}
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
}
