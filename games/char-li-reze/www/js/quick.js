/* زوو بکە! — reaction game: everyone at once on one phone, 1–4 players */
{
const K=KG,TO=5,SOLO=5;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#2c6a4e"/>'+
 '<rect x="8" y="8" width="44" height="26" rx="7" fill="#ed2024"/><rect x="108" y="8" width="44" height="26" rx="7" fill="#febd11"/><rect x="8" y="66" width="44" height="26" rx="7" fill="#3fbf62"/><rect x="108" y="66" width="44" height="26" rx="7" fill="#3a8dde"/>'+
 '<use href="#sun" x="56" y="26" width="48" height="48"/></svg>';
const POS={
 1:[{l:'10%',r:'10%',b:'5%',h:'26%'}],
 2:[{l:'4%',r:'4%',b:'3%',h:'27%'},{l:'4%',r:'4%',t:'3%',h:'27%',f:1}],
 3:[{l:'3%',w:'45.5%',b:'3%',h:'27%'},{r:'3%',w:'45.5%',b:'3%',h:'27%'},{l:'4%',r:'4%',t:'3%',h:'27%',f:1}],
 4:[{l:'3%',w:'45.5%',b:'3%',h:'27%'},{r:'3%',w:'45.5%',b:'3%',h:'27%'},{l:'3%',w:'45.5%',t:'3%',h:'27%',f:1},{r:'3%',w:'45.5%',t:'3%',h:'27%',f:1}]};

K.games.push({id:'quick',cat:'act',tc:'#e0763a',title:'زوو بکە!',min:1,max:4,cpu:false,together:true,art:ART,
 rules:'هەر یاریکەرەک دوگمەیەکا ڕەنگی ل لایەکێ مۆبایلێ هەیە. دەمێ ڕۆژ ل ناڤەڕاستێ دیار بوو، یێ پێشی دەست ل دوگمەیا خۆ بدەت خالەکێ دبەت. ئەگەر تو بەری ڕۆژێ دەست بدەی، ڤێ گەڕێ دەردکەڤی. یێ پێشی بگەهیتە ٥ خالان دبەت. ب تنێ: پێنج جاران دەست بدە و دەمێ خۆ ببینە.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,flip=POS[P].some(p=>p.f);
  let pts=new Array(P).fill(0),times=[],phase='gap',t0=0,out=new Set(),dead=false,tms=[];
  const later=(f,ms)=>{const t=setTimeout(()=>{if(!dead)f()},ms);tms.push(t)};
  const el=document.createElement('div');el.className='qk';
  el.innerHTML='<div class="qs"><svg viewBox="0 0 100 100" aria-hidden="true"><use href="#sun"/></svg></div><div class="qmsg" aria-live="polite"></div>'+(flip?'<div class="qmsg t" aria-hidden="true"></div>':'')+
   POS[P].map((p,i)=>'<button class="qb'+(p.f?' flip':'')+'" data-i="'+i+'" style="background:'+K.COL[ps[i].ci].c+';'+(p.l?'left:'+p.l+';':'')+(p.r?'right:'+p.r+';':'')+(p.t?'top:'+p.t+';':'')+(p.b?'bottom:'+p.b+';':'')+(p.w?'width:'+p.w+';':'')+'height:'+p.h+'"><span></span><b></b></button>').join('')+
   '<button class="qx" aria-label="زڤڕین">×</button>';
  document.body.appendChild(el);
  const bs=Array.from(el.querySelectorAll('.qb')),sig=el.querySelector('.qs'),msgs=Array.from(el.querySelectorAll('.qmsg'));
  bs.forEach((b,i)=>{b.querySelector('span').textContent=P===1?(ps[0].name==='تو'?'دەست بدە':ps[0].name):ps[i].name;if(ps[i].ci===0||ps[i].ci===3)b.style.color='#fff';
   b.addEventListener('pointerdown',e=>{e.preventDefault();tap(i)})});
  el.querySelector('.qx').addEventListener('click',()=>K.back());
  const say=t=>msgs.forEach(m=>{m.textContent=t});
  const sec=ms=>K.kd((ms/1000).toFixed(2))+' چرکە';
  function score(){bs.forEach((b,i)=>{b.querySelector('b').textContent=P===1?K.kd(times.length)+'/'+K.kd(SOLO):K.kd(pts[i])});
   api.chips(P===1?[times.length]:pts,-1)}
  function round(){
   phase='wait';out=new Set();bs.forEach(b=>b.classList.remove('out','hit'));sig.classList.remove('go');say('ئامادە بە…');
   later(()=>{phase='go';t0=performance.now();sig.classList.add('go');K.sfx('go');say('نوکە!')},1400+Math.random()*3200)}
  function tap(i){
   if(dead)return;K.audio();
   if(phase==='wait'){
    if(out.has(i))return;out.add(i);bs[i].classList.add('out');K.sfx('bad');
    if(P===1){phase='gap';tms.forEach(clearTimeout);say('زوو بوو! دیسا');later(round,1100);return}
    say(ps[i].name+' زوو بوو!');
    if(out.size===P){phase='gap';tms.forEach(clearTimeout);later(round,1100)}
    return}
   if(phase!=='go'||out.has(i))return;
   phase='gap';const ms=performance.now()-t0;bs[i].classList.add('hit');K.sfx('good');
   if(P===1){times.push(ms);score();say('دەمێ تە: '+sec(ms));
    if(times.length>=SOLO){const avg=times.reduce((a,b)=>a+b,0)/times.length,best=K.ls.get('quick.best',0),rec=!best||avg<best;if(rec)K.ls.set('quick.best',Math.round(avg));
     later(()=>api.over([0],'ناڤنجی: '+sec(avg)+(rec&&best?' — ڕێکۆردەکێ نوو!':best?' · باشترین: '+sec(best):'')),600);return}
    later(round,1300);return}
   pts[i]++;score();say(ps[i].name+' پێشی بوو!');
   if(pts[i]>=TO){later(()=>api.over([i]),500);return}
   later(round,1400)}
  score();api.status(P===1?'دەمێ ڕۆژ دیار بوو، دەست بدە':'دەمێ ڕۆژ دیار بوو، یێ پێشی دەست بدەت دبەت',-1);
  say('ئامادە بە…');later(round,900);
  return{destroy(){dead=true;tms.forEach(clearTimeout);el.remove()}}}});
}
