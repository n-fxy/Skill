/* مالا یاریان — shared code: players, screens, chips, banner, dice, sound, arena */
window.KG={games:[]};
{
const K=KG,$=id=>document.getElementById(id);
K.$=$;
const DIG='٠١٢٣٤٥٦٧٨٩';
K.kd=s=>String(s).replace(/[0-9]/g,d=>DIG[d]).replace(/\./g,'٫');
K.latin=s=>String(s).replace(/[٠-٩]/g,d=>d.charCodeAt(0)-0x660).replace(/[۰-۹]/g,d=>d.charCodeAt(0)-0x6F0);
K.clean=s=>String(s==null?'':s).replace(/[\u0000-\u001f\u007f​-‏‪-‮⁦-⁩]/g,'').trim().slice(0,16);
K.ls={get(k,d){try{const v=localStorage.getItem('kg.'+k);return v==null?d:JSON.parse(v)}catch(e){return d}},set(k,v){try{localStorage.setItem('kg.'+k,JSON.stringify(v))}catch(e){}}};
/* player colours: c = colour, t = text on it, s = piece symbol (first four), n = name */
K.COL=[{c:'#ed2024',t:'#fff',s:'pom',n:'سۆر'},{c:'#febd11',t:'#1d2f22',s:'sun',n:'زەر'},{c:'#3fbf62',t:'#0f2a1a',s:'leaf',n:'کەسک'},{c:'#3a8dde',t:'#fff',s:'star',n:'شین'},
 {c:'#8e5bd1',t:'#fff',n:'مۆر'},{c:'#f07f2b',t:'#1d2f22',n:'پرتەقالی'},{c:'#e2588f',t:'#fff',n:'پەمبەیی'},{c:'#8d5a2b',t:'#fff',n:'قاوەیی'}];
K.icon=(ci,cls)=>{const C=K.COL[ci];return C.s?'<svg class="'+(cls||'ic')+'" aria-hidden="true" viewBox="0 0 100 100"><use href="#'+C.s+'"/></svg>':
 '<svg class="'+(cls||'ic')+'" aria-hidden="true" viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="'+C.c+'"/><circle cx="50" cy="50" r="38" fill="none" stroke="'+C.t+'" stroke-opacity=".35" stroke-width="5"/><text x="50" y="67" text-anchor="middle" font-size="48" font-weight="900" font-family="Kufi,sans-serif" fill="'+C.t+'">'+K.kd(ci+1)+'</text></svg>'};
K.rand=n=>Math.floor(Math.random()*n);
K.pick=a=>a[K.rand(a.length)];
K.shuffle=a=>{for(let i=a.length-1;i>0;i--){const j=K.rand(i+1),t=a[i];a[i]=a[j];a[j]=t}return a};
K.star=(cx,cy,ro,ri,n)=>{let d='';for(let k=0;k<2*n;k++){const a=k*Math.PI/n-Math.PI/2,r=k%2?ri:ro;d+=(k?'L':'M')+(cx+r*Math.cos(a)).toFixed(1)+' '+(cy+r*Math.sin(a)).toFixed(1)}return d+'Z'};
K.IN_CLAUDE=!!(window.claude&&window.claude.use);
K.APP=window.ChlrApp&&typeof window.ChlrApp.share==='function'?window.ChlrApp:null;
K.names=K.ls.get('names',[]);
if(!Array.isArray(K.names))K.names=[];
K.names=K.names.map(K.clean);while(K.names.length<8)K.names.push('');
K.saveNames=()=>K.ls.set('names',K.names);
K.nm=p=>p.cpu?'کۆمپیوتەر':p.name;

/* ---- sound ---- */
let ac=null,sound=K.ls.get('sound',true);
K.audio=()=>{if(!ac){try{ac=new(window.AudioContext||window.webkitAudioContext)()}catch(e){}}else if(ac.state==='suspended')ac.resume().catch(()=>{})};
function tone(f,d,type,vol,when,to){try{const t=ac.currentTime+(when||0),o=ac.createOscillator(),g=ac.createGain();o.type=type||'triangle';o.frequency.setValueAtTime(f,t);if(to)o.frequency.exponentialRampToValueAtTime(to,t+d);g.gain.setValueAtTime(vol||.2,t);g.gain.exponentialRampToValueAtTime(.001,t+d);o.connect(g).connect(ac.destination);o.start(t);o.stop(t+d+.02)}catch(e){}}
K.sfx=(k,p)=>{if(!sound||!ac)return;p=p||0;
 if(k==='drop')tone(250+p*45,.15,'triangle',.28,0,80);
 else if(k==='tap')tone(520+p*70,.06,'square',.06);
 else if(k==='win')[523,659,784,1047].forEach((f,i)=>tone(f,.2,'triangle',.18,i*.12));
 else if(k==='dice')for(let i=0;i<6;i++)tone(160+Math.random()*240,.04,'square',.06,i*.06);
 else if(k==='bad')tone(220,.3,'sawtooth',.1,0,90);
 else if(k==='up')tone(380,.35,'triangle',.18,0,900);
 else if(k==='down')tone(760,.5,'triangle',.16,0,110);
 else if(k==='go')tone(880,.14,'sine',.25);
 else if(k==='hit')tone(140+p*30,.12,'square',.14,0,60);
 else if(k==='good')[660,880].forEach((f,i)=>tone(f,.12,'triangle',.16,i*.09))};
function sndUI(){$('snd').textContent='دەنگ: '+(sound?'ڤەکری':'گرتی');$('snd').setAttribute('aria-pressed',String(sound))}

/* ---- toast ---- */
let tt=0;
K.toast=t=>{const el=$('toast');el.textContent=t;el.classList.add('on');clearTimeout(tt);tt=setTimeout(()=>el.classList.remove('on'),2600)};

/* ---- dice ---- */
const PIPS={1:[[50,50]],2:[[28,28],[72,72]],3:[[28,28],[50,50],[72,72]],4:[[28,28],[72,28],[28,72],[72,72]],5:[[28,28],[72,28],[50,50],[28,72],[72,72]],6:[[28,24],[72,24],[28,50],[72,50],[28,76],[72,76]]};
K.die=v=>'<svg class="die" viewBox="0 0 100 100" role="img" aria-label="'+K.kd(v)+'"><rect x="4" y="4" width="92" height="92" rx="18" fill="#fff8ec" stroke="#c9b48a" stroke-width="3"/>'+PIPS[v].map(p=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="9.5" fill="'+(v===1?'#ed2024':'#1d2f22')+'"/>').join('')+'</svg>';
/* roll a die shown in el (a .dwrap); calls done(value) */
K.roll=(el,done)=>{const v=1+K.rand(6);let k=0;K.sfx('dice');el.classList.remove('roll');void el.offsetWidth;el.classList.add('roll');
 const t=setInterval(()=>{el.innerHTML=K.die(++k<8?1+K.rand(6):v);if(k>=8){clearInterval(t);done(v)}},60);return()=>clearInterval(t)};

/* ---- who won ---- */
K.winText=(win,ps)=>{
 if(!win.length)return 'وەکهەڤ! کەسی نەبر';
 if(win.length>1)return 'وەکهەڤ: '+win.map(i=>K.nm(ps[i])).join(' و ');
 const p=ps[win[0]],cpus=ps.filter(x=>x.cpu).length,humans=ps.length-cpus;
 if(cpus&&humans===1)return p.cpu?'کۆمپیوتەری بر':'تە بر! پیرۆزە';
 if(p.cpu)return 'کۆمپیوتەری بر';
 return 'سەرکەفتن بۆ '+p.name+'!'};

/* ---- screens ---- */
const CATS=[['act','یاریێن لەز — هەمی پێکڤە دەست ددەن'],['board','یاریێن تەختی و زاری — نۆرە ب نۆرە'],['word','یاریێن کۆمێ و پەیڤان']];
let view='hub',game=null,cfg=null,cur=null,wins=[],banT=0,sn=2,slv=1,sop={},hubN=K.ls.get('hubN',2);
function show(v){view=v;document.body.dataset.v=v;['hub','setup','play'].forEach(x=>{$('v-'+x).hidden=x!==v});window.scrollTo(0,0)}
const fits=(g,n)=>n===4?g.max>=4:n>=g.min&&n<=g.max;
function hub(){
 document.querySelectorAll('#h-n button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.n===hubN)));
 $('hub').innerHTML=CATS.map(([c,t])=>{const gs=K.games.filter(g=>(g.cat||'board')===c&&fits(g,hubN));if(!gs.length)return'';
  return '<h3>'+t+'</h3><div class="hub">'+gs.map(g=>'<button class="gcard" data-id="'+g.id+'" style="--tc:'+(g.tc||'#22563f')+'"><span class="art">'+g.art+'</span><b>'+g.title+'</b><small>'+K.kd(g.min===g.max?g.min:g.min+'–'+g.max)+' کەس'+(g.online?' · ئۆنلاین ژی':'')+'</small></button>').join('')+'</div>'}).join('')}

function setup(g){
 game=g;const sv=K.ls.get('setup.'+g.id,{});
 const want=hubN===4&&g.max>4?Math.max(4,sv.n||4):hubN;
 sn=Math.min(g.max,Math.max(g.min,want));slv=sv.l==null?1:sv.l;sop=Object.assign({},sv.o||{});
 (g.opts||[]).forEach(o=>{if(!o.v.some(v=>v[0]===sop[o.k]))sop[o.k]=o.v[0][0]});
 $('s-title').textContent=g.title;$('s-art').innerHTML=g.art;$('s-rules').textContent=g.rules;$('s-online').hidden=!g.online;
 const N=Math.max(4,g.max),nb=$('s-n');nb.style.setProperty('--k',Math.min(N,4));
 nb.innerHTML=Array.from({length:N},(_,i)=>'<button data-n="'+(i+1)+'">'+K.kd(i+1)+'</button>').join('');
 $('s-opts').innerHTML=(g.opts||[]).map(o=>'<h3>'+o.t+'</h3><div class="seg t" data-k="'+o.k+'" style="--k:'+Math.min(o.v.length,3)+'" role="group" aria-label="'+o.t+'">'+o.v.map(v=>'<button data-v="'+v[0]+'">'+v[1]+'</button>').join('')+'</div>').join('');
 setupUI();show('setup')}
function setupUI(){
 const g=game;
 document.querySelectorAll('#s-n button').forEach(b=>{const n=+b.dataset.n;b.disabled=n<g.min||n>g.max;b.setAttribute('aria-pressed',String(n===sn))});
 $('s-hint').textContent=sn===1?(g.cpu?'تو دگەل کۆمپیوتەری':'ب تنێ یاری بکە'):(g.together?K.kd(sn)+' کەس پێکڤە ل سەر ئێک مۆبایلێ — هەر ئێک دوگمەیەکا خۆ هەیە':g.pass?K.kd(sn)+' کەس، مۆبایل دەست ب دەست دگەڕیت':K.kd(sn)+' کەس ل سەر ئێک مۆبایلێ، نۆرە ب نۆرە');
 const box=$('s-names');box.innerHTML='';
 for(let i=0;i<sn;i++){const row=document.createElement('div');row.className='nrow';row.innerHTML=K.icon(i)+'<input class="inp" maxlength="16" autocomplete="off">';
  const inp=row.lastChild;inp.value=K.names[i];inp.placeholder=i===0&&sn===1?'ناڤێ تە':K.COL[i].n;inp.setAttribute('aria-label','ناڤێ یاریکەرێ '+K.kd(i+1));
  inp.addEventListener('input',()=>{K.names[i]=K.clean(inp.value);K.saveNames()});box.appendChild(row)}
 $('s-lv').hidden=!(g.levels&&sn===1&&g.cpu);
 document.querySelectorAll('#s-lvb button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.l===slv)));
 document.querySelectorAll('#s-opts .seg').forEach(s=>s.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(sop[s.dataset.k]===b.dataset.v))))}

function players(n,g){
 if(K.allCpu&&g.arena)return Array.from({length:Math.max(2,n)},(_,i)=>({name:K.COL[i].n,ci:i,cpu:true}));
 if(n===1&&g.cpu)return[{name:K.names[0]||'تو',ci:0,cpu:false},{name:'کۆمپیوتەر',ci:1,cpu:true}];
 const a=[];for(let i=0;i<n;i++)a.push({name:K.names[i]||(n===1?'تو':K.COL[i].n),ci:i,cpu:false});return a}
function begin(online){
 K.ls.set('setup.'+game.id,{n:sn,l:slv,o:sop});
 cfg={n:sn,level:slv,online:!!online,round:0,opts:Object.assign({},sop),players:online?[]:players(sn,game)};
 wins=new Array(8).fill(0);run()}
function run(){
 stop();hideBan();
 $('g-title').textContent=game.title;$('chips').innerHTML='';$('status').innerHTML='';$('acts-x').innerHTML='';
 const area=$('area');area.innerHTML='';area.className='area a-'+game.id;
 show('play');
 try{cur=game.start(area,cfg,api)||{}}catch(e){cur={};console.error(e)}}
function stop(){if(cur&&cur.destroy){try{cur.destroy()}catch(e){console.error(e)}}cur=null;clearTimeout(banT)}
function again(){hideBan();if(cur&&cur.restart){cur.restart();return}cfg.round++;run()}
function showBan(win,text,ps){$('ban-ic').innerHTML=win.slice(0,4).map(i=>K.icon(ps[i].ci)).join('');$('ban-t').textContent=text;$('ban').hidden=false;$('ban-again').focus()}
function hideBan(){clearTimeout(banT);$('ban').hidden=true}

const api={
 chips(vals,turn,ps){ps=ps||cfg.players;const el=$('chips');
  el.innerHTML=ps.map((p,i)=>'<div class="chip'+(i===turn?' on':'')+'" style="--pc:'+K.COL[p.ci].c+'">'+K.icon(p.ci)+'<span class="nm"></span><b>'+K.kd(vals?vals[i]:wins[i])+'</b></div>').join('');
  ps.forEach((p,i)=>{el.children[i].querySelector('.nm').textContent=p.name})},
 status(t,ci){const el=$('status');el.innerHTML=(ci!=null&&ci>=0?K.icon(ci):'')+'<span></span>';el.lastChild.textContent=t},
 over(win,text,ps){ps=ps||cfg.players;win.forEach(i=>{wins[i]++});K.sfx(win.length?'win':'bad');
  clearTimeout(banT);banT=setTimeout(()=>showBan(win,text||K.winText(win,ps),ps),750)},
 act(label,fn){const b=document.createElement('button');b.className='btn gh';b.textContent=label;b.addEventListener('click',fn);$('acts-x').appendChild(b);return b},
 again:()=>again(),
 home:()=>{stop();hideBan();show('hub')},
 wins:()=>wins
};

K.back=()=>{if(!$('ban').hidden){hideBan();return true}if(view==='play'){stop();show('setup');setupUI();return true}if(view==='setup'){show('hub');return true}return false};
window.chlrBack=K.back;

/* ---- arena: one full-screen canvas where everyone plays at once, a big button for each player ----
   o: {to, round(), tick(dt), draw(ctx), press(i), release(i), buttons:false, drag:true}
   field coordinates: a 100×100 square in the middle (A.F); A.seat[i] is where player i sits */
K.speed=1;
const KEYS={KeyA:0,Space:0,KeyL:1,KeyQ:2,KeyP:3};
K.arena=(cfg,api,o)=>{
 const ps=cfg.players,P=ps.length,noBtn=o.buttons===false;
 const el=document.createElement('div');el.className='ar';
 el.innerHTML='<canvas aria-hidden="true"></canvas><div class="arm" aria-live="polite"></div><div class="arm t" aria-hidden="true"></div><button class="qx" aria-label="زڤڕین">×</button>';
 document.body.appendChild(el);
 const cv=el.firstChild,ctx=cv.getContext('2d'),msg=el.querySelectorAll('.arm');
 let raf=0,last=0,tms=[],dpr=1,ending=false;
 const A={el,cv,ctx,ps,P,down:new Array(P).fill(false),pts:new Array(P).fill(0),W:0,H:0,F:{x:0,y:0,s:100},seat:[],sp:[],btn:[],live:false,dead:false,t:0,touch:new Map(),dpr:1};
 A.nm=i=>K.nm(ps[i]);
 A.later=(f,ms)=>{const t=setTimeout(()=>{if(!A.dead)f()},ms/K.speed);tms.push(t);return t};
 A.say=(t,ms)=>{msg.forEach(m=>{m.textContent=t});if(ms&&t)A.later(()=>{if(msg[0].textContent===t)A.say('')},ms)};
 A.press=i=>{if(A.down[i]||A.dead)return;A.down[i]=true;if(A.btn[i])A.btn[i].classList.add('on');if(o.press)o.press(i)};
 A.release=i=>{if(!A.down[i])return;A.down[i]=false;if(A.btn[i])A.btn[i].classList.remove('on');if(o.release)o.release(i)};
 A.tap=i=>{A.press(i);A.release(i)};
 A.hold=(i,on)=>{on?A.press(i):A.release(i)};
 if(!noBtn)ps.forEach((p,i)=>{const b=document.createElement('button');b.className='ab'+(p.cpu?' cpu':'');b.style.background=K.COL[p.ci].c;b.style.color=K.COL[p.ci].t;
  b.innerHTML='<span></span><b>٠</b>';b.querySelector('span').textContent=A.nm(i);if(p.cpu){b.tabIndex=-1;b.setAttribute('aria-hidden','true')}else b.setAttribute('aria-label','دوگمەیا '+p.name);
  b.addEventListener('pointerdown',e=>{e.preventDefault();K.audio();A.press(i)});
  ['pointerup','pointercancel','pointerleave'].forEach(k=>b.addEventListener(k,()=>A.release(i)));
  b.addEventListener('contextmenu',e=>e.preventDefault());
  el.appendChild(b);A.btn.push(b)});
 el.querySelector('.qx').addEventListener('click',()=>K.back());
 const kdn=e=>{const i=KEYS[e.code];if(i==null||i>=P||ps[i].cpu)return;e.preventDefault();if(!e.repeat)A.press(i)},
  kup=e=>{const i=KEYS[e.code];if(i==null||i>=P||ps[i].cpu)return;A.release(i)};
 if(!noBtn){addEventListener('keydown',kdn);addEventListener('keyup',kup)}
 const toF=e=>({x:(e.clientX-A.F.x)/A.F.s*100,y:(e.clientY-A.F.y)/A.F.s*100});
 const pd=e=>{if(e.target!==cv)return;e.preventDefault();K.audio();A.touch.set(e.pointerId,toF(e));try{cv.setPointerCapture(e.pointerId)}catch(x){}},
  pm=e=>{if(A.touch.has(e.pointerId))A.touch.set(e.pointerId,toF(e))},pu=e=>{A.touch.delete(e.pointerId)};
 if(o.drag){cv.addEventListener('pointerdown',pd);cv.addEventListener('pointermove',pm);['pointerup','pointercancel'].forEach(k=>cv.addEventListener(k,pu))}
 const ANG=[3*Math.PI/4,-Math.PI/4,-3*Math.PI/4,Math.PI/4];
 function lay(){
  const W=innerWidth,H=innerHeight;dpr=A.dpr=Math.min(2,window.devicePixelRatio||1);A.W=W;A.H=H;cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);
  const port=H>=W,bs=noBtn?0:Math.round(Math.max(72,Math.min(118,Math.min(W,H)*.24))),m=bs/2+10,two=P<=2&&port;
  let s=noBtn?Math.min(W,H)-16:port?Math.min(W-12,H-2*(bs+14)):Math.min(H-12,W-2*(bs+14));
  s=Math.max(140,s);A.F={x:(W-s)/2,y:(H-s)/2,s};
  const pos=two?[[W/2,H-m,0],[W/2,m,1]]:[[m,H-m,0],[W-m,m,1],[m,m,1],[W-m,H-m,0]];
  A.sp=[];A.seat=[];
  for(let i=0;i<P;i++){const q=P===1?[W/2,H-m,0]:pos[i],x=q[0],y=q[1],f=!!q[2];A.sp.push({x,y,flip:f});
   A.seat.push({x:(x-A.F.x)/s*100,y:(y-A.F.y)/s*100,flip:f,a:P===1||two?(i?-Math.PI/2:Math.PI/2):ANG[i]});
   const b=A.btn[i];if(b){b.style.left=x+'px';b.style.top=y+'px';b.style.width=b.style.height=bs+'px';b.classList.toggle('flip',f)}}
  const fl=noBtn?P>1:A.seat.some(q=>q.flip);msg[1].hidden=!fl;el.classList.toggle('two',fl)}
 lay();
 const rs=()=>{lay();if(o.resize)o.resize()};addEventListener('resize',rs);
 function frame(now){if(A.dead)return;raf=requestAnimationFrame(frame);
  const dt=Math.min(.05,Math.max(0,(now-(last||now))/1000))*K.speed;last=now;
  if(A.live){A.t+=dt;try{if(o.tick)o.tick(dt)}catch(e){console.error(e);A.live=false}}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,A.W,A.H);
  try{if(o.draw)o.draw(ctx,dt)}catch(e){console.error(e);A.dead=true}}
 raf=requestAnimationFrame(frame);
 /* drawing helpers: fx() = draw in field units, px() = draw in screen pixels */
 A.fx=()=>{const k=A.F.s/100*dpr;ctx.setTransform(k,0,0,k,A.F.x*dpr,A.F.y*dpr)};
 A.px=()=>ctx.setTransform(dpr,0,0,dpr,0,0);
 A.text=(t,x,y,size,col,rot,w)=>{ctx.save();ctx.translate(x,y);if(rot)ctx.rotate(rot);ctx.font=(w||900)+' '+size+'px Kufi,"Noto Kufi Arabic",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle=col||'#fff';ctx.fillText(t,0,0);ctx.restore()};
 A.disc=(x,y,r,ci,ring)=>{ctx.beginPath();ctx.arc(x,y,r,0,7);ctx.fillStyle=K.COL[ci].c;ctx.fill();ctx.lineWidth=r*.22;ctx.strokeStyle=ring||'#fff8ec';ctx.stroke()};
 /* rounds */
 A.score=vals=>{(vals||A.pts).forEach((v,i)=>{const b=A.btn[i];if(b)b.lastChild.textContent=K.kd(v)});api.chips(vals||A.pts,-1)};
 A.go=cb=>{A.live=false;for(let i=0;i<P;i++)A.release(i);let k=o.fast?0:3;
  const step=()=>{if(k>0){A.say(K.kd(k));K.sfx('tap',3-k);k--;A.later(step,650)}else{if(!o.fast){A.say('دەست پێ!',800);K.sfx('go')}A.live=true;if(cb)cb()}};step()};
 A.point=(win,text)=>{if(ending)return;ending=true;A.live=false;
  win.forEach(i=>A.pts[i]++);A.score();
  A.say(text||(win.length?'خال بۆ '+win.map(A.nm).join(' و '):'کەسی نەبر'));K.sfx(win.length?'good':'bad');
  A.later(()=>{ending=false;const mx=Math.max(...A.pts);
   if(mx>=(o.to||3)){A.say('');const w=A.pts.map((v,i)=>v===mx?i:-1).filter(i=>i>=0);api.over(w,o.team&&w.length>1?'سەرکەفتن بۆ '+w.map(A.nm).join(' و ')+'!':undefined)}
   else{A.say('');if(o.round)o.round();A.go()}},1800)};
 A.end=(win,text)=>{if(ending)return;ending=true;A.live=false;A.later(()=>api.over(win,text),500)};
 A.destroy=()=>{A.dead=true;cancelAnimationFrame(raf);tms.forEach(clearTimeout);removeEventListener('resize',rs);removeEventListener('keydown',kdn);removeEventListener('keyup',kup);el.remove()};
 return A};
/* small maths helpers for arena games */
K.ang=a=>{a%=2*Math.PI;if(a>Math.PI)a-=2*Math.PI;if(a<-Math.PI)a+=2*Math.PI;return a};
K.gauss=()=>{let u=0,v=0;while(!u)u=Math.random();while(!v)v=Math.random();return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v)};

