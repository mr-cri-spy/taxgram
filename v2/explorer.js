/* Read-only graph workspace. All nodes and links come from the RDF projection. */
const $=s=>document.querySelector(s);
const colors={calculation:'#147a76',input:'#477da9',rule:'#a76a27',source:'#a45072',evidence:'#7658a8'};
const names={calculation:'Form calculation',input:'Input concept',rule:'Tax rule',source:'Source',evidence:'Evidence'};
const svg=d3.select('#graph'), layer=svg.append('g');
let fullNodes=[], labelLayer=null, audience='user';
const zoom=d3.zoom().scaleExtent([.025,6]).on('zoom',e=>{
 layer.attr('transform',e.transform);if(mode==='full')paintLabels(e.transform);
});
svg.call(zoom);
let data={nodes:[],links:[]}, byId=new Map(), adjacent=new Map(), selected=null, rootId=null;
let mode='full', view='ontology', direction='back', history=[], collapsed=new Set(), expanded=new Set();
const relationNames={DEPENDS_ON:'Depends on',CALCULATED_BY:'Calculated by',SUPPORTED_BY:'Supported by',HAS_EVIDENCE:'Has evidence',FROM_SOURCE:'From source'};
let enabled=new Set(Object.keys(colors)), relations=new Set(Object.keys(relationNames)), simulation=null, currentRequest=0, bounds=null;
const fieldId=()=> 'https://taxgram.example/id/2025/'+encodeURIComponent($('#field').value);
const title=n=>n?.display?.name||n?.label||'';
const reference=n=>n?.display?.reference||n?.label||'';
const clean=(tag,cls,txt)=>{let e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e};
function stop(){if(simulation){simulation.stop();simulation=null}}
function index(){
 byId=new Map(data.nodes.map(n=>[n.id,n]));adjacent=new Map(data.nodes.map(n=>[n.id,[]]));
 for(const l of data.links){adjacent.get(l.source)?.push({id:l.target,kind:l.kind,meta:l.meta,dir:'back'});adjacent.get(l.target)?.push({id:l.source,kind:l.kind,meta:l.meta,dir:'forward'})}
}
function visible(){
 let nodes=data.nodes.filter(n=>enabled.has(n.kind)&&(view!=='calculation'||['calculation','input'].includes(n.kind))), ids=new Set(nodes.map(n=>n.id));
 let links=data.links.filter(l=>ids.has(l.source)&&ids.has(l.target)&&relations.has(l.kind));
 if(view==='calculation')links=links.filter(l=>l.kind==='DEPENDS_ON');
 return {nodes,links};
}
function pathSet(id,dir){
 let seen=new Set(), pending=id?[id]:[];
 while(pending.length){let n=pending.pop();if(seen.has(n))continue;seen.add(n);
  for(let e of adjacent.get(n)||[])if(e.dir===dir&&relations.has(e.kind))pending.push(e.id)}
 return seen;
}
function fit(){
 if(!bounds)return;
 let rect=$('#graph').getBoundingClientRect(),w=rect.width,h=rect.height;
 if(!w||!h)return;
 let [x0,y0,x1,y1]=bounds, scale=Math.min(1.45,(w-48)/Math.max(1,x1-x0),(h-64)/Math.max(1,y1-y0));
 scale=Math.max(.025,scale);
 svg.transition().duration(220).call(zoom.transform,d3.zoomIdentity.translate(w/2-scale*(x0+x1)/2,h/2-scale*(y0+y1)/2-8).scale(scale));
}
function measure(points,pad=18){
 if(!points.length){bounds=null;return}
 bounds=[d3.min(points,p=>p.x)-pad,d3.min(points,p=>p.y)-pad,d3.max(points,p=>p.x)+pad,d3.max(points,p=>p.y)+pad];
}
function highlight(){
 let seen=pathSet(selected,direction);
 layer.selectAll('.graphnode').classed('selected',n=>n.id===selected);
 layer.selectAll('.edge').classed('hot',l=>selected && seen.has(l.source.id||l.source)&&seen.has(l.target.id||l.target));
 layer.selectAll('.treeNode').classed('selected',n=>n.data.id===selected);
}
function renderFull(){
 stop();layer.selectAll('*').remove();
 let v=visible(),nodes=v.nodes.map(n=>({...n})),links=v.links.map(l=>({...l}));
 fullNodes=nodes;labelLayer=null;
 if(!nodes.length){bounds=null;return}
 // Deterministic starting positions and a bounded offline layout keep the full view responsive.
 let kinds=Object.keys(colors),counts=new Map();
 nodes.forEach(n=>{let i=counts.get(n.kind)||0;counts.set(n.kind,i+1);
  let a=i*2.39996, r=18*Math.sqrt(i+1), k=kinds.indexOf(n.kind), angle=k*2*Math.PI/kinds.length;
  n.x=Math.cos(angle)*240+Math.cos(a)*r;n.y=Math.sin(angle)*240+Math.sin(a)*r;
 });
 simulation=d3.forceSimulation(nodes).force('link',d3.forceLink(links).id(n=>n.id).distance(l=>l.kind==='DEPENDS_ON'?60:38).strength(.22))
  .force('charge',d3.forceManyBody().strength(-52)).force('collision',d3.forceCollide(9))
  .force('x',d3.forceX(0).strength(.025)).force('y',d3.forceY(0).strength(.025)).stop();
 for(let i=0;i<130;i++)simulation.tick();
 let edge=layer.append('g').selectAll('line').data(links).join('line').attr('class','edge');
 let group=layer.append('g').selectAll('g').data(nodes).join('g').attr('class','graphnode');
 group.append('circle').attr('r',n=>n.label==='1040 9'?11:n.kind==='calculation'?7:5).attr('fill',n=>colors[n.kind]);
 group.append('title').text(n=>title(n)+' · '+reference(n));
 labelLayer=layer.append('g').attr('class','labelLayer');
 function draw(){
  edge.attr('x1',l=>l.source.x).attr('y1',l=>l.source.y).attr('x2',l=>l.target.x).attr('y2',l=>l.target.y);
  group.attr('transform',n=>'translate('+n.x+','+n.y+')')
 }
 group.on('click',(e,n)=>{e.stopPropagation();select(n.id);paintLabels(d3.zoomTransform(svg.node()))})
  .call(d3.drag().on('drag',(e,n)=>{n.x=e.x;n.y=e.y;draw();measure(nodes);paintLabels(d3.zoomTransform(svg.node()))}));
 draw();measure(nodes,30);highlight();fit();
}
// Keep labels readable at screen size and avoid overlapping captions in overview.
function paintLabels(t){
 if(!labelLayer||mode!=='full')return;
 let box=$('#graph').getBoundingClientRect(),used=[],items=[];
 let near=pathSet(selected,direction);
 let priority=n=>n.id===selected?0:n.label==='1040 9'?1:near.has(n.id)&&selected?2:
  n.kind==='calculation'&&n.label.startsWith('1040 ')?3:n.kind==='calculation'?4:n.kind==='input'?5:6;
 let ordered=[...fullNodes].sort((a,b)=>priority(a)-priority(b)||title(a).localeCompare(title(b)));
 for(let n of ordered){
  let p=priority(n);
  if(p>3&&t.k<.9||p>4&&t.k<1.8)continue;
  let [x,y]=t.apply([n.x,n.y]),name=title(n),ref=reference(n);
  if(name.length>27)name=name.slice(0,26)+'…';
  let w=Math.min(195,Math.max(name.length*6.6,ref.length*5.5)+15),h=32;
  let left=x+10,top=y-h/2;
  if(left+w>box.width-5)left=x-w-10;
  if(left<4||top<4||left+w>box.width-4||top+h>box.height-28)continue;
  let b=[left,top,left+w,top+h];
  if(used.some(a=>b[0]<a[2]+3&&b[2]>a[0]-3&&b[1]<a[3]+3&&b[3]>a[1]-3))continue;
  used.push(b);items.push({n,name,ref,w,dx:(left-x)/t.k,dy:(top-y)/t.k});
 }
 let labels=labelLayer.selectAll('g').data(items,d=>d.n.id).join('g')
  .attr('transform',d=>'translate('+d.n.x+','+d.n.y+') translate('+d.dx+','+d.dy+') scale('+1/t.k+')')
  .attr('role','button').attr('tabindex',0).attr('aria-label',d=>d.name+' · '+d.ref)
  .on('click',(e,d)=>{e.stopPropagation();select(d.n.id)})
  .on('keydown',(e,d)=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(d.n.id)}});
 labels.each(function(d){
  let g=d3.select(this);g.selectAll('*').remove();
  g.append('rect').attr('width',d.w).attr('height',32).attr('rx',6).attr('stroke',d.n.id===selected?'#d88930':'#c9dce5');
  g.append('text').attr('x',7).attr('y',13).attr('font-size',11).attr('font-weight',650).text(d.name);
  g.append('text').attr('class','labelRef').attr('x',7).attr('y',25).text(d.ref.length>33?d.ref.slice(0,32)+'…':d.ref);
 });
}
function treeRoot(){
 let id=rootId&&byId.has(rootId)?rootId:fieldId();
 return byId.has(id)?id:data.nodes[0]?.id;
}
function renderTree(){
 stop();layer.selectAll('*').remove();
 let v=visible(),allowed=new Set(v.nodes.map(n=>n.id)), root=treeRoot();
 if(!root||!allowed.has(root)){bounds=null;return}
 let count=0,limit=350,maxDepth=+$('#depth').value;
 function branch(id,path,ancestors,depth){
  count++;let n=byId.get(id),key=path.join('|'), next=(adjacent.get(id)||[])
   .filter(e=>e.dir===direction&&relations.has(e.kind)&&allowed.has(e.id)&&(view!=='calculation'||e.kind==='DEPENDS_ON'));
  let cycle=ancestors.has(id), closed=collapsed.has(key)||(!expanded.has(key)&&depth>=maxDepth);
  let obj={id,key,label:title(n),ref:reference(n),kind:n.kind,more:next.length,closed,cycle,children:[]};
  if(!cycle&&!closed)for(let e of next){
   if(count>=limit)break;
   obj.children.push(branch(e.id,[...path,e.id],new Set([...ancestors,id]),depth+1))
  }
  return obj
 }
 let tree=d3.hierarchy(branch(root,[root],new Set(),0));
 d3.tree().nodeSize([60,285])(tree);
 let points=tree.descendants();
 // Transpose D3 coordinates to read from left to right.
 let edges=layer.append('g').selectAll('path').data(tree.links()).join('path').attr('class','edge')
  .attr('stroke-width',1.7).attr('d',d3.linkHorizontal().x(n=>n.y).y(n=>n.x));
 let groups=layer.append('g').selectAll('g').data(points).join('g').attr('class','treeNode')
  .attr('transform',n=>'translate('+n.y+','+n.x+')');
 groups.append('rect').attr('x',-8).attr('y',-22).attr('width',254).attr('height',44).attr('rx',8);
 groups.append('circle').attr('cx',5).attr('r',5).attr('fill',n=>colors[n.data.kind]);
 groups.append('text').attr('class','treeTitle').attr('x',16).attr('y',-3).text(n=>n.data.label.length>30?n.data.label.slice(0,29)+'…':n.data.label);
 groups.append('text').attr('class','treeRef').attr('x',16).attr('y',13).text(n=>n.data.ref.length>35?n.data.ref.slice(0,34)+'…':n.data.ref);
 groups.append('text').attr('class','toggle').attr('x',239).attr('y',4).attr('text-anchor','middle')
  .text(n=>n.data.cycle?'↩':n.data.more?(n.data.closed?'＋':'−'):'');
 groups.append('title').text(n=>n.data.label);
 groups.on('click',(e,n)=>{
  e.stopPropagation();select(n.data.id);
 }).on('dblclick',(e,n)=>{e.stopPropagation();toggle(n.data)});
 groups.filter(n=>n.data.more&&!n.data.cycle).select('.toggle').on('click',(e,n)=>{e.stopPropagation();toggle(n.data)});
 function toggle(n){
  if(n.closed){collapsed.delete(n.key);expanded.add(n.key)}
  else{expanded.delete(n.key);collapsed.add(n.key)}
  renderTree()
 }
 bounds=[d3.min(points,n=>n.y)-12,d3.min(points,n=>n.x)-22,d3.max(points,n=>n.y)+250,d3.max(points,n=>n.x)+22];
 highlight();fit();
 if(count>=limit)$('#status').textContent+=' · Tree limited to '+limit+' visible entries. Open a node as root to continue.';
}
function render(){
 $('#force').classList.toggle('active',mode==='full');$('#tree').classList.toggle('active',mode==='tree');
 $('.treebar').hidden=mode!=='tree';
 let v=visible();
 $('#status').dataset.view=view;
 $('#status').textContent=v.nodes.length+' nodes · '+v.links.length+' relationships · '+(mode==='full'?'Full graph':'Live tree')+' · 2025 MFJ';
 if(mode==='full')renderFull();else renderTree();
}
function select(id){
 if(!byId.has(id))return;
 selected=id;let n=byId.get(id),detail=$('#detail');detail.replaceChildren();
 let badge=clean('span','kind',names[n.kind]);badge.style.background=colors[n.kind];
 detail.append(badge,clean('h3','detailtitle',title(n)),clean('p','detailref',reference(n)));
 let desc=n.display?.description||({
  calculation:'A calculated field in the tax model. Follow its dependencies to see the inputs and candidate rule.',
  input:'An input concept needed by one or more calculations. Evidence must be reviewed before use in a real return.',
  rule:'A candidate rule that connects an output to its calculation and IRS references.',
  source:'A reference supporting a rule. Check its retrieval and review status before relying on it.',
  evidence:'A synthetic example of a source fact. It is not a real taxpayer document.'
 })[n.kind];
 detail.append(clean('p','explain',desc));
 if(n.meta.syntheticCents!==undefined){
  let value=clean('div','insight');value.append(clean('strong','','Synthetic example value'),
   clean('span','','$'+(n.meta.syntheticCents/100).toLocaleString(undefined,{minimumFractionDigits:2})));detail.append(value);
 }
 let neighbors=adjacent.get(id)||[], upstream=neighbors.filter(e=>e.dir==='back'),downstream=neighbors.filter(e=>e.dir==='forward');
 if(n.kind==='calculation'){
  let rule=upstream.find(e=>e.kind==='CALCULATED_BY'), ruleNode=rule&&byId.get(rule.id);
  if(ruleNode?.display?.description)detail.append(clean('div','subhead','How this is calculated'),
   clean('p','explain',ruleNode.display.description));
  let inputs=upstream.filter(e=>e.kind==='DEPENDS_ON').sort((a,b)=>Number(a.meta?.position)-Number(b.meta?.position));
  if(inputs.length){
   let list=clean('div','inputList');
   detail.append(clean('div','subhead','Calculation inputs · '+inputs.length));
   for(let [i,e] of inputs.entries()){
    let target=byId.get(e.id);if(!target)continue;
    let b=clean('button','neighbor',String(i+1)+'. '+title(target));
    b.onclick=()=>{select(target.id);if(mode==='tree')openRoot(target.id,false);else reveal(target.id)};
    list.append(b);
   }
   detail.append(list);
  }
 }
 let insight=clean('div','insight');
 let impact=pathSet(id,'forward');impact.delete(id);
 let affected=[...impact].filter(x=>byId.get(x)?.kind==='calculation').length;
 insight.append(clean('strong','','Why this view helps'),
  clean('span','',n.kind==='calculation'
   ?'This field uses '+upstream.filter(e=>e.kind==='DEPENDS_ON').length+' direct inputs and can affect '+affected+' other calculated fields in this view.'
   :'Follow connections to see where this item is used and which rules or sources it references.'));
 detail.append(insight);
 if(n.kind==='rule')detail.append(clean('span','reviewFlag','Review status · '+(n.meta.status||'unknown')));
 if(n.kind==='source'&&/^https:\/\//.test(n.meta.url||'')){
  let a=clean('a','sourceLink','Open IRS reference ↗');a.href=n.meta.url;a.target='_blank';a.rel='noopener noreferrer';detail.append(a)
 }
 // Provide a direct route to the rule's source from a calculated field.
 let sourceIds=new Set();
 for(let e of upstream){
  if(e.kind==='SUPPORTED_BY')sourceIds.add(e.id);
  if(e.kind==='CALCULATED_BY')for(let r of adjacent.get(e.id)||[])if(r.kind==='SUPPORTED_BY'&&r.dir==='back')sourceIds.add(r.id)
 }
 for(let sid of sourceIds){
  let src=byId.get(sid);if(!src)continue;
  let a=clean('a','sourceLink',title(src)+' · '+reference(src)+' ↗');
  if(/^https:\/\//.test(src.meta.url||'')){a.href=src.meta.url;a.target='_blank';a.rel='noopener noreferrer';detail.append(a)}
 }
 if(audience==='admin'){
  let area=clean('div','adminMeta');area.append(clean('div','eyebrow','Administration · read only'));
  for(let [k,v] of Object.entries(n.meta||{})){
   if(k==='display'||v===''||v==null)continue;
   let row=clean('div','meta');row.append(clean('b','',k.replace(/([A-Z])/g,' $1')),
    document.createTextNode(k==='syntheticCents'?'$'+(v/100).toFixed(2):String(v)));area.append(row)
  }
  let idrow=clean('div','meta');idrow.append(clean('b','','Graph identifier'),document.createTextNode(n.id));area.append(idrow);
  if(n.kind==='rule')area.append(clean('p','muted','Review the source, validity period and dependencies before approving this candidate outside this preview.'));
  detail.append(area)
 }
 function neighborsGroup(titleText,entries){
  if(!entries.length)return;
  detail.append(clean('div','subhead',titleText+' · '+entries.length));
  let list=clean('div','neighbors');
  for(let e of entries){
   let target=byId.get(e.id);if(!target)continue;
   let b=clean('button','neighbor',title(target));
   if(audience==='admin')b.append(clean('small','detailref',' · '+e.kind+(e.meta?.position!==undefined?' · operand '+e.meta.position:'')));
   b.onclick=()=>{select(target.id);if(mode==='tree')openRoot(target.id,false);else reveal(target.id)};
   if(Object.values(e.meta||{}).some(Boolean))b.title=Object.entries(e.meta).map(([k,v])=>k+': '+v).join(' · ');
   list.append(b)
  }
  detail.append(list)
 }
 neighborsGroup('Depends on / references',upstream);neighborsGroup('Used by',downstream);
 highlight();
 if(mode==='full')paintLabels(d3.zoomTransform(svg.node()));
}
function reveal(id){
 let n=layer.selectAll('.graphnode').filter(d=>d.id===id).datum();
 if(!n)return;
 let r=$('#graph').getBoundingClientRect(),k=1.6;
 svg.transition().duration(300).call(zoom.transform,d3.zoomIdentity.translate(r.width/2-k*n.x,r.height/2-k*n.y).scale(k));
}
function openRoot(id,remember=true){
 if(!byId.has(id))return;
 if(remember&&rootId&&rootId!==id)history.push(rootId);
 rootId=id;mode='tree';collapsed.clear();expanded.clear();select(id);render()
}
async function load(){
 let req=++currentRequest;$('#status').textContent='Loading graph…';
 let scope=view==='ontology'?'knowledge':view==='case'?'case':'trace';
 try{
  let response=await fetch('/explore?scope='+scope+'&field='+encodeURIComponent($('#field').value));
  if(!response.ok)throw Error('Graph request failed');
  let result=await response.json();if(req!==currentRequest)return;
  data=result;index();updateAdminSummary();selected=null;rootId=fieldId();history=[];collapsed.clear();expanded.clear();
  $('#detail').replaceChildren(clean('p','muted','Select a node to inspect its relationships and sources.'));
  $('#matches').replaceChildren();$('#search').value='';render();
  if(byId.has(rootId))select(rootId);
 }catch(e){if(req===currentRequest)$('#status').textContent=e.message}
}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{
 view=b.dataset.view;document.querySelectorAll('[data-view]').forEach(x=>x.classList.toggle('active',x===b));
 $('.heading h2').textContent={ontology:'IRS knowledge graph',case:'Synthetic case graph',calculation:'Calculation dependencies',trace:'Execution trace'}[view];load()
});
$('#field').onchange=load;
$('#force').onclick=()=>{mode='full';render()};
$('#tree').onclick=()=>openRoot(selected||rootId||fieldId());
$('#focus').onclick=()=>openRoot(selected||rootId||fieldId());
$('#back').onclick=()=>{direction='back';$('#direction').value='back';openRoot(selected||rootId||fieldId())};
$('#forward').onclick=()=>{direction='forward';$('#direction').value='forward';openRoot(selected||rootId||fieldId())};
$('#direction').onchange=e=>{direction=e.target.value;render()};
$('#depth').onchange=()=>{collapsed.clear();expanded.clear();render()};
$('#rootback').onclick=()=>{if(history.length)openRoot(history.pop(),false);else openRoot(fieldId(),false)};
$('#reset').onclick=fit;
$('#plus').onclick=()=>svg.transition().call(zoom.scaleBy,1.4);
$('#minus').onclick=()=>svg.transition().call(zoom.scaleBy,1/1.4);
$('#search').oninput=e=>{
 let q=e.target.value.trim().toLowerCase(),box=$('#matches');box.replaceChildren();if(!q)return;
 let found=data.nodes.filter(n=>(title(n)+' '+reference(n)+' '+n.label+' '+n.kind+' '+n.id).toLowerCase().includes(q));
 box.append(clean('p','muted',found.length+' matches'));
 for(let n of found.slice(0,30)){
  let b=clean('button','',title(n)+' · '+reference(n));b.onclick=()=>{
   enabled.add(n.kind);let chk=document.querySelector('#filter-'+n.kind);if(chk)chk.checked=true;
   box.replaceChildren();select(n.id);if(mode==='tree')openRoot(n.id);else{renderFull();select(n.id);reveal(n.id)}
  };box.append(b)
 }
};
function updateAdminSummary(){
 let box=$('#adminSummary');box.replaceChildren(clean('strong','','Graph review summary'));
 let rules=data.nodes.filter(n=>n.kind==='rule'), candidates=rules.filter(n=>n.meta.status==='candidate');
 let sources=data.nodes.filter(n=>n.kind==='source'&&n.display?.context==='IRS citation');
 box.append(clean('span','',candidates.length+' of '+rules.length+' rules are candidates · '+sources.length+' IRS references in this view.'));
}
function setAudience(value){
 audience=value;
 $('#userMode').classList.toggle('active',value==='user');$('#adminMode').classList.toggle('active',value==='admin');
 $('#adminTools').hidden=value!=='admin';
 $('#adminSummary').hidden=value!=='admin';updateAdminSummary();
 $('#modeHelp').textContent=value==='user'?'Plain-language explanations and guided exploration.':'Read-only rule metadata, provenance and technical queries.';
 $('#guideText').textContent=value==='user'?'Select a field to understand its inputs. Open Live tree to follow the calculation.':'Inspect rule versions, effective dates, source references and dependency links. Review states are read only.';
 if(selected)select(selected);
}
$('#userMode').onclick=()=>setAudience('user');$('#adminMode').onclick=()=>setAudience('admin');
for(let [kind,color] of Object.entries(colors)){
 let row=clean('label','filter'),check=clean('input');check.type='checkbox';check.checked=true;check.id='filter-'+kind;
 let dot=clean('i','dot');dot.style.background=color;
 row.append(check,dot,document.createTextNode(names[kind]));$('#filters').append(row);
 check.onchange=()=>{check.checked?enabled.add(kind):enabled.delete(kind);render()};
 let legend=clean('span'),ld=clean('i','dot');ld.style.background=color;legend.append(ld,document.createTextNode(names[kind]));$('#legend').append(legend)
}
for(let [kind,name] of Object.entries(relationNames)){
 let row=clean('label','filter'),check=clean('input');check.type='checkbox';check.checked=true;
 row.append(check,document.createTextNode(name));$('#relationfilters').append(row);
 check.onchange=()=>{check.checked?relations.add(kind):relations.delete(kind);render()};
}
for(let n of ['mfj_rules','year_rules','dependencies','sources','lineage'])$('#query').add(new Option(n,n));
$('#run').onclick=async()=>{
 try{let r=await fetch('/queries/'+$('#query').value);if(!r.ok)throw Error('Query failed');$('#results').textContent=JSON.stringify(await r.json(),null,2)}
 catch(e){$('#results').textContent=e.message}
};
load();
