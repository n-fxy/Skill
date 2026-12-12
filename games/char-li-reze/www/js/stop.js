/* ڕاوەستینە! — stop the hidden clock at exactly 10 seconds; 1–4 players */
{
const K=KG,GOAL=10,SHOW=3;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#6b4423"/><circle cx="80" cy="54" r="36" fill="#fff8ec" stroke="#febd11" stroke-width="6"/><rect x="72" y="8" width="16" height="9" rx="3" fill="#febd11"/><path d="M80 54V30" stroke="#ed2024" stroke-width="5" stroke-linecap="round"/><circle cx="80" cy="54" r="4" fill="#1d2f22"/>'+
 '<g fill="#1d2f22"><circle cx="80" cy="24" r="2"/><circle cx="110" cy="54" r="2"/><circle cx="80" cy="84" r="2"/><circle cx="50" cy="54" r="2"/></g><text x="80" y="74" text-anchor="middle" font-size="13" font-weight="900" font-family="Kufi,sans-serif" fill="#2c6a4e">١٠٫٠٠</text></svg>';
K.games.push({id:'stop',cat:'act',tc:'#8d5a2b',title:'ڕاوەستینە!',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'دەمژمێر دەست پێ دکەت. پشتی '+K.kd(SHOW)+' چرکەیان ژمارە ڤەدشێرن! هەر ئێک ل دەمێ ب ڕاستی '+K.kd(GOAL)+' چرکە بوون دوگمەیا خۆ بدەت. یێ ژ هەمیان نێزیکتر خالەکێ دبەت؛ یێ پێشی بگەهیتە ٣ خالان دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:3,round,tick,draw,press}),P=A.P;
  const SD=[.7,.35,.15][cfg.level==null?1:cfg.level];
  let t=0,at=[],plan=[],shown=false;
  const f2=v=>K.kd(v.toFixed(2));
  function round(){t=0;shown=false;at=A.ps.map(()=>null);plan=A.ps.map(()=>GOAL+K.gauss()*SD);A.btn.forEach(b=>b.classList.remove('done'))}
  function press(i){if(!A.live||t<.4||at[i]!=null)return;at[i]=t;if(A.btn[i])A.btn[i].classList.add('done');K.sfx('tap',i)}
  function tick(dt){t+=dt;
   A.ps.forEach((p,i)=>{if(p.cpu&&at[i]==null&&t>=plan[i])A.tap(i)});
   if(at.every(v=>v!=null)||t>GOAL+6){shown=true;
    const d=at.map(v=>v==null?1e9:Math.abs(v-GOAL)),mn=Math.min(...d),win=mn<1e9?d.map((v,i)=>v===mn?i:-1).filter(i=>i>=0):[];
    A.btn.forEach(b=>b.classList.remove('done'));
    A.point(win,win.length?'نێزیکترین: '+win.map(A.nm).join(' و '):'کەسی نەگرت!')}}
  function draw(c){
   A.fx();
   const two=A.seat.some(s=>s.flip);
   c.fillStyle='#5a3314';c.beginPath();c.arc(50,51.5,30,0,7);c.fill();
   c.fillStyle='#fff8ec';c.beginPath();c.arc(50,50,30,0,7);c.fill();c.lineWidth=3;c.strokeStyle='#febd11';c.stroke();
   for(let k=0;k<60;k++){const a=k*Math.PI/30,r0=k%5?27.5:25.5;c.strokeStyle='#1d2f22';c.lineWidth=k%5?.3:.8;c.beginPath();c.moveTo(50+Math.cos(a)*r0,50+Math.sin(a)*r0);c.lineTo(50+Math.cos(a)*28.6,50+Math.sin(a)*28.6);c.stroke()}
   const hid=A.live&&t>SHOW,a=-Math.PI/2+(hid?0:t/GOAL*2*Math.PI);
   if(!hid&&(A.live||shown)){c.strokeStyle='#ed2024';c.lineWidth=1.4;c.lineCap='round';c.beginPath();c.moveTo(50,50);c.lineTo(50+Math.cos(a)*22,50+Math.sin(a)*22);c.stroke()}
   c.fillStyle='#1d2f22';c.beginPath();c.arc(50,50,1.8,0,7);c.fill();
   const txt=!A.live&&!shown?f2(0):hid?'؟؟٫؟؟':f2(Math.min(t,99));
   A.text(txt,50,62,7,hid?'#8d5a2b':'#2c6a4e');if(two)A.text(txt,50,38,7,hid?'#8d5a2b':'#2c6a4e',Math.PI);
   A.text('ئارمانج: '+f2(GOAL),50,two?73:40,3.4,'#6b4423',0,700);
   if(shown)A.ps.forEach((p,i)=>{const s=A.seat[i],x=Math.max(12,Math.min(88,s.x)),y=s.flip?-4:104;
    A.text(at[i]==null?'—':f2(at[i]),x,y,5.2,'#fff8ec',s.flip?Math.PI:0)})}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
