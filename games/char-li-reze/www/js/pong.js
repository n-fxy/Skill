/* تۆپا مێزێ — table ball for 1–4 players: drag your paddle, guard your side */
{
const K=KG,HL=10,BR=1.8;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#174a6e"/><rect x="20" y="8" width="120" height="84" rx="4" fill="#1f6fa3" stroke="#fff" stroke-width="2"/><path d="M20 50H140" stroke="#fff" stroke-width="1.5" stroke-dasharray="4 3"/><circle cx="80" cy="50" r="10" fill="none" stroke="#fff" stroke-width="1.5"/>'+
 '<rect x="56" y="80" width="34" height="6" rx="3" fill="#ed2024"/><rect x="74" y="14" width="34" height="6" rx="3" fill="#febd11"/><circle cx="96" cy="40" r="4.5" fill="#fff"/><path d="M90 46 80 60M86 44 74 56" stroke="#fff" stroke-width="2" opacity=".5"/></svg>';
K.games.push({id:'pong',cat:'act',tc:'#1f6fa3',title:'تۆپا مێزێ',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'هەر یاریکەرەک ئالیەکێ مێزێ دپارێزیت. تبلا خۆ ل نێزیکی ئالیێ خۆ بکێشە دا تەختەیا تە بلڤیت و تۆپێ بزڤڕینیت. ئەگەر تۆپ ژ ئالیێ تە دەرکەفت، دلەکێ تە کێم دبیت. یێ دلێن وی هەمی چوون دەردکەڤیت و ئالیێ وی دبیتە دیوار. یێ دمینیت دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{tick,draw,buttons:false,drag:true,resize:dims}),P=A.P;
  const LN=[95,5,5,95];let Y=100,OY=0;
  function dims(){Y=P===2&&A.H>A.W*1.15?Math.min(175,(A.H-24)/A.F.s*100):100;OY=(Y-100)/2;LN[0]=Y-5}dims();
  const LV=[{sp:55,er:8},{sp:85,er:4.5},{sp:130,er:2}][cfg.level==null?1:cfg.level];
  const LIVES=P===2?5:4;
  const pd=[0,1,2,3].map(s=>({s,pos:50,tgt:50,i:s<P?s:-1,lives:s<P?LIVES:0,err:0,flash:0}));
  const act=s=>pd[s].i>=0&&pd[s].lives>0;
  let b={x:50,y:Y/2,vx:0,vy:0,sp:0},serve=.6,hits=0;
  function launch(){const al=pd.filter(p=>act(p.s));const t=K.pick(al).s;let a=[Math.PI/2,-Math.PI/2,Math.PI,0][t]+(Math.random()-.5)*.9;
   b={x:50,y:Y/2,sp:48,vx:0,vy:0};b.vx=Math.cos(a)*b.sp;b.vy=Math.sin(a)*b.sp;hits=0;pd.forEach(p=>{p.err=K.gauss()*LV.er})}
  const hor=s=>s<2,along=(s,x,y)=>hor(s)?x:y;
  function predict(s){/* where will the ball cross side s? */
   let x=b.x,y=b.y,vx=b.vx,vy=b.vy;const toward=s===0?vy>0:s===1?vy<0:s===2?vx<0:vx>0;if(!toward)return 50;
   const t=hor(s)?(LN[s]-y)/vy:(LN[s]-x)/vx;let p=hor(s)?x+vx*t:y+vy*t;
   const M=hor(s)?100:Y;for(let k=0;k<4;k++){if(p<0)p=-p;if(p>M)p=2*M-p}return p}
  function tick(dt){
   /* controls */
   A.touch.forEach(t=>{const ty=t.y+OY,dx=t.x-50,dy=ty-Y/2;let s=Math.abs(dy)>=Math.abs(dx)?(dy>0?0:1):(dx<0?2:3);if(P===2)s=ty>Y/2?0:1;
    if(act(s)&&!A.ps[pd[s].i].cpu)pd[s].tgt=hor(s)?t.x:ty});
   pd.forEach(p=>{if(!act(p.s))return;const cpu=A.ps[p.i].cpu;if(cpu)p.tgt=predict(p.s)+p.err;
    const mx=(cpu?LV.sp:260)*dt,d=Math.max(HL,Math.min(100-HL,p.tgt))-p.pos;p.pos+=Math.max(-mx,Math.min(mx,d));p.flash=Math.max(0,p.flash-dt)});
   if(serve>0){serve-=dt;if(serve<=0)launch();return}
   const n=Math.max(1,Math.ceil(b.sp*dt/.8)),h=dt/n;
   for(let k=0;k<n;k++){b.x+=b.vx*h;b.y+=b.vy*h;
    for(let s=0;s<4;s++){const p=pd[s],pos=hor(s)?b.y:b.x,v=hor(s)?b.vy:b.vx,sgn=s===0||s===3?1:-1,line=LN[s];
     if(sgn*v<=0)continue;
     if(act(s)){const al=along(s,b.x,b.y);
      if(sgn*(pos-line)>-BR-1.2&&sgn*(pos-line)<1&&Math.abs(al-p.pos)<=HL+BR){
       const off=Math.max(-1,Math.min(1,(al-p.pos)/HL)),an=off*1.05;b.sp=Math.min(115,b.sp*1.06);hits++;pd.forEach(q=>{q.err=K.gauss()*LV.er*b.sp/50*(Math.random()<.12?2.5:1)});
       const nx=s===2?1:s===3?-1:0,ny=s===0?-1:s===1?1:0;
       if(hor(s)){b.vx=Math.sin(an)*b.sp;b.vy=ny*Math.cos(an)*b.sp;b.y=line+(s===0?-1:1)*(BR+1.2)}else{b.vy=Math.sin(an)*b.sp;b.vx=nx*Math.cos(an)*b.sp;b.x=line+(s===3?-1:1)*(BR+1.2)}
       K.sfx('tap',s);continue}
      const edge=s===0?Y+BR:s===3?100+BR:-BR;if(sgn*(pos-edge)>0){goal(s);return}}
     else{const wall=s===0?Y-1.5-BR:s===3?100-1.5-BR:1.5+BR;if(sgn*(pos-wall)>0){if(hor(s)){b.vy=-b.vy;b.y=wall}else{b.vx=-b.vx;b.x=wall}K.sfx('tap',5)}}}}
   /* never let the ball crawl along a wall */
   const vx=Math.abs(b.vx)/b.sp,vy=Math.abs(b.vy)/b.sp;
   if(P===2&&vy<.38){b.vy=Math.sign(b.vy||1)*.38*b.sp;b.vx=Math.sign(b.vx)*Math.sqrt(1-.38*.38)*b.sp}
   else if(P>2&&Math.max(vx,vy)>.97){const a=Math.atan2(b.vy,b.vx)+.25;b.vx=Math.cos(a)*b.sp;b.vy=Math.sin(a)*b.sp}}
  function goal(s){const p=pd[s];p.lives--;p.flash=.8;K.sfx(p.lives>0?'bad':'down',s);b.vx=b.vy=0;b.x=50;b.y=Y/2;
   const al=pd.filter(q=>act(q.s));A.score(pd.slice(0,P).map(q=>q.lives));
   if(al.length<=1){A.end(al.map(q=>q.i));return}
   A.say(p.lives>0?A.nm(p.i)+' −١':A.nm(p.i)+' دەرکەفت',1100);serve=1.2}
  function draw(c){
   A.fx();c.translate(0,-OY);
   c.fillStyle='#174a6e';c.fillRect(-4,-4,108,Y+8);
   c.fillStyle='#1f6fa3';c.fillRect(0,0,100,Y);
   c.strokeStyle='rgba(255,255,255,.55)';c.lineWidth=.5;c.strokeRect(2,2,96,Y-4);
   c.setLineDash([2,1.6]);c.beginPath();if(P===2){c.moveTo(2,Y/2);c.lineTo(98,Y/2)}else{c.moveTo(2,2);c.lineTo(98,98);c.moveTo(98,2);c.lineTo(2,98)}c.stroke();c.setLineDash([]);
   c.beginPath();c.arc(50,Y/2,9,0,7);c.stroke();
   pd.forEach(p=>{const s=p.s,rot=[0,Math.PI,Math.PI/2,-Math.PI/2][s];
    if(!act(s)){c.fillStyle=p.i>=0?'#5a6b78':'#2a5d80';if(hor(s))c.fillRect(0,s===0?Y-1.5:0,100,1.5);else c.fillRect(s===2?0:98.5,0,1.5,Y);if(p.i<0||P===2&&s>1)return}
    const ci=A.ps[p.i].ci;
    if(act(s)){c.fillStyle=p.flash>0&&Math.floor(p.flash*10)%2?'#fff':K.COL[ci].c;const L=LN[s];c.beginPath();
     if(hor(s))c.roundRect?c.roundRect(p.pos-HL,L-1.2,2*HL,2.4,1.2):c.rect(p.pos-HL,L-1.2,2*HL,2.4);else c.roundRect?c.roundRect(L-1.2,p.pos-HL,2.4,2*HL,1.2):c.rect(L-1.2,p.pos-HL,2.4,2*HL);c.fill()}
    /* name and hearts near the side */
    const lx=[50,50,11,89][s],ly=[Y-11,11,Y/2,Y/2][s];c.save();c.translate(lx,ly);c.rotate(rot);c.globalAlpha=act(s)?.85:.45;
    A.text(A.nm(p.i),0,-1.5,3.4,'#fff',0,700);
    for(let k=0;k<LIVES;k++){c.fillStyle=k<p.lives?K.COL[ci].c:'rgba(255,255,255,.2)';c.beginPath();c.arc((k-(LIVES-1)/2)*3.4,2.8,1.2,0,7);c.fill()}
    c.restore()});
   if(!(b.vx===0&&b.vy===0)||serve>0){c.fillStyle='rgba(0,0,0,.3)';c.beginPath();c.arc(b.x+.6,b.y+.8,BR,0,7);c.fill();c.fillStyle='#fff8ec';c.beginPath();c.arc(b.x,b.y,BR,0,7);c.fill()}}
  A.score(pd.slice(0,P).map(q=>q.lives));A.go();
  return{destroy:A.destroy}}});
}
