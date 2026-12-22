/* Read-only graph workspace. All nodes and links come from the RDF projection. */
const $=s=>document.querySelector(s);
const colors={calculation:'#147a76',input:'#477da9',rule:'#a76a27',source:'#a45072',evidence:'#7658a8'};
const names={calculation:'Form calculation',input:'Input concept',rule:'Tax rule',source:'Source',evidence:'Evidence'};
const svg=d3.select('#graph'), layer=svg.append('g');
const zoom=d3.zoom().scaleExtent([.025,6]).on('zoom',e=>layer.attr('transform',e.transform));
svg.call(zoom);
let data={nodes:[],links:[]}, byId=new Map(), adjacent=new Map(), selected=null, rootId=null;
let mode='full', view='ontology', direction='back', history=[], collapsed=new Set(), expanded=new Set();
const relationNames={DEPENDS_ON:'Depends on',CALCULATED_BY:'Calculated by',SUPPORTED_BY:'Supported by',HAS_EVIDENCE:'Has evidence',FROM_SOURCE:'From source'};
let enabled=new Set(Object.keys(colors)), relations=new Set(Object.keys(relationNames)), simulation=null, currentRequest=0, bounds=null;
const fieldId=()=> 'https://taxgram.example/id/2025/'+encodeURIComponent($('#field').value);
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
 group.append('title').text(n=>n.label+' · '+names[n.kind]);
 group.append('text').attr('x',10).attr('y',4).text(n=>n.id===selected||n.label==='1040 9'?n.label:'');
 function draw(){
  edge.attr('x1',l=>l.source.x).attr('y1',l=>l.source.y).attr('x2',l=>l.target.x).attr('y2',l=>l.target.y);
  group.attr('transform',n=>'translate('+n.x+','+n.y+')')
 }
 group.on('click',(e,n)=>{e.stopPropagation();select(n.id);group.select('text').text(d=>d.id===selected||d.label==='1040 9'?d.label:'')})
  .on('mouseenter',function(e,n){d3.select(this).select('text').text(n.label)})
  .on('mouseleave',function(e,n){d3.select(this).select('text').text(n.id===selected||n.label==='1040 9'?n.label:'')})
  .call(d3.drag().on('drag',(e,n)=>{n.x=e.x;n.y=e.y;draw();measure(nodes)}));
 draw();measure(nodes,30);highlight();fit();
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
  let obj={id,key,label:n.label,kind:n.kind,more:next.length,closed,cycle,children:[]};
  if(!cycle&&!closed)for(let e of next){
   if(count>=limit)break;
   obj.children.push(branch(e.id,[...path,e.id],new Set([...ancestors,id]),depth+1))
  }
  return obj
 }
 let tree=d3.hierarchy(branch(root,[root],new Set(),0));
 d3.tree().nodeSize([46,240])(tree);
 let points=tree.descendants();
 // Transpose D3 coordinates to read from left to right.
 let edges=layer.append('g').selectAll('path').data(tree.links()).join('path').attr('class','edge')
  .attr('stroke-width',1.7).attr('d',d3.linkHorizontal().x(n=>n.y).y(n=>n.x));
 let groups=layer.append('g').selectAll('g').data(points).join('g').attr('class','treeNode')
  .attr('transform',n=>'translate('+n.y+','+n.x+')');
 groups.append('rect').attr('x',-8).attr('y',-16).attr('width',210).attr('height',32).attr('rx',8);
 groups.append('circle').attr('cx',5).attr('r',5).attr('fill',n=>colors[n.data.kind]);
 groups.append('text').attr('x',16).attr('y',4).text(n=>n.data.label.length>24?n.data.label.slice(0,23)+'…':n.data.label);
 groups.append('text').attr('class','toggle').attr('x',187).attr('y',4).attr('text-anchor','middle')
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
 bounds=[d3.min(points,n=>n.y)-12,d3.min(points,n=>n.x)-22,d3.max(points,n=>n.y)+205,d3.max(points,n=>n.x)+22];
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
 let badge=clean('span','kind',names[n.kind]);badge.style.background=colors[n.kind];detail.append(badge,clean('h3','detailtitle',n.label));
 for(let [k,v] of Object.entries(n.meta||{})){
  if(v===''||v==null)continue;
  let row=clean('div','meta');row.append(clean('b','',k.replace(/([A-Z])/g,' $1')));
  if(k==='url'&&/^https:\/\//.test(v)){let a=clean('a','',v);a.href=v;a.target='_blank';a.rel='noopener noreferrer';row.append(a)}
  else if(k==='syntheticCents')row.append(document.createTextNode('$'+(v/100).toLocaleString(undefined,{minimumFractionDigits:2})));
  else row.append(document.createTextNode(String(v)));
  detail.append(row)
 }
 let neighbors=adjacent.get(id)||[];detail.append(clean('div','subhead','Connected nodes · '+neighbors.length));
 let list=clean('div','neighbors');
 for(let e of neighbors){
  let target=byId.get(e.id);if(!target)continue;
  let b=clean('button','neighbor',e.kind.replaceAll('_',' ').toLowerCase()+' · '+target.label);
  b.onclick=()=>{select(target.id);if(mode==='tree')openRoot(target.id,false);else reveal(target.id)};
  if(Object.values(e.meta||{}).some(Boolean))b.title=Object.entries(e.meta).map(([k,v])=>k+': '+v).join(' · ');
  list.append(b)
 }
 detail.append(list);highlight();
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
  data=result;index();selected=null;rootId=fieldId();history=[];collapsed.clear();expanded.clear();
  $('#detail').replaceChildren(clean('p','muted','Select a node to inspect its relationships and sources.'));
  $('#matches').replaceChildren();$('#search').value='';render();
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
$('#back').onclick=()=>{direction='back';$('#direction').value='back';highlight();if(mode==='tree')renderTree()};
$('#forward').onclick=()=>{direction='forward';$('#direction').value='forward';highlight();if(mode==='tree')renderTree()};
$('#direction').onchange=e=>{direction=e.target.value;render()};
$('#depth').onchange=()=>{collapsed.clear();expanded.clear();render()};
$('#rootback').onclick=()=>{if(history.length)openRoot(history.pop(),false);else openRoot(fieldId(),false)};
$('#reset').onclick=fit;
$('#plus').onclick=()=>svg.transition().call(zoom.scaleBy,1.4);
$('#minus').onclick=()=>svg.transition().call(zoom.scaleBy,1/1.4);
$('#search').oninput=e=>{
 let q=e.target.value.trim().toLowerCase(),box=$('#matches');box.replaceChildren();if(!q)return;
 let found=data.nodes.filter(n=>(n.label+' '+n.kind+' '+n.id).toLowerCase().includes(q));
 box.append(clean('p','muted',found.length+' matches'));
 for(let n of found.slice(0,30)){
  let b=clean('button','',n.label+' · '+names[n.kind]);b.onclick=()=>{
   enabled.add(n.kind);let chk=document.querySelector('#filter-'+n.kind);if(chk)chk.checked=true;
   box.replaceChildren();select(n.id);if(mode==='tree')openRoot(n.id);else{renderFull();select(n.id);reveal(n.id)}
  };box.append(b)
 }
};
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
