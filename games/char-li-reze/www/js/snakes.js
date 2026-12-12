/* پەیژە و مار — snakes and ladders for 1–4 players */
{
const K=KG;
const LAD={4:25,13:46,33:49,42:63,50:69,62:81,74:92},SNK={27:5,40:3,43:18,54:31,66:45,76:58,89:53,99:41};
const XY=k=>{const row=Math.floor((k-1)/10),i=(k-1)%10,col=row%2===0?i:9-i;return[col*10+5,(9-row)*10+5]};
const OFF=[[-2.3,-2.3],[2.3,-2.3],[-2.3,2.3],[2.3,2.3]],SCOL=['#2e9b4a','#c2452d','#7b3fa0','#d08a12'];
function ladder(a,b,w){const[x1,y1]=XY(a),[x2,y2]=XY(b),dx=x2-x1,dy=y2-y1,l=Math.hypot(dx,dy),px=-dy/l*1.9,py=dx/l*1.9;
 let s='<g stroke="#8a5a2b" stroke-linecap="round"><line x1="'+(x1+px)+'" y1="'+(y1+py)+'" x2="'+(x2+px)+'" y2="'+(y2+py)+'" stroke-width="'+w+'"/><line x1="'+(x1-px)+'" y1="'+(y1-py)+'" x2="'+(x2-px)+'" y2="'+(y2-py)+'" stroke-width="'+w+'"/>';
 for(let t=2.5;t<l-1;t+=3.6){const x=x1+dx*t/l,y=y1+dy*t/l;s+='<line x1="'+(x+px).toFixed(2)+'" y1="'+(y+py).toFixed(2)+'" x2="'+(x-px).toFixed(2)+'" y2="'+(y-py).toFixed(2)+'" stroke-width="'+(w*.8)+'"/>'}
 return s+'</g>'}
function snake(h,t,k){const[x1,y1]=XY(h),[x2,y2]=XY(t),dx=x2-x1,dy=y2-y1,l=Math.hypot(dx,dy),px=-dy/l*7,py=dx/l*7,c=SCOL[k%4];
 const d='M'+x1+' '+y1+'C'+(x1+dx*.33+px).toFixed(1)+' '+(y1+dy*.33+py).toFixed(1)+' '+(x1+dx*.66-px).toFixed(1)+' '+(y1+dy*.66-py).toFixed(1)+' '+x2+' '+y2;
 return'<path d="'+d+'" stroke="#1d2f22" stroke-width="3.3" fill="none" stroke-linecap="round" opacity=".55"/><path d="'+d+'" stroke="'+c+'" stroke-width="2.3" fill="none" stroke-linecap="round"/><path d="'+d+'" stroke="#fff8ec" stroke-width=".5" stroke-dasharray="1 2" fill="none"/><circle cx="'+x1+'" cy="'+y1+'" r="2.6" fill="'+c+'" stroke="#1d2f22" stroke-width=".5"/><circle cx="'+(x1-.9)+'" cy="'+(y1-.6)+'" r=".55" fill="#fff"/><circle cx="'+(x1+.9)+'" cy="'+(y1-.6)+'" r=".55" fill="#fff"/>'}
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#f7e7c1"/>'+
 Array.from({length:32},(_,i)=>(i%8+Math.floor(i/8))%2?'<rect x="'+(i%8)*20+'" y="'+Math.floor(i/8)*25+'" width="20" height="25" fill="#d9e8bd"/>':'').join('')+
 '<g stroke="#8a5a2b" stroke-width="3" stroke-linecap="round"><path d="M30 92 62 10M44 96 76 14M34 80H48M39 66H53M44 52H58M50 38H64M55 24H69"/></g>'+
 '<path d="M128 16C96 34 150 56 112 86" stroke="#1d2f22" stroke-width="10" fill="none" stroke-linecap="round" opacity=".5"/><path d="M128 16C96 34 150 56 112 86" stroke="#2e9b4a" stroke-width="7" fill="none" stroke-linecap="round"/><circle cx="128" cy="16" r="7" fill="#2e9b4a"/><circle cx="125" cy="14" r="1.6" fill="#fff"/><circle cx="131" cy="14" r="1.6" fill="#fff"/>'+
 '<use href="#pom" x="84" y="60" width="18" height="18"/><use href="#sun" x="98" y="70" width="18" height="18"/></svg>';

K.games.push({id:'snakes',cat:'board',tc:'#b7791f',title:'پەیژە و مار',min:1,max:4,cpu:true,art:ART,
 rules:'زارێ بهاڤێژە و دانکا خۆ ب ئەوقاس خانان ببە پێش. پەیژە تە دبەتە سەر، مار تە دئینیتە خوار. ئەگەر ٦ هات، جارەکا دی بهاڤێژە. یێ پێشی ب دروستی بگەهیتە ١٠٠ دبەت؛ ئەگەر زار پتر بوو، دزڤڕیتە پاش.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,vsCpu=ps.some(p=>p.cpu);
  let pos=new Array(P).fill(0),turn=cfg.round%P,busy=false,dead=false,over=false,tms=[],stopRoll=null;
  const later=(f,ms)=>{const t=setTimeout(()=>{if(!dead)f()},ms);tms.push(t)};
  let cells='';for(let dr=0;dr<10;dr++){const row=9-dr;for(let c=0;c<10;c++){const k=row*10+(row%2===0?c:9-c)+1;cells+='<div class="'+(k===100?'end':(row+c)%2?'k':'')+'">'+K.kd(k)+'</div>'}}
  let ov='';Object.keys(LAD).forEach(a=>{ov+=ladder(+a,LAD[a],.9)});Object.keys(SNK).forEach((h,k)=>{ov+=snake(+h,SNK[h],k)});
  area.innerHTML='<div class="snk"><div class="cells">'+cells+'</div><svg class="ov" viewBox="0 0 100 100" preserveAspectRatio="none">'+ov+'</svg>'+
   ps.map((p,i)=>'<div class="tok" id="tk'+i+'" hidden>'+K.icon(p.ci,'')+'</div>').join('')+'</div>'+
   '<div class="start" id="snk-st"></div><div class="dice"><div class="dwrap" id="snk-d">'+K.die(6)+'</div><button class="btn big" id="snk-r">زارێ بهاڤێژە</button></div>';
  const btn=document.getElementById('snk-r'),dw=document.getElementById('snk-d');
  btn.addEventListener('click',()=>{if(!ps[turn].cpu)roll()});

  function place(i,slide){const t=document.getElementById('tk'+i);if(!t)return;
   if(pos[i]===0){t.hidden=true;return}t.hidden=false;const[x,y]=XY(pos[i]),o=OFF[ps[i].ci];
   t.classList.toggle('slide',!!slide);t.style.left=(x+o[0])+'%';t.style.top=(y+o[1])+'%'}
  function startStrip(){const at=ps.map((p,i)=>pos[i]===0?K.icon(p.ci):'').join('');document.getElementById('snk-st').innerHTML=at?'<span>دەستپێک:</span>'+at:''}
  function status(){
   api.chips(pos,over?-1:turn);
   if(over)return;
   const p=ps[turn];
   api.status(vsCpu?(p.cpu?'کۆمپیوتەر زارێ دهاڤێژیت…':'نۆرا تەیە — زارێ بهاڤێژە'):'نۆرا '+p.name,p.ci);
   btn.disabled=busy||p.cpu;btn.style.background=K.COL[p.ci].c;btn.style.color=p.ci===3||p.ci===0?'#fff':'#2a1c00';
   ps.forEach((_,i)=>{const t=document.getElementById('tk'+i);if(t)t.classList.toggle('now',i===turn)})}
  function roll(){if(busy||dead||over)return;busy=true;btn.disabled=true;stopRoll=K.roll(dw,move)}
  function move(v){
   const i=turn,seq=[];let t=pos[i],dir=1;
   for(let k=0;k<v;k++){if(t===100)dir=-1;t+=dir;seq.push(t)} // past 100 bounces back
   let k=0;
   const step=()=>{pos[i]=seq[k++];place(i);startStrip();K.sfx('tap',ps[i].ci);
    if(k<seq.length)return later(step,170);
    later(()=>jump(i,v),220)};
   later(step,120)}
  function jump(i,v){
   const at=pos[i],to=LAD[at]||SNK[at];
   if(to){const up=to>at;pos[i]=to;place(i,true);K.sfx(up?'up':'down');
    K.toast((up?'پەیژە! ':'مار! ')+ps[i].name+(up?' چوو سەر بۆ ':' هاتە خوار بۆ ')+K.kd(to));
    later(()=>{place(i);finish(i,v)},780);return}
   finish(i,v)}
  function finish(i,v){
   if(pos[i]===100){over=true;busy=false;btn.disabled=true;status();api.status(K.winText([i],ps),ps[i].ci);api.over([i]);return}
   if(v===6)K.toast('شەش! '+ps[i].name+' جارەکا دی دهاڤێژیت');else turn=(turn+1)%P;
   busy=false;status();
   if(ps[turn].cpu)later(roll,850)}
  ps.forEach((_,i)=>place(i));startStrip();status();
  if(ps[turn].cpu)later(roll,900);
  return{destroy(){dead=true;tms.forEach(clearTimeout);if(stopRoll)stopRoll()}}}});
}
