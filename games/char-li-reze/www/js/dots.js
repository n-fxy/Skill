/* خال و خانە — dots and boxes for 1–4 players */
{
const K=KG;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#fff8ec"/>'+
 '<rect x="40" y="20" width="26" height="26" fill="#ed2024" opacity=".3"/><rect x="66" y="46" width="26" height="26" fill="#3a8dde" opacity=".3"/>'+
 '<path d="M40 20H66V46H40ZM66 46H92V72H66ZM92 20H118M118 20V46M40 72H66M92 46H118" stroke="#1d2f22" stroke-width="3.5" fill="none" stroke-linecap="round"/>'+
 '<path d="M40 20H66V46H40Z" stroke="#ed2024" stroke-width="3.5" fill="none"/><path d="M66 46H92V72H66Z" stroke="#3a8dde" stroke-width="3.5" fill="none"/>'+
 [0,1,2,3].map(c=>[0,1,2].map(r=>'<circle cx="'+(40+c*26)+'" cy="'+(20+r*26)+'" r="4" fill="#3b2a12"/>').join('')).join('')+
 '<use href="#pom" x="45" y="25" width="16" height="16"/><use href="#star" x="71" y="51" width="16" height="16"/></svg>';

K.games.push({id:'dots',cat:'board',tc:'#6a7f2a',title:'خال و خانە',min:1,max:4,cpu:true,levels:true,art:ART,
 rules:'ل نۆرا خۆ خەتەکی د ناڤبەرا دوو خالێن نێزیک دا بکێشە. ئەگەر تە لایێ چارێ یێ خانەکێ کێشا، ئەو خانە یا تەیە و جارەکا دی یاری دکەی. دەمێ هەمی خانە هاتنە گرتن، یێ پتر خانە گرتین دبەت.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,n=P<=2?5:6,H=(n+1)*n,V=n*(n+1),L=H+V,U=10,M=3,W=n*U+2*M;
  const vsCpu=ps.some(p=>p.cpu);
  const line=new Array(L).fill(-1),box=new Array(n*n).fill(-1),sides=new Array(n*n).fill(0),adj=[],geo=[];
  for(let r=0;r<=n;r++)for(let c=0;c<n;c++){const a=[];if(r>0)a.push((r-1)*n+c);if(r<n)a.push(r*n+c);adj.push(a);geo.push([M+c*U,M+r*U,M+(c+1)*U,M+r*U])}
  for(let r=0;r<n;r++)for(let c=0;c<=n;c++){const a=[];if(c>0)a.push(r*n+c-1);if(c<n)a.push(r*n+c);adj.push(a);geo.push([M+c*U,M+r*U,M+c*U,M+(r+1)*U])}
  let turn=cfg.round%P,pts=new Array(P).fill(0),done=0,busy=false,dead=false,gid=0,last=-1;

  let s='<svg viewBox="0 0 '+W+' '+W+'" role="group" aria-label="تەختێ خالان">';
  for(let b=0;b<n*n;b++){const r=Math.floor(b/n),c=b%n;s+='<g class="bx" id="bx'+b+'"></g>'}
  geo.forEach((g,i)=>{s+='<line class="hit" data-i="'+i+'" x1="'+g[0]+'" y1="'+g[1]+'" x2="'+g[2]+'" y2="'+g[3]+'"/><line class="ln" id="ln'+i+'" x1="'+g[0]+'" y1="'+g[1]+'" x2="'+g[2]+'" y2="'+g[3]+'"/>'});
  for(let r=0;r<=n;r++)for(let c=0;c<=n;c++)s+='<circle class="dt" cx="'+(M+c*U)+'" cy="'+(M+r*U)+'" r="1.25"/>';
  area.innerHTML='<div class="dbx">'+s+'</svg></div>';
  const svg=area.querySelector('svg');
  svg.addEventListener('click',e=>{const t=e.target.closest('.hit');if(t&&canMove())play(+t.dataset.i)});

  function canMove(){return !busy&&!dead&&done<n*n&&!ps[turn].cpu}
  function play(i){
   if(line[i]>=0)return;
   line[i]=turn;let got=false;
   for(const b of adj[i]){sides[b]++;if(sides[b]===4){box[b]=turn;pts[turn]++;done++;got=true;drawBox(b)}}
   const el=svg.getElementById?svg.getElementById('ln'+i):document.getElementById('ln'+i);
   el.classList.add('on');el.style.stroke=K.COL[ps[turn].ci].c;
   if(last>=0){const o=document.getElementById('ln'+last);if(o)o.style.strokeWidth=''}
   el.style.strokeWidth='2.4';last=i;
   K.sfx(got?'good':'tap',turn);
   if(done===n*n){status();const mx=Math.max(...pts),win=pts.map((v,k)=>v===mx?k:-1).filter(k=>k>=0);api.over(win.length===P?[]:win);return}
   if(!got)turn=(turn+1)%P;
   status();
   if(ps[turn].cpu)cpu()}
  function drawBox(b){const r=Math.floor(b/n),c=b%n,x=M+c*U,y=M+r*U,ci=ps[box[b]].ci;
   document.getElementById('bx'+b).innerHTML='<rect x="'+x+'" y="'+y+'" width="'+U+'" height="'+U+'" fill="'+K.COL[ci].c+'" opacity=".28"/><use href="#'+K.COL[ci].s+'" x="'+(x+2)+'" y="'+(y+2)+'" width="'+(U-4)+'" height="'+(U-4)+'"/>'}
  function status(){
   api.chips(pts,done===n*n?-1:turn);
   if(done===n*n)return api.status(K.winText((()=>{const mx=Math.max(...pts),w=pts.map((v,k)=>v===mx?k:-1).filter(k=>k>=0);return w.length===P?[]:w})(),ps),-1);
   api.status(vsCpu?(ps[turn].cpu?'کۆمپیوتەر هزر دکەت…':'نۆرا تەیە'):'نۆرا '+ps[turn].name,ps[turn].ci)}

  /* computer */
  function free(){const a=[];for(let i=0;i<L;i++)if(line[i]<0)a.push(i);return a}
  function gives(i){ // boxes the next player can then take in a row
   const sd=sides.slice(),ln=line.slice();ln[i]=1;for(const b of adj[i])sd[b]++;
   let cnt=0,again=true;
   while(again){again=false;for(let j=0;j<L;j++){if(ln[j]>=0)continue;if(adj[j].some(b=>sd[b]===3)){ln[j]=1;for(const b of adj[j]){sd[b]++;if(sd[b]===4)cnt++}again=true}}}
   return cnt}
  function choose(lv){
   const av=free(),take=av.filter(i=>adj[i].some(b=>sides[b]===3));
   if(take.length&&(lv>0||Math.random()<.6))return K.pick(take);
   const safe=av.filter(i=>adj[i].every(b=>sides[b]<2));
   if(lv===0)return K.pick(safe.length&&Math.random()<.75?safe:av);
   if(safe.length)return K.pick(safe);
   if(lv===1)return K.pick(av);
   let best=1e9,pick=[];for(const i of av){const g=gives(i);if(g<best){best=g;pick=[i]}else if(g===best)pick.push(i)}
   return K.pick(pick)}
  function cpu(){busy=true;const my=gid;setTimeout(()=>{if(dead||my!==gid)return;busy=false;play(choose(cfg.level))},520)}

  status();if(ps[turn].cpu)cpu();
  return{destroy(){dead=true;gid++}}}});
}
