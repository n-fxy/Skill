/* کێشانا بەنی — tug of war: tap as fast as you can; 1–4 players (teams when 3–4) */
{
const K=KG,STEP=.05;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#8f2d2a"/><rect x="0" y="62" width="160" height="38" fill="#c98a2b"/><path d="M0 52C40 58 120 58 160 52" stroke="#e9d2a0" stroke-width="5" fill="none"/><path d="M80 56V76" stroke="#ed2024" stroke-width="4"/><path d="M80 58 92 62 80 66Z" fill="#ed2024"/>'+
 '<circle cx="24" cy="46" r="11" fill="#3a8dde" stroke="#fff" stroke-width="3"/><circle cx="136" cy="46" r="11" fill="#febd11" stroke="#fff" stroke-width="3"/><path d="M8 34 4 28M14 30 12 22M146 30 150 24M152 36 158 32" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/></svg>';
K.games.push({id:'tug',cat:'act',tc:'#b8282c',title:'کێشانا بەنی',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'هندی دشێی ب لەز دوگمەیا خۆ بدە دا بەنی بۆ ئالیێ خۆ بکێشی. ئەگەر ئالا سۆر گەهشتە هێلا تە، تە بر. ب ٤ کەسان دوو تیم دبن (یێن خوارێ بەرامبەر یێن سەرێ)؛ ب ٣ کەسان، یێ ب تنێ هێزا وی دوو جارانە. یێ پێشی بگەهیتە ٢ خالان دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{to:2,team:true,round,tick,draw,press}),P=A.P;
  const RATE=[4.2,6,7.6][cfg.level==null?1:cfg.level];
  const team=A.seat.map(s=>s.flip?1:0),cnt=[team.filter(t=>!t).length,team.filter(t=>t).length],pow=[cnt[0]<cnt[1]?2:1,cnt[1]<cnt[0]?2:1];
  let x=0,vis=0,ai=A.ps.map(()=>0),rf=A.ps.map(()=>1),tug=[0,0];
  function round(){x=0;vis=0;ai=A.ps.map(()=>Math.random()*.2);rf=A.ps.map(()=>.8+Math.random()*.4)}
  function press(i){if(!A.live)return;const t=team[i];x+=(t?-1:1)*STEP*pow[t];tug[t]=.12;K.sfx('tap',t*3)}
  function tick(dt){
   A.ps.forEach((p,i)=>{if(!p.cpu)return;ai[i]-=dt;if(ai[i]<=0){ai[i]=1/(RATE*rf[i]*(.8+Math.random()*.4));A.tap(i)}});
   tug=tug.map(v=>Math.max(0,v-dt));vis+=(x-vis)*Math.min(1,dt*14);
   if(x>=1||x<=-1){const w=x>=1?0:1;x=Math.max(-1,Math.min(1,x));A.point(A.ps.map((p,i)=>team[i]===w?i:-1).filter(i=>i>=0))}}
  function draw(c){
   A.fx();const ky=50+vis*36;
   c.fillStyle='#c98a2b';c.fillRect(-200,-200,500,500);
   c.fillStyle='#d9a24a';for(let k=-3;k<14;k++)c.fillRect(-200,k*9,500,4);
   c.fillStyle='rgba(255,255,255,.85)';c.fillRect(8,85.5,84,1.4);c.fillRect(8,13.1,84,1.4);
   c.fillStyle='rgba(255,255,255,.4)';c.fillRect(30,49.6,40,.8);
   c.strokeStyle='rgba(0,0,0,.2)';c.lineWidth=2.6;c.beginPath();c.moveTo(50.8,-60);c.lineTo(50.8,160);c.stroke();
   c.strokeStyle='#e9d2a0';c.lineWidth=2.2;c.beginPath();c.moveTo(50,-60);c.lineTo(50,160);c.stroke();
   c.strokeStyle='#b89a5e';c.lineWidth=.6;c.setLineDash([1.2,1.8]);c.lineDashOffset=-vis*36;c.beginPath();c.moveTo(50,-60);c.lineTo(50,160);c.stroke();c.setLineDash([]);
   c.fillStyle='#ed2024';c.beginPath();c.moveTo(51,ky-3);c.lineTo(60,ky);c.lineTo(51,ky+3);c.fill();c.fillStyle='#fff8ec';c.beginPath();c.arc(50,ky,1.8,0,7);c.fill();
   [0,1].forEach(t=>{const ids=A.ps.map((p,i)=>team[i]===t?i:-1).filter(i=>i>=0);
    ids.forEach((i,k)=>{const sgn=t?-1:1,yy=ky+sgn*(16+k*11)+(tug[t]>0?sgn*1.5:0),xx=50+(k%2?6:-6);
     c.fillStyle='rgba(0,0,0,.25)';c.beginPath();c.ellipse(xx,yy+2,5,2,0,0,7);c.fill();
     A.disc(xx,yy,5,A.ps[i].ci);c.strokeStyle='#fff8ec';c.lineWidth=1.4;c.beginPath();c.moveTo(xx+(k%2?-4:4),yy);c.lineTo(50,yy-sgn*2);c.stroke()})});
   A.text('▲',50,4,4,'rgba(255,255,255,.6)');A.text('▼',50,96,4,'rgba(255,255,255,.6)')}
  round();A.score();A.go();
  return{destroy:A.destroy}}});
}
