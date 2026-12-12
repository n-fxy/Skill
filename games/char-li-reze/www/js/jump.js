/* بازبازێن — a rope sweeps round, tap to jump over it; last one standing; 1–4 players */
{
const K=KG,JT=.52,PR=29;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#3f9a4f"/><circle cx="80" cy="50" r="44" fill="#62b56f"/><path d="M80 50 128 28" stroke="#6b4423" stroke-width="5" stroke-linecap="round"/><circle cx="80" cy="50" r="9" fill="#febd11" stroke="#fff8ec" stroke-width="3"/>'+
 '<ellipse cx="54" cy="76" rx="8" ry="3" fill="rgba(0,0,0,.25)"/><circle cx="54" cy="62" r="9" fill="#ed2024" stroke="#fff" stroke-width="3"/><circle cx="110" cy="72" r="9" fill="#3a8dde" stroke="#fff" stroke-width="3"/><path d="M48 80 60 80M44 84 64 84" stroke="#fff" stroke-width="2" opacity=".6"/></svg>';
K.games.push({id:'jump',cat:'act',tc:'#2f8a45',title:'بازبازێن',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'بەنەک ل دۆر ناڤەڕاستێ دزڤڕیت. دەمێ نێزیکی تە بوو، دوگمەیا خۆ بدە دا باز بدەی و بەن ل بن تە دەرباز ببیت. ئەگەر بەن ل تە کەفت تو دەردکەڤی. هێدی هێدی بەن لەزتر دبیت و جار جار ئالیێ خۆ دگوهۆڕیت! یێ دمینیت خالەکێ دبەت؛ یێ پێشی بگەهیتە ٣ خالان دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:3,round,tick,draw,press}),P=A.P;
  const LV=[{sd:.07,lead:.2,slip:.06},{sd:.04,lead:.17,slip:.025},{sd:.018,lead:.15,slip:.008}][cfg.level==null?1:cfg.level];
  let ph=0,w=1.6,rt=0,flipT=7,pl=[];
  function round(){ph=Math.random()*7;w=(Math.random()<.5?1:-1)*1.6;rt=0;flipT=6+Math.random()*4;
   pl=A.ps.map((p,i)=>({a:A.seat[i].a,j:-1,out:false,fall:0,plan:null}))}
  function press(i){const p=pl[i];if(!A.live||!p||p.out||p.j>=0)return;p.j=0;K.sfx('up',i)}
  const air=p=>p.j>=0&&p.j<JT&&Math.sin(Math.PI*p.j/JT)>.22;
  function tick(dt){
   rt+=dt;const sp=Math.min(4.6,1.6+rt*.07);w=Math.sign(w)*sp;
   flipT-=dt;if(flipT<=0&&rt>5){w=-w;flipT=5+Math.random()*5;K.sfx('tap',2)}
   const p0=ph;ph+=w*dt;
   pl.forEach((p,i)=>{if(p.out){p.fall+=dt;return}
    if(p.j>=0){p.j+=dt;if(p.j>=JT)p.j=-1}
    if(A.ps[i].cpu&&p.j<0){const d=w>0?K.ang(p.a-ph):K.ang(ph-p.a),dd=d<0?d+2*Math.PI:d,tta=dd/Math.abs(w);
     if(tta>.6)p.plan=null;else if(p.plan==null)p.plan=Math.random()<LV.slip?-1:Math.max(.05,LV.lead+K.gauss()*LV.sd);
     if(p.plan!=null&&p.plan>=0&&tta<=p.plan){p.plan=-1;A.tap(i)}}
    const a0=w>0?K.ang(p.a-p0):K.ang(p0-p.a),sw=Math.abs(w*dt);
    if(a0>=0&&a0<sw&&!air(p)){p.out=true;K.sfx('hit',i)}});
   const alive=pl.map((p,i)=>p.out?-1:i).filter(i=>i>=0);
   if(alive.length<=1&&P>1)A.point(alive)}
  function draw(c){
   A.fx();
   c.fillStyle='#2f7a3f';c.beginPath();c.arc(50,51,47,0,7);c.fill();
   c.fillStyle='#62b56f';c.beginPath();c.arc(50,50,47,0,7);c.fill();
   c.strokeStyle='rgba(255,255,255,.18)';c.lineWidth=.6;c.beginPath();c.arc(50,50,PR,0,7);c.stroke();
   for(let k=0;k<14;k++){const a=k*.45+1,r=8+((k*37)%36);c.fillStyle='#4f9e5c';c.beginPath();c.ellipse(50+Math.cos(a)*r,50+Math.sin(a)*r,1.5,.7,a,0,7);c.fill()}
   const ex=50+Math.cos(ph)*46,ey=50+Math.sin(ph)*46;
   c.strokeStyle='rgba(0,0,0,.25)';c.lineWidth=2.6;c.lineCap='round';c.beginPath();c.moveTo(50,51.5);c.lineTo(ex,ey+1.5);c.stroke();
   c.strokeStyle='#6b4423';c.lineWidth=2.2;c.beginPath();c.moveTo(50,50);c.lineTo(ex,ey);c.stroke();
   c.strokeStyle='#a87a4a';c.lineWidth=.6;c.setLineDash([1.4,1.4]);c.beginPath();c.moveTo(50,50);c.lineTo(ex,ey);c.stroke();c.setLineDash([]);
   c.fillStyle='#febd11';c.beginPath();c.arc(50,50,5,0,7);c.fill();c.lineWidth=1.2;c.strokeStyle='#fff8ec';c.stroke();
   pl.forEach((p,i)=>{const x=50+Math.cos(p.a)*PR,y=50+Math.sin(p.a)*PR;let h=p.j>=0?Math.sin(Math.PI*Math.min(1,p.j/JT)):0,r=5.2*(1+h*.45);
    if(p.out){r=5.2*Math.max(0,1-p.fall*1.2);if(r<=0)return;c.globalAlpha=Math.max(0,1-p.fall)}
    c.fillStyle='rgba(0,0,0,.25)';c.beginPath();c.ellipse(x,y+2,4.6*(1-h*.3),2*(1-h*.3),0,0,7);c.fill();
    A.disc(x,y-h*5,r,A.ps[i].ci);c.globalAlpha=1})}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
