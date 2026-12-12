/* چار ل ڕێزێ — four in a row for 1–4 players, and online for two */
{
const K=KG,DIRS=[[1,0],[0,1],[1,1],[1,-1]];

function rules(C,R){
 const N=C*R,WIN=[],mid=Math.floor(C/2),ORDER=Array.from({length:C},(_,i)=>i).sort((a,b)=>Math.abs(a-mid)-Math.abs(b-mid));
 for(let c=0;c<C;c++)for(let r=0;r<R;r++)for(const[dc,dr]of DIRS){const ec=c+3*dc,er=r+3*dr;if(ec>=0&&ec<C&&er>=0&&er<R)WIN.push([0,1,2,3].map(k=>(c+k*dc)*R+r+k*dr))}
 function line(cells,c,r,p){
  for(const[dc,dr]of DIRS){const L=[c*R+r];
   for(const s of[1,-1]){let x=c+dc*s,y=r+dr*s;while(x>=0&&x<C&&y>=0&&y<R&&cells[x*R+y]===p){L.push(x*R+y);x+=dc*s;y+=dr*s}}
   if(L.length>=4)return L}
  return null}
 function build(moves,starter,P){
  const cells=new Array(N).fill(-1),h=new Array(C).fill(0);let over=null,n=0;
  for(const c of moves){if(over||!(Number.isInteger(c)&&c>=0&&c<C)||h[c]>=R)break;
   const p=(starter+n)%P,r=h[c]++;cells[c*R+r]=p;n++;
   const L=line(cells,c,r,p);if(L)over={w:p,L};else if(n===N)over={w:-1,L:[]}}
  return{cells,h,over,n,turn:(starter+n)%P}}
 function evalPos(cells,p){
  const q=1-p;let s=0;
  for(let r=0;r<R;r++){const v=cells[mid*R+r];if(v===p)s+=3;else if(v===q)s-=3}
  for(const w of WIN){let a=0,b=0;for(const i of w){const v=cells[i];if(v===p)a++;else if(v===q)b++}
   if(b===0){if(a===3)s+=5;else if(a===2)s+=2}else if(a===0){if(b===3)s-=6;else if(b===2)s-=2}}
  return s}
 function nega(cells,h,p,d,a,b){
  if(d===0)return evalPos(cells,p);
  let best=-1e9,any=false;
  for(const c of ORDER){if(h[c]>=R)continue;any=true;
   const r=h[c]++,i=c*R+r;cells[i]=p;
   const s=line(cells,c,r,p)?1e5+d:-nega(cells,h,1-p,d-1,-b,-a);
   cells[i]=-1;h[c]--;
   if(s>best)best=s;if(best>a)a=best;if(a>=b)break}
  return any?best:0}
 function think(g,p,level){
  const cells=g.cells.slice(),h=g.h.slice(),legal=ORDER.filter(c=>h[c]<R);
  if(level===0&&Math.random()<.3)return K.pick(legal);
  const depth=[2,4,7][level];let best=-Infinity,pick=[];
  for(const c of legal){const r=h[c]++,i=c*R+r;cells[i]=p;
   const lo=level===0||best===-Infinity?-1e9:best-1;
   let s=line(cells,c,r,p)?1e6:-nega(cells,h,1-p,depth-1,-1e9,-lo);
   cells[i]=-1;h[c]--;
   if(level===0)s+=Math.random()*8;
   if(s>best){best=s;pick=[c]}else if(s===best)pick.push(c)}
  return K.pick(pick)}
 return{C,R,N,line,build,think}}

const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#f4c37e"/><path d="M0 100V70L30 52 60 66 92 46 130 64 160 54V100Z" fill="#4f8458"/><rect x="30" y="14" width="100" height="74" rx="10" fill="#7d4a22"/>'+
 [0,1,2,3].map(c=>[0,1,2].map(r=>'<circle cx="'+(46+c*23)+'" cy="'+(32+r*22)+'" r="9" fill="#1a4431"/>').join('')).join('')+
 '<use href="#pom" x="37" y="67" width="18" height="18"/><use href="#sun" x="60" y="67" width="18" height="18"/><use href="#pom" x="60" y="45" width="18" height="18"/><use href="#leaf" x="83" y="67" width="18" height="18"/><use href="#star" x="106" y="67" width="18" height="18"/><use href="#sun" x="83" y="45" width="18" height="18"/></svg>';

K.games.push({id:'four',cat:'board',tc:'#a0582a',title:'چار ل ڕێزێ',min:1,max:4,cpu:true,levels:true,online:true,art:ART,
 rules:'ل نۆرا خۆ ستوونەکێ هەلبژێرە، دانکا تە دکەڤیتە خوارێ. یێ پێشی چار دانکان ل سەر ئێک ڕێزێ کۆم بکەت — ئاسۆیی، ستوونی یان لار — دبەت. بۆ ٣ و ٤ یاریکەران تەخت مەزنترە. ئۆنلاین: ژوورەکێ چێکە و ژمارا وێ بفرێکە بۆ هەڤالێ خۆ.',
 start(area,cfg,api){
  const online=cfg.online,P=online?2:cfg.players.length,G=P<=2?rules(7,6):P===3?rules(8,7):rules(9,7),C=G.C,R=G.R,N=G.N,ps=cfg.players;
  const vsCpu=!online&&P===2&&ps[1].cpu;
  let moves=[],starter=online?0:cfg.round%P,st=G.build([],starter,P),busy=false,gid=0,dead=false;
  let room=null,roomState='wait',net=null,netScore=[0,0],joining=false;

  area.innerHTML=(online?'<div class="netbox"></div>':'')+'<div class="b4" style="--c:'+C+'"></div><div class="feet" aria-hidden="true"><i></i><i></i></div>';
  const bd=area.querySelector('.b4'),holes=[],cols=[];
  for(let c=0;c<C;c++){const col=document.createElement('button');col.className='col';col.dataset.c=c;col.setAttribute('aria-label','ستوونا '+K.kd(c+1));
   for(let r=R-1;r>=0;r--){const cell=document.createElement('div');cell.className='cell';const ho=document.createElement('div');ho.className='hole';ho.dataset.v='-1';cell.appendChild(ho);col.appendChild(cell);holes[c*R+r]=ho}
   bd.appendChild(col);cols.push(col)}
  bd.addEventListener('click',e=>{const col=e.target.closest('.col');if(col)drop(+col.dataset.c)});
  const undoBtn=online?null:api.act('پاشڤە',undo);

  function cur(){return online?(net?{m:net.moves,s:net.r%2}:{m:[],s:0}):{m:moves,s:starter}}
  function draw(anim){
   const g=cur(),last=g.m.length?g.m[g.m.length-1]:-1,li=last>=0?last*R+st.h[last]-1:-1,win=new Set(st.over?st.over.L:[]);
   for(let i=0;i<N;i++){const ho=holes[i],v=st.cells[i];
    if(ho.dataset.v!==String(v)||(anim&&i===li)){ho.dataset.v=v;
     ho.innerHTML=v<0?'':'<div class="pc">'+K.icon(v,'')+'</div>';
     if(anim&&i===li&&v>=0){const pc=ho.firstChild;pc.style.setProperty('--d',R-(i%R));pc.classList.add('new')}}
    ho.classList.toggle('last',i===li&&!st.over);ho.classList.toggle('win',win.has(i))}
   if(anim&&li>=0){const v=st.cells[li];setTimeout(()=>K.sfx('drop',v),150+(R-(li%R))*50)}
   const can=canMove();cols.forEach((col,c)=>col.setAttribute('aria-disabled',String(!can||st.h[c]>=R)))}
  function canMove(){
   if(st.over||busy||dead)return false;
   if(online)return !!net&&net.seat>=0&&st.turn===net.seat&&oppHere();
   return !(vsCpu&&st.turn===1)}

  /* ---- names & status ---- */
  function nplayers(){ // players shown when online, by seat
   const a=[];for(let s=0;s<2;s++){let nm;
    if(net&&net.seat===s)nm=K.names[0]||'تو';
    else{const o=others().find(p=>p.presence.seat===s);nm=o&&K.clean(o.presence.n)||(net&&net.seat>=0?'هەڤال':K.COL[s].n)}
    a.push({name:nm,ci:s,cpu:false})}
   return a}
  function status(){
   let p=st.turn,t;
   if(st.over){p=st.over.w;
    if(p<0)t='وەکهەڤ! کەسی نەبر';
    else if(online)t=net&&net.seat===p?'تە بر! پیرۆزە':'سەرکەفتن بۆ '+nplayers()[p].name;
    else t=K.winText([p],ps)}
   else if(online){
    if(!net){t='ژوورەکێ چێکە یان هەرە ژوورا هەڤالی';p=-1}
    else if(net.seat===-2){t='جهێ تە دهێتە دیارکرن…';p=-1}
    else if(net.seat===-1)t='تو تەماشە دکەی · نۆرا '+nplayers()[p].name;
    else if(!oppHere())t='چاڤەڕێی هەڤالێ خۆ بە…';
    else t=p===net.seat?'نۆرا تەیە':nplayers()[p].name+' هزر دکەت…'}
   else if(vsCpu)t=p===0?'نۆرا تەیە':'کۆمپیوتەر هزر دکەت…';
   else t='نۆرا '+ps[p].name;
   api.status(t,p);
   if(online)api.chips(netScore,st.over?-1:(net&&net.seat>=-1?st.turn:-1),nplayers());
   else api.chips(null,st.over?-1:st.turn)}

  function refresh(anim){
   if(dead)return;
   const g=cur();st=G.build(g.m,g.s,P);g.m.length=st.n;
   draw(anim);status();
   if(undoBtn)undoBtn.disabled=busy||!moves.length||(vsCpu&&!moves.some((c,i)=>(starter+i)%2===0));
   if(st.over&&anim)result();
   if(vsCpu&&!st.over&&st.turn===1&&!busy)cpuTurn()}
  function result(){
   const w=st.over.w;
   if(online){if(!net||net.seat<0||net.seen.has(net.r))return;net.seen.add(net.r);if(w>=0)netScore[w]++;status();
    api.over(w<0?[]:[w],w<0?'وەکهەڤ! کەسی نەبر':w===net.seat?'تە بر! پیرۆزە':'سەرکەفتن بۆ '+nplayers()[w].name,nplayers());return}
   api.over(w<0?[]:[w]);status()}
  function cpuTurn(){
   busy=true;const my=gid;draw(false);
   setTimeout(()=>{if(my!==gid||dead){busy=false;return}
    const c=G.think(st,1,cfg.level);busy=false;moves.push(c);refresh(true)},450)}
  function drop(c){
   if(!canMove()||st.h[c]>=R)return;
   if(online){net.moves.push(c);pub()}else moves.push(c);
   refresh(true)}
  function undo(){
   if(busy)return;gid++;
   if(vsCpu){do{moves.pop()}while(moves.length&&G.build(moves,starter,P).turn!==0)}else moves.pop();
   refresh(false)}
  const key=e=>{if(e.target.closest&&e.target.closest('input'))return;const k=+K.latin(e.key);if(k>=1&&k<=C&&e.key.length===1&&!e.ctrlKey&&!e.metaKey&&!e.altKey){K.audio();drop(k-1)}};
  document.addEventListener('keydown',key);

  /* ---- online ---- */
  const box=online?area.querySelector('.netbox'):null;
  if(online){
   box.innerHTML='<div class="panel"><div class="nw"><p>ل بەندا پەیوەندیێ…</p></div>'+
    '<div class="nno" hidden><p>'+(K.IN_CLAUDE?'یاریا ئۆنلاین ل ڤێرێ کار ناکەت. هەردوو یاریکەر دڤێت ڤێ یاریێ ب حسابێ خۆ یێ Claude ڤەکەن، نە ب لینکێ گشتی.':'یاریا ئۆنلاین ل ڤێرێ کار ناکەت.')+'</p></div>'+
    '<div class="nlobby" hidden><p>ژوورەکێ چێکە و ژمارا وێ بفرێکە بۆ هەڤالێ خۆ.</p><div class="row" style="margin-bottom:14px"><button class="btn mk">ژوورەکێ چێکە</button></div>'+
    '<p>یان ژمارا ژوورا هەڤالێ خۆ بنڤێسە:</p><form class="row jf"><input class="inp code jc" maxlength="8" inputmode="numeric" autocomplete="off" aria-label="ژمارا ژوورێ" placeholder="١٢٣٤٥"><button class="btn gh jb" type="submit">هەرە ژوورێ</button></form>'+
    '<p class="nerr" style="margin-top:12px" aria-live="polite" hidden></p>'+(K.IN_CLAUDE?'':'<p style="margin-top:12px">بۆ یاریا ئۆنلاین، هەردوو مۆبایل دڤێت ئینتەرنێت هەبن.</p>')+'</div>'+
    '<div class="nin" hidden><p>ژمارا ژوورێ — بفرێکە بۆ هەڤالێ خۆ:</p><div class="row" style="margin-bottom:10px"><span class="bigcode ncode"></span><button class="btn gh cp">کۆپی بکە</button>'+(K.APP?'<button class="btn gh sh">بفرێکە</button>':'')+'</div>'+
    '<p class="nseat"></p><p><span class="dot"></span><span class="nwho"></span></p><button class="btn gh lv">دەرکەڤە ژ ژوورێ</button></div></div>';
   const q=s=>box.querySelector(s);
   q('.mk').addEventListener('click',()=>enter(newCode(),true));
   q('.jf').addEventListener('submit',e=>{e.preventDefault();enter(q('.jc').value,false)});
   q('.lv').addEventListener('click',leave);
   q('.cp').addEventListener('click',()=>{if(net)copyText(K.kd(net.code))});
   if(K.APP)q('.sh').addEventListener('click',()=>{if(net)try{K.APP.share('وەرە دگەل من «چار ل ڕێزێ» یاری بکە! ژمارا ژوورێ: '+K.kd(net.code))}catch(e){}});
   K.getRoom().then(r=>{if(dead)return;room=r;roomState=r?'ok':'no';netUI()});
  }
  function newCode(){const a=crypto.getRandomValues(new Uint32Array(5));return Array.from(a,(x,i)=>i?x%10:1+x%9).join('')}
  function others(){return net?net.Rm.peers().filter(p=>!p.sameTab&&p.presence&&p.presence.code===net.code):[]}
  function oppHere(){return !!net&&net.seat>=0&&others().some(p=>p.presence.seat===1-net.seat)}
  function oppName(){const o=net&&net.seat>=0?others().find(p=>p.presence.seat===1-net.seat):null;return o?K.clean(o.presence.n):''}
  function freeSeat(){const t=new Set(others().map(p=>p.presence.seat));return !t.has(0)?0:!t.has(1)?1:-1}
  function pub(){if(net)net.Rm.presence({code:net.code,seat:net.seat,r:net.r,m:net.moves.slice(),n:K.names[0]||null}).catch(()=>{})}
  function valid(p){const r=p.presence.r,m=p.presence.m;return Number.isInteger(r)&&r>=0&&r<1e6&&Array.isArray(m)&&m.length<=N&&m.every(x=>Number.isInteger(x)&&x>=0&&x<C)}
  async function enter(code,host){
   if(!room||net||joining)return;
   code=K.latin(code).replace(/[^0-9]/g,'').slice(0,8);
   if(code.length<4){netErr('ژمارا ژوورێ ب دروستی بنڤێسە');return}
   joining=true;netBusy(true);netErr(K.IN_CLAUDE?'':'پەیوەندی دهێتە چێکرن…');
   let Rm,named=true;
   try{Rm=await room.join('c4-'+code)}
   catch(e){const k=e&&e.code;
    if(K.IN_CLAUDE&&(k==='not_permitted'||k==='limit_reached'||k==='upstream_error')){Rm=room;named=false}
    else{joining=false;netBusy(false);netErr(K.IN_CLAUDE?'نەشیا بچیتە ژوورێ. دیسا هەول بدە.':'نەشیا ب ئینتەرنێتێ ڤە گرێبدەت. ئینتەرنێتێ پشکنە و دیسا هەول بدە.');return}}
   joining=false;netBusy(false);netErr('');
   if(dead){if(named)Rm.leave().catch(()=>{});return}
   net={code,Rm,named,seat:host?0:-2,r:0,moves:[],seen:new Set(),opp:false,conn:true,un:[]};
   net.un.push(Rm.onPeers(onPeers,lost),Rm.onConnection(c=>{if(net){net.conn=c;netUI()}},lost));
   pub();
   if(!host)setTimeout(()=>{if(net&&net.seat===-2){net.seat=freeSeat();pub();refresh(false);netUI()}},1800);
   netUI();refresh(false);
   if(host)K.toast('ژوور هاتە چێکرن')}
  function onPeers(){
   if(!net)return;
   const me=net.Rm.peers().find(p=>p.sameTab),os=others();let changed=false,anim=false;
   if(net.seat>=0&&me&&os.some(p=>p.presence.seat===net.seat&&p.peer<me.peer)){net.seat=freeSeat();changed=true;K.toast(net.seat<0?'هەردوو جهـ پڕن، تو تەماشە دکەی':'جهێ تە هاتە گوهۆڕین')}
   let best={r:net.r,m:net.moves};
   for(const p of os){if(!valid(p))continue;const r=p.presence.r,m=p.presence.m;
    if(r>best.r||(r===best.r&&(m.length>best.m.length||(m.length===best.m.length&&JSON.stringify(m)<JSON.stringify(best.m)))))best={r,m}}
   if(best.m!==net.moves){anim=best.r===net.r&&best.m.length===net.moves.length+1&&net.moves.every((c,i)=>c===best.m[i]);net.r=best.r;net.moves=best.m.slice();changed=true}
   if(net.seat>=0){const o=oppHere(),on=oppName();if(o&&!net.opp)K.toast(on?on+' هاتە ژوورێ':'هەڤالێ تە هات');if(!o&&net.opp)K.toast('هەڤالێ تە دەرکەفت');net.opp=o}
   if(changed)pub();
   refresh(anim);netUI()}
  function lost(){if(!net)return;const n=net;net=null;try{n.un.forEach(u=>u())}catch(e){}K.toast('پەیوەندی ب ژوورێ ڤە نەما');netUI();refresh(false)}
  function leave(){if(!net)return;const n=net;net=null;try{n.un.forEach(u=>u())}catch(e){}
   if(n.named)n.Rm.leave().catch(()=>{});else n.Rm.presence({code:null,seat:null,r:null,m:null,n:null}).catch(()=>{});
   netScore=[0,0];if(!dead){netUI();refresh(false)}}
  function netErr(t){if(!box)return;const e=box.querySelector('.nerr');e.textContent=t;e.hidden=!t}
  function netBusy(b){box.querySelector('.mk').disabled=b;box.querySelector('.jb').disabled=b}
  function netUI(){
   if(!box||dead)return;const q=s=>box.querySelector(s);
   q('.nw').hidden=roomState!=='wait';q('.nno').hidden=roomState!=='no';q('.nlobby').hidden=roomState!=='ok'||!!net;q('.nin').hidden=!net;
   if(!net)return;
   q('.ncode').textContent=K.kd(net.code);
   q('.nseat').textContent=net.seat===0?'تو یاریکەرێ سۆری (هنار).':net.seat===1?'تو یاریکەرێ زەری (ڕۆژ).':net.seat===-1?'هەردوو جهـ پڕن — تو تەماشە دکەی.':'جهێ تە دهێتە دیارکرن…';
   const n=others().length,o=net.seat>=0&&oppHere(),on=oppName();
   q('.dot').classList.toggle('on',net.conn&&(o||net.seat<0&&n>0));
   q('.nwho').textContent=!net.conn?'پەیوەندی نینە، دیسا دهێتە گرێدان…':o?(on?on+' ل ژوورێ یە':'هەڤالێ تە ل ژوورێ یە'):net.seat<0?K.kd(n)+' کەس ل ژوورێ نە':'هێشتا کەس نەهاتیە ژوورێ'}
  function copyText(t){
   const fb=()=>{try{const a=document.createElement('textarea');a.value=t;a.style.position='fixed';a.style.opacity='0';document.body.appendChild(a);a.select();const ok=document.execCommand('copy');a.remove();K.toast(ok?'هاتە کۆپیکرن':'کۆپی نەبوو — ژمارێ ب دەست بنڤێسە')}catch(e){K.toast('کۆپی نەبوو — ژمارێ ب دەست بنڤێسە')}};
   try{navigator.clipboard.writeText(t).then(()=>K.toast('هاتە کۆپیکرن'),fb)}catch(e){fb()}}

  refresh(false);
  const ctl={destroy(){dead=true;gid++;document.removeEventListener('keydown',key);leave()}};
  if(online)ctl.restart=()=>{if(!net||net.seat<0){K.toast('پێشی هەرە ژوورەکێ');return}if(!(st.over||!oppHere()||!net.moves.length)){K.toast('یاری هێشتا ب دوماهی نەهاتیە');return}net.r++;net.moves=[];pub();refresh(false)};
  return ctl}});
}
