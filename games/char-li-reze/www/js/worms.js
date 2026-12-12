/* کرمێن ڕەنگین — coloured worms leave a line; hold to turn, don't crash; 1–4 players */
{
const K=KG,G=200,SP=19,TURN=2.7;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#14241b"/><g fill="none" stroke-width="4" stroke-linecap="round"><path d="M10 80C40 80 40 30 70 30S110 60 120 40" stroke="#ed2024"/><path d="M150 14C120 20 120 70 90 70S60 50 40 56" stroke="#febd11"/><path d="M20 12C30 40 60 50 64 90" stroke="#3a8dde" stroke-dasharray="20 5"/></g><circle cx="120" cy="40" r="5" fill="#fff"/><circle cx="40" cy="56" r="5" fill="#fff"/><circle cx="64" cy="90" r="5" fill="#fff"/></svg>';
K.games.push({id:'worms',cat:'act',tc:'#1f4a36',title:'کرمێن ڕەنگین',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'هەر کرمەک ب خۆ دچیت و هێلەکێ ل دویف خۆ دهێلیت. هندی تو دوگمەیا خۆ گرتی بهێلی، کرمێ تە دزڤڕیت. خۆ ژ دیواران و هێلان بپارێزە! جار جار هێل ڤالاتیەکێ دهێلیت، دشێی ژ ناڤدا دەرباز ببی. یێ دمینیت خالەکێ دبەت؛ یێ پێشی بگەهیتە ٣ خالان دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:3,round,tick,draw,resize}),P=A.P;
  const LOOK=[14,26,40][cfg.level==null?1:cfg.level];
  const occ=new Float32Array(G*G),own=new Int8Array(G*G);
  let ws=[],tc=null,tx=null,segs=[];
  function resize(){const s=Math.round(A.F.s*A.dpr);tc=document.createElement('canvas');tc.width=tc.height=s;tx=tc.getContext('2d');tx.lineCap='round';
   segs.forEach(g=>line(g[0],g[1],g[2],g[3],g[4]))}
  function line(x0,y0,x1,y1,ci){const k=tc.width/100;tx.strokeStyle=K.COL[ci].c;tx.lineWidth=1.25*k;tx.beginPath();tx.moveTo(x0*k,y0*k);tx.lineTo(x1*k,y1*k);tx.stroke()}
  function round(){occ.fill(0);own.fill(0);segs=[];resize();
   ws=A.ps.map((p,i)=>{const a=A.seat[i].a;return{x:50+Math.cos(a)*36,y:50+Math.sin(a)*36,a:a+Math.PI+(Math.random()-.5)*.9,alive:true,gap:2+Math.random()*1.5,gl:0,ai:0,turn:false}})}
  const cell=(x,y)=>Math.floor(y*2)*G+Math.floor(x*2);
  function mark(x,y,i){const cx=Math.floor(x*2),cy=Math.floor(y*2);
   for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){if(dx&&dy)continue;const X=cx+dx,Y=cy+dy;if(X<0||Y<0||X>=G||Y>=G)continue;const k=Y*G+X;if(!occ[k]){occ[k]=A.t+1;own[k]=i}}}
  const hitAt=(x,y,i,t)=>{if(x<.6||y<.6||x>99.4||y>99.4)return true;const k=cell(x,y),o=occ[k];return o>0&&!(own[k]===i&&t-(o-1)<.4)};
  function free(w,i,turn){let x=w.x,y=w.y,a=w.a;const h=.03;
   for(let s=0;s<LOOK;s++){if(turn)a-=TURN*h;x+=Math.cos(a)*SP*h;y+=Math.sin(a)*SP*h;if(hitAt(x,y,i,A.t+s*h))return s}return LOOK}
  function bot(w,i,dt){w.ai-=dt;if(w.ai>0)return;w.ai=.06+Math.random()*.05;
   const s=free(w,i,false),t=free(w,i,true);
   let want=w.turn;if(s<LOOK||t<LOOK)want=t>s||(t===s&&w.turn);else if(Math.random()<.08)want=!w.turn;
   w.turn=want;A.hold(i,want)}
  function tick(dt){
   ws.forEach((w,i)=>{if(!w.alive)return;if(A.ps[i].cpu)bot(w,i,dt);
    w.gap-=dt;let drawOn=true;if(w.gap<0){drawOn=false;if(w.gap<-.24)w.gap=1.8+Math.random()*1.8}
    const turning=A.down[i],dist=SP*dt,n=Math.max(1,Math.ceil(dist/.35)),h=dt/n;
    for(let s=0;s<n&&w.alive;s++){const x0=w.x,y0=w.y,k0=cell(x0,y0);if(turning)w.a-=TURN*h;w.x+=Math.cos(w.a)*SP*h;w.y+=Math.sin(w.a)*SP*h;
     if(cell(w.x,w.y)!==k0&&hitAt(w.x,w.y,i,A.t)){w.alive=false;K.sfx('hit',i);break}
     if(drawOn){mark(w.x,w.y,i);segs.push([x0,y0,w.x,w.y,A.ps[i].ci]);line(x0,y0,w.x,w.y,A.ps[i].ci)}}});
   const alive=ws.map((w,i)=>w.alive?i:-1).filter(i=>i>=0);
   if(alive.length<=1&&P>1)A.point(alive)}
  function draw(c){
   A.fx();c.fillStyle='#14241b';c.fillRect(0,0,100,100);
   c.strokeStyle='rgba(255,248,236,.06)';c.lineWidth=.3;c.beginPath();for(let k=10;k<100;k+=10){c.moveTo(k,0);c.lineTo(k,100);c.moveTo(0,k);c.lineTo(100,k)}c.stroke();
   c.strokeStyle='#febd11';c.lineWidth=.8;c.strokeRect(.4,.4,99.2,99.2);
   if(tc){c.save();c.setTransform(A.dpr,0,0,A.dpr,0,0);c.drawImage(tc,A.F.x,A.F.y,A.F.s,A.F.s);c.restore();A.fx()}
   ws.forEach((w,i)=>{const ci=A.ps[i].ci;c.beginPath();c.arc(w.x,w.y,1.5,0,7);c.fillStyle=w.alive?'#fff8ec':'#555';c.fill();c.lineWidth=.6;c.strokeStyle=K.COL[ci].c;c.stroke();
    if(w.alive&&!A.live){c.strokeStyle='rgba(255,248,236,.7)';c.lineWidth=.5;c.beginPath();c.moveTo(w.x,w.y);c.lineTo(w.x+Math.cos(w.a)*7,w.y+Math.sin(w.a)*7);c.stroke()}})}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
