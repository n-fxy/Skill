/* مالا یاریان — shared code: players, screens, chips, banner, dice, sound */
window.KG={games:[]};
{
const K=KG,$=id=>document.getElementById(id);
K.$=$;
const DIG='٠١٢٣٤٥٦٧٨٩';
K.kd=s=>String(s).replace(/[0-9]/g,d=>DIG[d]).replace(/\./g,'٫');
K.latin=s=>String(s).replace(/[٠-٩]/g,d=>d.charCodeAt(0)-0x660).replace(/[۰-۹]/g,d=>d.charCodeAt(0)-0x6F0);
K.clean=s=>String(s==null?'':s).replace(/[\u0000-\u001f\u007f​-‏‪-‮⁦-⁩]/g,'').trim().slice(0,16);
K.ls={get(k,d){try{const v=localStorage.getItem('kg.'+k);return v==null?d:JSON.parse(v)}catch(e){return d}},set(k,v){try{localStorage.setItem('kg.'+k,JSON.stringify(v))}catch(e){}}};
K.COL=[{c:'#ed2024',s:'pom',n:'سۆر'},{c:'#febd11',s:'sun',n:'زەر'},{c:'#3fbf62',s:'leaf',n:'کەسک'},{c:'#3a8dde',s:'star',n:'شین'}];
K.icon=(ci,cls)=>'<svg class="'+(cls||'ic')+'" aria-hidden="true" viewBox="0 0 100 100"><use href="#'+K.COL[ci].s+'"/></svg>';
K.rand=n=>Math.floor(Math.random()*n);
K.pick=a=>a[K.rand(a.length)];
K.shuffle=a=>{for(let i=a.length-1;i>0;i--){const j=K.rand(i+1),t=a[i];a[i]=a[j];a[j]=t}return a};
K.star=(cx,cy,ro,ri,n)=>{let d='';for(let k=0;k<2*n;k++){const a=k*Math.PI/n-Math.PI/2,r=k%2?ri:ro;d+=(k?'L':'M')+(cx+r*Math.cos(a)).toFixed(1)+' '+(cy+r*Math.sin(a)).toFixed(1)}return d+'Z'};
K.IN_CLAUDE=!!(window.claude&&window.claude.use);
K.APP=window.ChlrApp&&typeof window.ChlrApp.share==='function'?window.ChlrApp:null;
K.names=K.ls.get('names',['','','','']);
if(!Array.isArray(K.names)||K.names.length<4)K.names=['','','',''];
K.names=K.names.map(K.clean);
K.saveNames=()=>K.ls.set('names',K.names);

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
 if(win.length>1)return 'وەکهەڤ: '+win.map(i=>ps[i].name).join(' و ');
 const p=ps[win[0]],vsCpu=ps.some(x=>x.cpu);
 if(vsCpu)return p.cpu?'کۆمپیوتەری بر':'تە بر! پیرۆزە';
 return 'سەرکەفتن بۆ '+p.name+'!'};

/* ---- screens ---- */
let view='hub',game=null,cfg=null,cur=null,wins=[0,0,0,0],banT=0,sn=2,slv=1;
function show(v){view=v;document.body.dataset.v=v;['hub','setup','play'].forEach(x=>{$('v-'+x).hidden=x!==v});window.scrollTo(0,0)}

function hub(){
 $('hub').innerHTML=K.games.map((g,i)=>'<button class="gcard" data-i="'+i+'"><span class="art">'+g.art+'</span><b>'+g.title+'</b><small>'+K.kd(g.min===g.max?g.min:g.min+'–'+g.max)+' یاریکەر'+(g.online?' · ئۆنلاین ژی':'')+'</small></button>').join('')}

function setup(g){
 game=g;const sv=K.ls.get('setup.'+g.id,{});
 sn=Math.min(g.max,Math.max(g.min,sv.n||Math.min(2,g.max)));slv=sv.l==null?1:sv.l;
 $('s-title').textContent=g.title;$('s-art').innerHTML=g.art;$('s-rules').textContent=g.rules;$('s-online').hidden=!g.online;
 setupUI();show('setup')}
function setupUI(){
 const g=game;
 document.querySelectorAll('#s-n button').forEach(b=>{const n=+b.dataset.n;b.disabled=n<g.min||n>g.max;b.setAttribute('aria-pressed',String(n===sn))});
 $('s-hint').textContent=sn===1?(g.cpu?'تو دگەل کۆمپیوتەری':'ب تنێ یاری بکە'):(g.together?K.kd(sn)+' کەس پێکڤە ل سەر ئێک مۆبایلێ':K.kd(sn)+' کەس ل سەر ئێک مۆبایلێ، نۆرە ب نۆرە');
 const box=$('s-names');box.innerHTML='';
 for(let i=0;i<sn;i++){const row=document.createElement('div');row.className='nrow';row.innerHTML=K.icon(i)+'<input class="inp" maxlength="16" autocomplete="off">';
  const inp=row.lastChild;inp.value=K.names[i];inp.placeholder=i===0&&sn===1?'ناڤێ تە':K.COL[i].n;inp.setAttribute('aria-label','ناڤێ یاریکەرێ '+K.kd(i+1));
  inp.addEventListener('input',()=>{K.names[i]=K.clean(inp.value);K.saveNames()});box.appendChild(row)}
 $('s-lv').hidden=!(g.levels&&sn===1&&g.cpu);
 document.querySelectorAll('#s-lvb button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.l===slv)))}

function players(n,g){
 if(n===1&&g.cpu)return[{name:K.names[0]||'تو',ci:0,cpu:false},{name:'کۆمپیوتەر',ci:1,cpu:true}];
 const a=[];for(let i=0;i<n;i++)a.push({name:K.names[i]||(n===1?'تو':K.COL[i].n),ci:i,cpu:false});return a}
function begin(online){
 K.ls.set('setup.'+game.id,{n:sn,l:slv});
 cfg={n:sn,level:slv,online:!!online,round:0,players:online?[]:players(sn,game)};
 wins=[0,0,0,0];run()}
function run(){
 stop();hideBan();
 $('g-title').textContent=game.title;$('chips').innerHTML='';$('status').innerHTML='';$('acts-x').innerHTML='';
 const area=$('area');area.innerHTML='';area.className='area a-'+game.id;
 show('play');
 try{cur=game.start(area,cfg,api)||{}}catch(e){cur={};console.error(e)}}
function stop(){if(cur&&cur.destroy){try{cur.destroy()}catch(e){}}cur=null;clearTimeout(banT)}
function again(){hideBan();if(cur&&cur.restart){cur.restart();return}cfg.round++;run()}
function showBan(win,text,ps){$('ban-ic').innerHTML=win.map(i=>K.icon(ps[i].ci)).join('');$('ban-t').textContent=text;$('ban').hidden=false;$('ban-again').focus()}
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

K.boot=()=>{
 $('rays').setAttribute('d',K.star(50,50,39,24,21));
 document.querySelectorAll('.starp').forEach(p=>p.setAttribute('d',K.star(50,53,31,13,5)));
 document.querySelectorAll('.mstarp').forEach(p=>p.setAttribute('d',K.star(50,54,44,19,5)));
 hub();sndUI();
 $('hub').addEventListener('click',e=>{const b=e.target.closest('.gcard');if(b)setup(K.games[+b.dataset.i])});
 $('s-n').addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.disabled)return;sn=+b.dataset.n;setupUI()});
 $('s-lvb').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;slv=+b.dataset.l;setupUI()});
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
