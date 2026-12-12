/* پاڵدان — push the others off the rug; one button each, 1–4 players */
{
const K=KG;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#4b2a6b"/><circle cx="80" cy="52" r="42" fill="#b8282c"/><circle cx="80" cy="52" r="39" fill="none" stroke="#febd11" stroke-width="4" stroke-dasharray="7 5"/><circle cx="80" cy="52" r="26" fill="none" stroke="#f3d9a0" stroke-width="2"/><path d="M80 34 86 52 80 70 74 52Z" fill="#f3d9a0" opacity=".5"/>'+
 '<circle cx="62" cy="46" r="11" fill="#3a8dde" stroke="#fff" stroke-width="3"/><circle cx="100" cy="60" r="11" fill="#febd11" stroke="#fff" stroke-width="3"/><path d="M75 47 88 53 75 59Z" fill="#fff"/><path d="M118 30 126 24M120 40 130 40M116 22 120 14" stroke="#fff" stroke-width="3" stroke-linecap="round"/></svg>';
K.games.push({id:'push',cat:'act',tc:'#7b3fa0',title:'پاڵدان',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'هەر یاریکەرەک گۆکەکا ڕەنگی ل سەر بەڕکەکێ یە و تیرەک ل دۆر وێ دزڤڕیت. دوگمەیا خۆ بدە دا گۆکا تە ل ئالیێ تیرێ باز بدەت. یێن دی ژ بەڕکێ دەربێخە و ئاگەهـ ژ خۆ هەبە نەکەڤی! یێ دمینیت خالەکێ دبەت؛ یێ پێشی بگەهیتە ٣ خالان دبەت. پشتی دەمەکی بەڕک بچووک دبیت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:3,round,tick,draw,press}),P=A.P,R0=43,RD=6.5;
  const LV=[{rate:2.2,tol:.42},{rate:4,tol:.3},{rate:7,tol:.22}][cfg.level==null?1:cfg.level];
  let me=[],ringR=R0,tr=0;
  function round(){ringR=R0;tr=0;
   me=A.ps.map((p,i)=>{const a=A.seat[i].a;return{x:50+Math.cos(a)*25,y:50+Math.sin(a)*25,vx:0,vy:0,th:a+Math.PI+(Math.random()-.5),dir:i%2?-1:1,cd:0,out:false,fall:0}})}
  function press(i){const m=me[i];if(!A.live||!m||m.out||m.cd>0)return;m.cd=.32;m.vx+=Math.cos(m.th)*52;m.vy+=Math.sin(m.th)*52;K.sfx('drop',i)}
  function bot(m,i,dt){
   if(m.cd>0||Math.random()>LV.rate*dt)return;
   const d0=Math.hypot(m.x-50,m.y-50),toC=Math.atan2(50-m.y,50-m.x);
   const ax=m.x+Math.cos(m.th)*14,ay=m.y+Math.sin(m.th)*14;
   if(Math.hypot(ax-50,ay-50)>ringR-3&&d0>ringR*.45)return; /* would jump off */
   if(d0>ringR-11&&Math.abs(K.ang(m.th-toC))<.5){A.tap(i);return}
   let best=1e9,ba=0;me.forEach((o,j)=>{if(j===i||o.out)return;const d=Math.hypot(o.x-m.x,o.y-m.y);if(d<best){best=d;ba=Math.atan2(o.y-m.y,o.x-m.x)}});
   if(best<1e9&&Math.abs(K.ang(m.th-ba))<LV.tol)A.tap(i)}
  function tick(dt){
   tr+=dt;if(tr>14)ringR=Math.max(20,R0-(tr-14)*1.4);
   const n=Math.ceil(dt/.012),h=dt/n;
   for(let s=0;s<n;s++){
    me.forEach((m,i)=>{if(m.out)return;m.th+=m.dir*3*h;m.cd-=h;const f=Math.exp(-1.8*h);m.vx*=f;m.vy*=f;m.x+=m.vx*h;m.y+=m.vy*h});
    for(let i=0;i<P;i++)for(let j=i+1;j<P;j++){const a=me[i],b=me[j];if(a.out||b.out)continue;
     const dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy),mn=2*RD;
     if(d<mn&&d>.001){const nx=dx/d,ny=dy/d,ov=(mn-d)/2;a.x-=nx*ov;a.y-=ny*ov;b.x+=nx*ov;b.y+=ny*ov;
      const rv=(b.vx-a.vx)*nx+(b.vy-a.vy)*ny;if(rv<0){const J=-1.9*rv/2;a.vx-=J*nx;a.vy-=J*ny;b.vx+=J*nx;b.vy+=J*ny;if(rv<-8)K.sfx('hit',i)}}}}
   me.forEach((m,i)=>{if(m.out){m.fall+=dt;return}if(A.ps[i].cpu)bot(m,i,dt);if(Math.hypot(m.x-50,m.y-50)>ringR+1.5){m.out=true;K.sfx('down',i)}});
   const alive=me.map((m,i)=>m.out?-1:i).filter(i=>i>=0);
   if(alive.length<=1)A.point(alive)}
  function draw(c){
   A.fx();
   c.fillStyle='rgba(0,0,0,.25)';c.beginPath();c.arc(50,51.5,ringR+1,0,7);c.fill();
   c.fillStyle='#b8282c';c.beginPath();c.arc(50,50,ringR,0,7);c.fill();
   c.lineWidth=1.6;c.setLineDash([3,2]);c.strokeStyle='#febd11';c.beginPath();c.arc(50,50,ringR-2,0,7);c.stroke();c.setLineDash([]);
   c.lineWidth=.8;c.strokeStyle='#f3d9a0';c.beginPath();c.arc(50,50,ringR*.62,0,7);c.stroke();
   c.fillStyle='rgba(243,217,160,.35)';for(let k=0;k<8;k++){const a=k*Math.PI/4;c.save();c.translate(50,50);c.rotate(a);c.beginPath();c.moveTo(0,-ringR*.55);c.lineTo(3,-ringR*.3);c.lineTo(0,-ringR*.05);c.lineTo(-3,-ringR*.3);c.fill();c.restore()}
   me.forEach((m,i)=>{const ci=A.ps[i].ci;let r=RD;
    if(m.out){r=RD*Math.max(0,1-m.fall*1.6);if(r<=0)return;c.globalAlpha=Math.max(0,1-m.fall*1.4)}
    c.fillStyle='rgba(0,0,0,.3)';c.beginPath();c.arc(m.x,m.y+1.2,r,0,7);c.fill();
    A.disc(m.x,m.y,r,ci);
    if(!m.out){const ax=m.x+Math.cos(m.th)*(r+2.6),ay=m.y+Math.sin(m.th)*(r+2.6);c.save();c.translate(ax,ay);c.rotate(m.th);c.fillStyle=m.cd>0?'rgba(255,248,236,.4)':'#fff8ec';c.beginPath();c.moveTo(2.4,0);c.lineTo(-1.4,-2);c.lineTo(-1.4,2);c.fill();c.restore()}
    c.globalAlpha=1})}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
