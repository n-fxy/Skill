/* مریشکێن برسی — tap to peck the grains rolling on the tray; most grains wins; 1–4 players */
{
const K=KG,TOTAL=40,ON=7,PECK=.4;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#e9b949"/><circle cx="80" cy="50" r="40" fill="#c98a2b"/><circle cx="80" cy="50" r="35" fill="#f3d48a"/>'+
 '<g fill="#8a5a12"><ellipse cx="70" cy="44" rx="3" ry="2"/><ellipse cx="88" cy="56" rx="3" ry="2" transform="rotate(40 88 56)"/><ellipse cx="80" cy="36" rx="3" ry="2"/><ellipse cx="94" cy="42" rx="3" ry="2"/><ellipse cx="72" cy="60" rx="3" ry="2"/></g>'+
 '<circle cx="20" cy="84" r="20" fill="#fff8ec"/><path d="M14 64 18 56 22 64 26 57 28 66Z" fill="#ed2024"/><path d="M34 72 44 66 38 78Z" fill="#f59e0b"/><circle cx="26" cy="74" r="3" fill="#1d2f22"/>'+
 '<circle cx="140" cy="16" r="20" fill="#fff8ec"/><path d="M146 36 142 44 138 36 134 43 132 34Z" fill="#3a8dde"/><path d="M126 28 116 34 122 22Z" fill="#f59e0b"/><circle cx="134" cy="26" r="3" fill="#1d2f22"/></svg>';
K.games.push({id:'chicks',cat:'act',tc:'#d99a1e',title:'مریشکێن برسی',min:1,max:4,cpu:true,levels:true,together:true,arena:true,art:ART,
 rules:'دان ل سەر سینیێ دگەڕن. دوگمەیا خۆ بدە دا مریشکا تە سەرێ خۆ درێژ بکەت و دانێن ل بەر دەفێ وێ بخوت. '+K.kd(TOTAL)+' دان هەنە؛ یێ پتر دان خوارین دبەت.',
 start(area,cfg,api){
  const A=K.arena(cfg,api,{tick,draw,press}),P=A.P;
  const LV=[{re:.45,miss:.35},{re:.25,miss:.15},{re:.12,miss:.05}][cfg.level==null?1:cfg.level];
  let gs=[],sp=0,left=TOTAL,eat=new Array(P).fill(0),ch=[],fx=[];
  const BD=P<=2?58:66;ch=A.ps.map((p,i)=>{const a=A.seat[i].a;return{bx:50+Math.cos(a)*BD,by:50+Math.sin(a)*BD,dx:-Math.cos(a),dy:-Math.sin(a),t:-1,ai:0,got:0,R:BD-1}});
  function spawn(){if(left<=0)return;left--;const a=Math.random()*7,v=10+Math.random()*12,r0=8+Math.random()*24,b=Math.random()*7;gs.push({x:50+Math.cos(b)*r0,y:50+Math.sin(b)*r0,vx:Math.cos(a)*v,vy:Math.sin(a)*v,r:Math.random()*7,age:0})}
  function press(i){const c=ch[i];if(!A.live||c.t>=0)return;c.t=0;c.got=0;K.sfx('tap',i)}
  const ext=c=>c.t<0?0:c.R*Math.sin(Math.PI*Math.min(1,c.t/PECK));
  function bot(c,i,dt){c.ai-=dt;if(c.t>=0||c.ai>0)return;
   for(const g of gs){if(g.age<.3)continue;const rx=g.x-c.bx,ry=g.y-c.by,al=rx*c.dx+ry*c.dy,pe=Math.abs(rx*c.dy-ry*c.dx);
    const fx2=g.x+g.vx*LV.re,fy2=g.y+g.vy*LV.re,al2=(fx2-c.bx)*c.dx+(fy2-c.by)*c.dy,pe2=Math.abs((fx2-c.bx)*c.dy-(fy2-c.by)*c.dx);
    if(pe<9&&pe2<7&&al2>c.R*.4&&al2<c.R+8){c.ai=.12;if(Math.random()>LV.miss)A.tap(i);else c.ai=.4;return}}}
  function tick(dt){
   sp-=dt;if(sp<=0&&gs.length<ON&&left>0){spawn();sp=.25+Math.random()*.35}
   gs.forEach(g=>{g.age+=dt;g.x+=g.vx*dt;g.y+=g.vy*dt;g.r+=dt*3;const dx=g.x-50,dy=g.y-50,d=Math.hypot(dx,dy);
    if(d>36){const nx=dx/d,ny=dy/d,vn=g.vx*nx+g.vy*ny;if(vn>0){g.vx-=2*vn*nx;g.vy-=2*vn*ny}g.x=50+nx*36;g.y=50+ny*36}});
   ch.forEach((c,i)=>{if(A.ps[i].cpu)bot(c,i,dt);if(c.t<0)return;c.t+=dt;
    const e=ext(c),hx=c.bx+c.dx*(e+5),hy=c.by+c.dy*(e+5);
    if(c.t<PECK*.85)for(let k=gs.length-1;k>=0;k--){const g=gs[k];if(g.age>.35&&Math.hypot(g.x-hx,g.y-hy)<6.5){gs.splice(k,1);eat[i]++;c.got++;fx.push({x:g.x,y:g.y,t:0,ci:A.ps[i].ci});K.sfx('good',i)}}
    if(c.t>=PECK)c.t=-1});
   A.score(eat);
   if(left<=0&&!gs.length){const mx=Math.max(...eat);A.end(eat.map((v,i)=>v===mx?i:-1).filter(i=>i>=0),undefined)}}
  function draw(c){
   A.fx();
   c.fillStyle='#a8741f';c.beginPath();c.arc(50,51,44,0,7);c.fill();
   c.fillStyle='#c98a2b';c.beginPath();c.arc(50,50,44,0,7);c.fill();
   c.fillStyle='#f3d48a';c.beginPath();c.arc(50,50,39,0,7);c.fill();
   c.strokeStyle='rgba(168,116,31,.35)';c.lineWidth=.5;for(let r=10;r<39;r+=7){c.beginPath();c.arc(50,50,r,0,7);c.stroke()}
   gs.forEach(g=>{c.save();c.translate(g.x,g.y);c.rotate(g.r);const z=Math.min(1,g.age/.35);c.scale(z,z);c.globalAlpha=z;c.fillStyle='#8a5a12';c.beginPath();c.ellipse(0,0,2.1,1.3,0,0,7);c.fill();c.fillStyle='#c48a2f';c.beginPath();c.ellipse(-.4,-.3,1,.5,0,0,7);c.fill();c.globalAlpha=1;c.restore()});
   fx=fx.filter(f=>(f.t+=1/60)<.5);fx.forEach(f=>{c.globalAlpha=1-f.t*2;c.strokeStyle=K.COL[f.ci].c;c.lineWidth=.8;c.beginPath();c.arc(f.x,f.y,3+f.t*12,0,7);c.stroke();c.globalAlpha=1});
   ch.forEach((h,i)=>{const ci=A.ps[i].ci,e=ext(h),hx=h.bx+h.dx*(e+5),hy=h.by+h.dy*(e+5),an=Math.atan2(h.dy,h.dx);
    c.strokeStyle='#fff8ec';c.lineCap='round';c.lineWidth=4.2;c.beginPath();c.moveTo(h.bx,h.by);c.lineTo(hx,hy);c.stroke();
    c.strokeStyle=K.COL[ci].c;c.lineWidth=1;c.beginPath();c.moveTo(h.bx+h.dx*9,h.by+h.dy*9);c.lineTo(hx-h.dx*3,hy-h.dy*3);c.stroke();
    c.fillStyle='#fff8ec';c.beginPath();c.arc(h.bx,h.by,12,0,7);c.fill();c.lineWidth=1.6;c.strokeStyle=K.COL[ci].c;c.stroke();
    c.save();c.translate(hx,hy);c.rotate(an);
    c.fillStyle=K.COL[ci].c;c.beginPath();c.moveTo(-3,-3.2);c.lineTo(-1.5,-5.6);c.lineTo(0,-3.6);c.lineTo(1.5,-5.4);c.lineTo(2.4,-3);c.fill();
    c.fillStyle='#fff8ec';c.beginPath();c.arc(0,0,3.6,0,7);c.fill();c.strokeStyle='#d9c9a8';c.lineWidth=.4;c.stroke();
    c.fillStyle='#f59e0b';c.beginPath();c.moveTo(3.2,-1.3);c.lineTo(h.t>=0&&h.t<PECK*.6?7:6,0);c.lineTo(3.2,1.3);c.fill();
    c.fillStyle='#1d2f22';c.beginPath();c.arc(.8,-1.5,.7,0,7);c.arc(.8,1.5,.7,0,7);c.fill();
    c.restore();
    A.text(K.kd(eat[i]),h.bx,h.by,7,'#1d2f22',A.seat[i].flip?Math.PI:0)});
   A.text(K.kd(left+gs.length),50,50,5,'rgba(90,60,10,.55)')}
  A.score(eat);A.go();
  return{destroy:A.destroy}}});
}
