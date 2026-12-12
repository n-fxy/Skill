/* شەڕێ بەفرێ — snowball fight: your arm swings by itself, tap to throw; 1–4 players */
{
const K=KG,PR=38,HP=3,BS=78,HIT=6.2,PILE=7;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#cfe6f5"/><circle cx="80" cy="54" r="16" fill="#fff"/><circle cx="74" cy="48" r="4" fill="#e3f0f8"/>'+
 '<circle cx="28" cy="76" r="11" fill="#ed2024" stroke="#fff" stroke-width="3"/><circle cx="132" cy="24" r="11" fill="#3a8dde" stroke="#fff" stroke-width="3"/><circle cx="62" cy="66" r="4" fill="#fff" stroke="#9cc3dc"/><circle cx="104" cy="34" r="4" fill="#fff" stroke="#9cc3dc"/>'+
 '<path d="M38 72 56 68M122 28 108 32" stroke="#5b7f99" stroke-width="2" stroke-dasharray="3 3"/><g fill="#fff"><circle cx="14" cy="14" r="2"/><circle cx="40" cy="30" r="1.6"/><circle cx="150" cy="70" r="2"/><circle cx="118" cy="88" r="1.6"/></g></svg>';
K.games.push({id:'snow',cat:'act',tc:'#3b82c4',title:'شەڕێ بەفرێ',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'هەر یاریکەرەک ل جهێ خۆ دچیت و دهێت و تیرەک ب خۆ دلڤیت. دوگمەیا خۆ بدە دا تۆپەکا بەفرێ ب ئالیێ تیرێ بهاڤێژی. هەر ئێک '+K.kd(HP)+' دل هەنە. گرێکا بەفرێ یا ناڤەڕاستێ تۆپان ڕادگریت. یێ دمینیت خالەکێ دبەت؛ یێ پێشی بگەهیتە ٢ خالان دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:2,round,tick,draw,press}),P=A.P;
  const LV=[{tol:.16,p:.35,cd:1.2},{tol:.1,p:.6,cd:.9},{tol:.06,p:.9,cd:.7}][cfg.level==null?1:cfg.level];
  let pl=[],balls=[],puffs=[],tt=0;
  function round(){balls=[];puffs=[];tt=0;
   pl=A.ps.map((p,i)=>({base:A.seat[i].a,ph:Math.random()*7,ws:.7+Math.random()*.4,aph:Math.random()*7,aw:1.6+Math.random()*.6,hp:HP,cd:0,fl:0,x:0,y:0,aim:0}));place()}
  function place(){pl.forEach(p=>{const a=p.base+.42*Math.sin(tt*p.ws+p.ph);p.x=50+Math.cos(a)*PR;p.y=50+Math.sin(a)*PR;p.aim=Math.atan2(50-p.y,50-p.x)+.95*Math.sin(tt*p.aw+p.aph)})}
  function press(i){const p=pl[i];if(!A.live||!p||p.hp<=0||p.cd>0)return;p.cd=.55;
   balls.push({x:p.x+Math.cos(p.aim)*7,y:p.y+Math.sin(p.aim)*7,vx:Math.cos(p.aim)*BS,vy:Math.sin(p.aim)*BS,o:i});K.sfx('tap',i)}
  const blocked=(x0,y0,x1,y1)=>{const dx=x1-x0,dy=y1-y0,L=dx*dx+dy*dy,t=Math.max(0,Math.min(1,((50-x0)*dx+(50-y0)*dy)/L));return Math.hypot(x0+dx*t-50,y0+dy*t-50)<PILE+2};
  function bot(p,i){if(p.cd>0||p.hp<=0||Math.random()>LV.p)return;
   for(let j=0;j<P;j++){const q=pl[j];if(j===i||q.hp<=0)continue;const d=Math.hypot(q.x-p.x,q.y-p.y),lead=d/BS;
    const qa=q.base+.42*Math.sin((tt+lead)*q.ws+q.ph),qx=50+Math.cos(qa)*PR,qy=50+Math.sin(qa)*PR,ang=Math.atan2(qy-p.y,qx-p.x);
    if(Math.abs(K.ang(ang-p.aim))<LV.tol&&!blocked(p.x,p.y,qx,qy)){press(i);p.cd=LV.cd;return}}}
  function tick(dt){tt+=dt;place();
   pl.forEach((p,i)=>{p.cd-=dt;p.fl=Math.max(0,p.fl-dt);if(A.ps[i].cpu)bot(p,i)});
   for(let k=balls.length-1;k>=0;k--){const b=balls[k];b.x+=b.vx*dt;b.y+=b.vy*dt;let gone=Math.hypot(b.x-50,b.y-50)>58;
    if(!gone&&Math.hypot(b.x-50,b.y-50)<PILE+1.5){gone=true;puffs.push({x:b.x,y:b.y,t:0})}
    if(!gone)for(let j=0;j<P;j++){const q=pl[j];if(j===b.o||q.hp<=0)continue;if(Math.hypot(q.x-b.x,q.y-b.y)<HIT){q.hp--;q.fl=.5;gone=true;puffs.push({x:b.x,y:b.y,t:0});K.sfx(q.hp>0?'hit':'down',j);break}}
    if(gone)balls.splice(k,1)}
   const alive=pl.map((p,i)=>p.hp>0?i:-1).filter(i=>i>=0);
   if(alive.length<=1&&P>1)A.point(alive)}
  function draw(c){
   A.fx();
   c.fillStyle='#cfe6f5';c.fillRect(-200,-200,500,500);
   c.fillStyle='#e8f3fa';c.beginPath();c.arc(50,50,47,0,7);c.fill();
   c.strokeStyle='#b6d6ea';c.lineWidth=.5;c.setLineDash([1.5,2]);c.beginPath();c.arc(50,50,PR,0,7);c.stroke();c.setLineDash([]);
   c.fillStyle='#b6d6ea';c.beginPath();c.arc(50,51.5,PILE+1,0,7);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(50,50,PILE,0,7);c.fill();c.fillStyle='#e3f0f8';c.beginPath();c.arc(47.5,47.5,2.5,0,7);c.fill();
   for(let k=0;k<26;k++){c.fillStyle='rgba(255,255,255,.9)';c.beginPath();c.arc((k*41+tt*3*(k%3+1))%100,(k*23+tt*6*(k%2+1))%100,.5+(k%3)*.25,0,7);c.fill()}
   pl.forEach((p,i)=>{const ci=A.ps[i].ci;if(p.hp<=0){c.globalAlpha=.35}
    if(p.hp>0){c.strokeStyle='rgba(60,90,120,.45)';c.lineWidth=.5;c.setLineDash([1.2,1.4]);c.beginPath();c.moveTo(p.x+Math.cos(p.aim)*6,p.y+Math.sin(p.aim)*6);c.lineTo(p.x+Math.cos(p.aim)*20,p.y+Math.sin(p.aim)*20);c.stroke();c.setLineDash([]);
     c.save();c.translate(p.x+Math.cos(p.aim)*21,p.y+Math.sin(p.aim)*21);c.rotate(p.aim);c.fillStyle='rgba(60,90,120,.6)';c.beginPath();c.moveTo(1.6,0);c.lineTo(-1,-1.3);c.lineTo(-1,1.3);c.fill();c.restore()}
    c.fillStyle='rgba(60,90,120,.25)';c.beginPath();c.ellipse(p.x,p.y+1.6,5.4,2.4,0,0,7);c.fill();
    A.disc(p.x,p.y,5,ci,p.fl>0&&Math.floor(p.fl*12)%2?'#ed2024':'#fff');
    if(p.cd<=0&&p.hp>0){c.fillStyle='#fff';c.beginPath();c.arc(p.x+Math.cos(p.aim)*4,p.y+Math.sin(p.aim)*4,1.4,0,7);c.fill()}
    for(let k=0;k<HP;k++){const a=Math.atan2(p.y-50,p.x-50),tx=p.x+Math.cos(a)*8,ty=p.y+Math.sin(a)*8,ox=-Math.sin(a)*(k-1)*2.6,oy=Math.cos(a)*(k-1)*2.6;
     c.fillStyle=k<p.hp?'#ed2024':'rgba(0,0,0,.15)';c.beginPath();c.arc(tx+ox,ty+oy,.95,0,7);c.fill()}
    c.globalAlpha=1});
   balls.forEach(b=>{c.fillStyle='rgba(60,90,120,.3)';c.beginPath();c.arc(b.x+.4,b.y+.8,1.6,0,7);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(b.x,b.y,1.6,0,7);c.fill();c.strokeStyle='#9cc3dc';c.lineWidth=.3;c.stroke()});
   puffs=puffs.filter(f=>(f.t+=1/60)<.4);puffs.forEach(f=>{c.globalAlpha=1-f.t*2.5;c.fillStyle='#fff';for(let k=0;k<6;k++){const a=k*1.05;c.beginPath();c.arc(f.x+Math.cos(a)*f.t*12,f.y+Math.sin(a)*f.t*12,.9,0,7);c.fill()}c.globalAlpha=1})}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