K.boot=()=>{
 $('rays').setAttribute('d',K.star(50,50,39,24,21));
 document.querySelectorAll('.starp').forEach(p=>p.setAttribute('d',K.star(50,53,31,13,5)));
 document.querySelectorAll('.mstarp').forEach(p=>p.setAttribute('d',K.star(50,54,44,19,5)));
 $('h-cnt').textContent=K.kd(K.games.length);
 hub();sndUI();
 $('hub').addEventListener('click',e=>{const b=e.target.closest('.gcard');if(b)setup(K.games.find(g=>g.id===b.dataset.id))});
 $('h-n').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;hubN=+b.dataset.n;K.ls.set('hubN',hubN);hub()});
 $('s-n').addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.disabled)return;sn=+b.dataset.n;setupUI()});
 $('s-lvb').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;slv=+b.dataset.l;setupUI()});
 $('s-opts').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;sop[b.parentNode.dataset.k]=b.dataset.v;setupUI()});
 $('s-go').addEventListener('click',()=>begin(false));
 $('s-online').addEventListener('click',()=>begin(true));
 $('s-back').addEventListener('click',()=>show('hub'));
 $('p-back').addEventListener('click',()=>{stop();show('setup');setupUI()});
 $('again').addEventListener('click',again);
 $('ban-again').addEventListener('click',again);
 $('ban-home').addEventListener('click',api.home);
 $('ban').addEventListener('click',e=>{if(e.target.id==='ban')hideBan()});
 $('snd').addEventListener('click',()=>{sound=!sound;K.ls.set('sound',sound);sndUI()});
 document.addEventListener('pointerdown',K.audio,{capture:true});
 document.addEventListener('keydown',e=>{if(e.key==='Escape')K.back()});
 show('hub');
 if(K.getRoom)K.getRoom()};
}
