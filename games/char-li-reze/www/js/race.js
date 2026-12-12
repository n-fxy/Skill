/* پێشبڕکێ — one-button car race: hold to speed up, let go before the bends; 1–4 players */
{
const K=KG,LAPS=5,VMAX=.42,CURVE=.27,ACC=.5,DEC=.9,ST=36,TS=100/122;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#3f9a4f"/><rect x="30" y="10" width="100" height="80" rx="40" fill="#5b6470"/><rect x="52" y="30" width="56" height="40" rx="20" fill="#3f9a4f"/><rect x="30" y="10" width="100" height="80" rx="40" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="6 5"/>'+
 '<path d="M120 50H130" stroke="#fff" stroke-width="3"/><rect x="113" y="26" width="9" height="15" rx="3" fill="#ed2024"/><rect x="36" y="56" width="9" height="15" rx="3" fill="#3a8dde"/><rect x="66" y="13" width="15" height="9" rx="3" fill="#febd11"/></svg>';
K.games.push({id:'race',cat:'act',tc:'#4b5563',title:'پێشبڕکێ',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'هندی تو دوگمەیا خۆ گرتی بهێلی، ترومبێلا تە لەزتر دچیت؛ بهێلە دا هێدی ببیت. ل پێچان (جهێن سۆر و سپی) ئەگەر لەزا تە زێدە بیت، ترومبێل دخلیسکیت و دڕاوەستیت! یێ پێشی '+K.kd(LAPS)+' جاران خولێ ب دویماهیک بینیت دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{tick,draw}),P=A.P;
  const LV=[{m:.86,look:.035},{m:.93,look:.05},{m:.985,look:.06}][cfg.level==null?1:cfg.level];
  const RAD=[38,32.5,27,21.5];
  const lanes=A.ps.map((p,i)=>RAD[i]);
  /* a stadium track: right straight going up, top bend, left straight going down, bottom bend */
  function geo(u,r){const L=2*Math.PI*r+2*ST,cf=Math.PI*r/L;let d=((u%1)+1)%1*L;
   const segs=[ST/2,Math.PI*r,ST,Math.PI*r,ST/2];
   if(d<segs[0])return{x:50+r,y:50-d,a:-Math.PI/2,c:false};d-=segs[0];
   if(d<segs[1]){const al=-d/r;return{x:50+r*Math.cos(al),y:50-ST/2+r*Math.sin(al),a:al-Math.PI/2,c:true}}d-=segs[1];
   if(d<segs[2])return{x:50-r,y:50-ST/2+d,a:Math.PI/2,c:false};d-=segs[2];
   if(d<segs[3]){const al=Math.PI-d/r;return{x:50+r*Math.cos(al),y:50+ST/2+r*Math.sin(al),a:al-Math.PI/2,c:true}}d-=segs[3];
   return{x:50+r,y:50+ST/2-d,a:-Math.PI/2,c:false}}
  const cars=A.ps.map((p,i)=>({u:0,v:0,spin:0,sa:0,r:lanes[i]}));
  function tick(dt){
   let done=-1;
   cars.forEach((c,i)=>{const g=geo(c.u,c.r);
    if(A.ps[i].cpu){const ahead=geo(c.u+LV.look+c.v*.25,c.r).c||g.c,tgt=ahead?CURVE*LV.m:VMAX;A.hold(i,c.spin<=0&&c.v<tgt-.005)}
    if(c.spin>0){c.spin-=dt;c.v=Math.max(0,c.v-dt*.6);c.sa+=dt*14}
    else if(A.down[i])c.v=Math.min(VMAX,c.v+ACC*dt);else c.v=Math.max(0,c.v-DEC*dt);
    if(g.c&&c.v>CURVE&&c.spin<=0){c.spin=1.1;c.v=.06;c.sa=0;K.sfx('bad',i)}
    c.u+=c.v*dt;if(c.u>=LAPS&&done<0)done=i});
   A.score(cars.map(c=>Math.min(LAPS,Math.floor(c.u))));
   if(done>=0)A.end([done])}
  function draw(c){
   A.fx();
   c.fillStyle='#3f9a4f';c.fillRect(-200,-200,500,500);
   c.translate(50,50);c.scale(TS,TS);c.translate(-50,-50);
   for(let k=0;k<30;k++){c.fillStyle='#4fa75d';c.beginPath();c.arc((k*37)%100,(k*61)%100,2,0,7);c.fill()}
   const path=(r)=>{c.beginPath();c.moveTo(50+r,50+ST/2);c.lineTo(50+r,50-ST/2);c.arc(50,50-ST/2,r,0,-Math.PI,true);c.lineTo(50-r,50+ST/2);c.arc(50,50+ST/2,r,Math.PI,0,true);c.closePath()};
   c.lineWidth=23;c.strokeStyle='#5b6470';path(29.75);c.stroke();
   /* red & white kerbs on the bends */
   c.lineWidth=1.4;c.setLineDash([2,2]);
   [[41.3,'#ed2024'],[18.2,'#ed2024']].forEach(([r,col])=>{c.strokeStyle='#fff';c.lineDashOffset=0;c.beginPath();c.arc(50,50-ST/2,r,0,-Math.PI,true);c.stroke();c.beginPath();c.arc(50,50+ST/2,r,Math.PI,0,true);c.stroke();
    c.strokeStyle=col;c.lineDashOffset=2;c.beginPath();c.arc(50,50-ST/2,r,0,-Math.PI,true);c.stroke();c.beginPath();c.arc(50,50+ST/2,r,Math.PI,0,true);c.stroke()});
   c.setLineDash([1.6,1.8]);c.lineDashOffset=0;c.lineWidth=.35;c.strokeStyle='rgba(255,255,255,.55)';[35.25,29.75,24.25].forEach(r=>{path(r);c.stroke()});c.setLineDash([]);
   /* start line */
   for(let k=0;k<11;k++){c.fillStyle=k%2?'#fff':'#1d2f22';c.fillRect(50+18.5+k*2,49,2,1);c.fillStyle=k%2?'#1d2f22':'#fff';c.fillRect(50+18.5+k*2,50,2,1)}
   cars.forEach((car,i)=>{const g=geo(car.u,car.r),ci=A.ps[i].ci;c.save();c.translate(g.x,g.y);c.rotate(g.a+Math.PI/2+(car.spin>0?car.sa:0));
    c.fillStyle='rgba(0,0,0,.3)';c.fillRect(-2.1,-3.1,4.6,6.6);
    const g2=geo(car.u+.03,car.r);if(car.spin<=0&&(g.c||g2.c)&&car.v>CURVE*.9){c.fillStyle='rgba(255,248,236,.85)';c.beginPath();c.arc(0,0,4.6,0,7);c.fill()}
    c.fillStyle=K.COL[ci].c;c.beginPath();c.roundRect?c.roundRect(-2.2,-3.4,4.4,6.8,1.2):c.rect(-2.2,-3.4,4.4,6.8);c.fill();
    c.fillStyle='rgba(20,30,40,.75)';c.fillRect(-1.6,-1.9,3.2,1.5);c.fillStyle='#1d2f22';[-2.6,2.1].forEach(x=>{c.fillRect(x,-2.8,.5,1.4);c.fillRect(x,1.4,.5,1.4)});
    c.restore()});
   const nb=[0,0];cars.forEach((car,i)=>{const f=A.seat[i].flip?1:0,k=nb[f]++,lap=Math.min(LAPS,Math.floor(car.u)+1);
    A.text(K.kd(lap)+' / '+K.kd(LAPS),50,f?44-k*7:56+k*7,4.6,K.COL[A.ps[i].ci].c,f?Math.PI:0)});
   A.text('خول',50,50,3.4,'rgba(255,255,255,.6)',0,700)}
  A.score(cars.map(()=>0));A.go();
  return{destroy:A.destroy}}});
}
