/* حسابا خێرا & ڕەنگ و ناڤ — press only when it is right; 1–4 players */
{
const K=KG,TO=5;
const CN=[['سۆر','#ed2024'],['زەر','#f2b705'],['کەسک','#2e9e4f'],['شین','#2f7fd0'],['مۆر','#8e5bd1'],['ڕەش','#1d2f22']];
function maths(){
 const op=Math.random()<.55?'+':'×';let a,b,c;
 if(op==='+'){a=2+K.rand(19);b=2+K.rand(19);c=a+b}else{a=2+K.rand(8);b=2+K.rand(8);c=a*b}
 const ok=Math.random()<.45;if(!ok){const d=K.pick([1,2,3,10,-1,-2,-10].filter(x=>c+x>0));c+=d}
 return{ok,t:K.kd(a)+' '+op+' '+K.kd(b)+' = '+K.kd(c)}}
function colour(){
 const w=K.rand(CN.length),ok=Math.random()<.45;let ink=w;if(!ok)while(ink===w)ink=K.rand(CN.length);
 return{ok,t:CN[w][0],ink:CN[ink][1]}}
const ARTM='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#c2185b"/><rect x="20" y="18" width="120" height="64" rx="12" fill="#fff8ec"/><text x="80" y="62" text-anchor="middle" font-size="24" font-weight="900" font-family="Kufi,sans-serif" fill="#1d2f22">٧ + ٥ = ١٢</text><circle cx="140" cy="18" r="13" fill="#3fbf62" stroke="#fff" stroke-width="3"/><path d="M134 18 138 22 146 13" stroke="#fff" stroke-width="3" fill="none"/></svg>';
const ARTC='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#0f766e"/><rect x="20" y="18" width="120" height="64" rx="12" fill="#fff8ec"/><text x="80" y="62" text-anchor="middle" font-size="28" font-weight="900" font-family="Kufi,sans-serif" fill="#2f7fd0">سۆر</text><circle cx="140" cy="18" r="13" fill="#ed2024" stroke="#fff" stroke-width="3"/><path d="M135 13 145 23M145 13 135 23" stroke="#fff" stroke-width="3"/></svg>';
function make(id,title,tc,art,gen,rules){
 K.games.push({id,cat:'act',tc,title,min:1,max:4,cpu:true,levels:true,together:true,arena:true,art,rules,
  start(area,cfg,api){
   const A=K.arena(cfg,api,{tick,draw,press}),P=A.P;
   const LV=[{re:1.5,err:.1},{re:1.05,err:.05},{re:.75,err:.02}][cfg.level==null?1:cfg.level];
   let q=null,qt=0,lock=[],res=null,rt=0,plan=[],gap=.6,pts=new Array(P).fill(0),fin=false;
   function next(){q=gen();qt=0;lock=A.ps.map(()=>false);res=null;
    plan=A.ps.map(p=>p.cpu?(q.ok?LV.re*(.75+Math.random()*.6):Math.random()<LV.err?.6+Math.random():-1):-1)}
   function press(i){if(!A.live||fin||!q||res||lock[i])return;
    if(q.ok){pts[i]++;res={i,ok:true};K.sfx('good',i);A.score(pts);rt=0;if(pts[i]>=TO){fin=true;A.end([i])}}
    else{lock[i]=true;pts[i]=Math.max(0,pts[i]-1);K.sfx('bad',i);A.score(pts);if(A.btn[i])A.btn[i].classList.add('done')}}
   function tick(dt){
    if(!q){gap-=dt;if(gap<=0)next();return}
    if(res){rt+=dt;if(rt>1){q=null;gap=.5;A.btn.forEach(b=>b.classList.remove('done'))}return}
    qt+=dt;A.ps.forEach((p,i)=>{if(p.cpu&&plan[i]>0&&qt>=plan[i]){plan[i]=-1;A.tap(i)}});
    if(qt>3.2){res={i:-1,ok:q.ok};rt=0}}
   function draw(c){
    A.fx();const two=A.seat.some(s=>s.flip);
    const card=(y,rot)=>{c.save();c.translate(50,y);if(rot)c.rotate(Math.PI);
     c.fillStyle='rgba(0,0,0,.25)';c.beginPath();c.roundRect?c.roundRect(-44,-13,88,28,5):c.rect(-44,-13,88,28);c.fill();
     c.fillStyle='#fff8ec';c.beginPath();c.roundRect?c.roundRect(-44,-14,88,28,5):c.rect(-44,-14,88,28);c.fill();
     if(q){A.text(q.t,0,0,q.ink?11:9.5,q.ink||'#1d2f22');
      if(!res){c.fillStyle='#febd11';c.fillRect(-40,10,80*(1-Math.min(1,qt/3.2)),1.6)}
      if(res){const good=res.ok;c.fillStyle=good?'#3fbf62':'#ed2024';c.beginPath();c.arc(38,-10,5,0,7);c.fill();A.text(good?'✓':'✗',38,-10,6,'#fff');
       if(res.i>=0)A.text(A.nm(res.i)+' +١',0,20,4.2,'#fff8ec')}}
     else A.text('…',0,0,9,'#8a7a5a');
     c.restore()};
    if(two){card(70);card(30,true)}else card(50);
    if(!q||qt<.25){const hint=id==='math'?'ئەگەر ڕاست بوو دەست بدە':'ئەگەر ناڤ و ڕەنگ ئێک بن دەست بدە';A.text(hint,50,two?92:72,3.6,'rgba(255,248,236,.8)',0,700);if(two)A.text(hint,50,8,3.6,'rgba(255,248,236,.8)',Math.PI,700)}}
   A.score(pts);A.go();
   return{destroy:A.destroy}}})}
make('math','حسابا خێرا','#c2185b',ARTM,maths,'هەڤکێشەیەک دیار دبیت. ئەگەر ڕاست بیت، یێ پێشی دوگمەیا خۆ بدەت خالەکێ دبەت. ئەگەر خەلەت بیت و تو دەست بدەی، خالەکێ ژ دەست ددەی! یێ پێشی بگەهیتە '+K.kd(TO)+' خالان دبەت.');
make('color','ڕەنگ و ناڤ','#0f766e',ARTC,colour,'ناڤێ ڕەنگەکی ب ڕەنگەکێ دی دیار دبیت. ئەگەر ناڤ و ڕەنگێ نڤیسینێ ئێک بن (بۆ نموونە «سۆر» ب سۆر)، یێ پێشی دوگمەیا خۆ بدەت خالەکێ دبەت. ئەگەر نە ئێک بن و تو دەست بدەی، خالەکێ ژ دەست ددەی! یێ پێشی بگەهیتە '+K.kd(TO)+' خالان دبەت.');
}
