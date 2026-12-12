/* بەر، کاغەز، مەقەس — everyone picks at once on one phone; 1–4 players */
{
const K=KG,CH=[['✊','بەر'],['✋','کاغەز'],['✌️','مەقەس']];/* 0 beats 2, 1 beats 0, 2 beats 1 */
const beats=(a,b)=>(a===0&&b===2)||(a===1&&b===0)||(a===2&&b===1);
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#ea7a1f"/><circle cx="40" cy="50" r="26" fill="#fff8ec"/><circle cx="120" cy="50" r="26" fill="#fff8ec"/><text x="40" y="61" text-anchor="middle" font-size="30">✊</text><text x="120" y="61" text-anchor="middle" font-size="30">✌️</text><text x="80" y="58" text-anchor="middle" font-size="18" font-weight="900" font-family="Kufi,sans-serif" fill="#fff">!</text></svg>';
K.games.push({id:'rps',cat:'act',tc:'#ea7a1f',title:'بەر، کاغەز، مەقەس',min:1,max:4,cpu:true,together:true,arena:true,art:ART,
 rules:'هەر ئێک ب نهێنی ئێک ژ سێیان هەلدبژێریت: بەر مەقەسێ دشکێنیت، مەقەس کاغەزێ دبڕیت، کاغەز بەری دپێچیت. ب ٣ و ٤ کەسان: ئەگەر ب تنێ دوو جۆر هاتن، یێن جۆرێ ب هێز خالەکێ دبەن. یێ پێشی بگەهیتە ٣ خالان دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:3,round,tick,draw,buttons:false,fast:true}),P=A.P;
  const two=P<=2,POS=two?['b','t']:['bl','tr','tl','br'];
  const gs=A.ps.map((p,i)=>{const g=document.createElement('div');g.className='rg '+POS[i]+(A.ps[i].cpu?' cpu':'');g.style.setProperty('--pc',K.COL[p.ci].c);
   g.innerHTML='<span class="rn"></span><div>'+CH.map((c,k)=>'<button data-k="'+k+'" aria-label="'+c[1]+'"><i>'+c[0]+'</i><small>'+c[1]+'</small></button>').join('')+'</div>';
   g.querySelector('.rn').textContent=A.nm(i);
   g.addEventListener('click',e=>{const b=e.target.closest('button');if(b&&!A.ps[i].cpu)pick(i,+b.dataset.k)});
   A.el.appendChild(g);return g});
  let ch=[],cpuT=[],shown=0,rt=0;
  function round(){ch=A.ps.map(()=>null);shown=0;cpuT=A.ps.map(()=>.4+Math.random()*1.2);gs.forEach(g=>{g.classList.remove('done');g.querySelectorAll('button').forEach(b=>{b.disabled=false;b.classList.remove('sel')})});A.say('هەلبژێرە!')}
  function pick(i,k){if(!A.live||ch[i]!=null||shown)return;ch[i]=k;K.sfx('tap',i);gs[i].classList.add('done');gs[i].querySelectorAll('button').forEach(b=>{b.disabled=true;b.classList.toggle('sel',+b.dataset.k===k&&!A.ps[i].cpu)});
   if(ch.every(v=>v!=null)){shown=1;rt=0;A.say('')}}
  function tick(dt){
   A.ps.forEach((p,i)=>{if(p.cpu&&ch[i]==null){cpuT[i]-=dt;if(cpuT[i]<=0)pick(i,K.rand(3))}});
   if(shown===1){rt+=dt;if(rt>.7){shown=2;
    let win=[];const kinds=[...new Set(ch)];
    if(kinds.length===2){const w=beats(kinds[0],kinds[1])?kinds[0]:kinds[1];win=ch.map((v,i)=>v===w?i:-1).filter(i=>i>=0)}
    A.point(win,win.length?'خال بۆ '+win.map(A.nm).join(' و '):'وەکهەڤ!')}}}
  function draw(c){
   A.fx();
   c.fillStyle='#ea7a1f';c.fillRect(-300,-300,700,700);
   c.fillStyle='rgba(255,255,255,.1)';for(let k=0;k<8;k++){c.save();c.translate(50,50);c.rotate(k*Math.PI/4+A.t*.1);c.beginPath();c.moveTo(0,0);c.lineTo(-14,-80);c.lineTo(14,-80);c.fill();c.restore()}
   c.fillStyle='#fff8ec';c.beginPath();c.arc(50,50,30,0,7);c.fill();
   if(!shown){A.text('؟',50,50,22,'#ea7a1f');return}
   A.ps.forEach((p,i)=>{const a=two?(i?-Math.PI/2:Math.PI/2):[3*Math.PI/4,-Math.PI/4,-3*Math.PI/4,Math.PI/4][i],x=50+Math.cos(a)*15,y=50+Math.sin(a)*15;
    const sc=Math.min(1,rt/.25);c.save();c.translate(x,y);if(A.seat[i].flip||(!two&&(i===1||i===2)))c.rotate(Math.PI);c.scale(sc,sc);
    c.fillStyle=K.COL[p.ci].c;c.beginPath();c.arc(0,0,10,0,7);c.fill();
    c.font='12px sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(CH[ch[i]][0],0,1);c.restore()})}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
