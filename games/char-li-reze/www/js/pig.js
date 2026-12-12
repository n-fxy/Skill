/* زار و بەخت — dice push-your-luck for 1–4 players, first to 50 */
{
const K=KG,GOAL=50;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#f4c37e"/><path d="M0 100V74L40 60 80 72 120 56 160 68V100Z" fill="#4f8458"/>'+
 '<g transform="rotate(-14 58 50)"><rect x="34" y="26" width="48" height="48" rx="9" fill="#fff8ec" stroke="#c9b48a" stroke-width="2"/><circle cx="46" cy="38" r="4.5" fill="#1d2f22"/><circle cx="58" cy="50" r="4.5" fill="#1d2f22"/><circle cx="70" cy="62" r="4.5" fill="#1d2f22"/></g>'+
 '<g transform="rotate(12 104 50)"><rect x="80" y="26" width="48" height="48" rx="9" fill="#fff8ec" stroke="#c9b48a" stroke-width="2"/><circle cx="104" cy="50" r="6" fill="#ed2024"/></g></svg>';

K.games.push({id:'pig',cat:'board',tc:'#c2410c',title:'زار و بەخت',min:1,max:4,cpu:true,art:ART,
 rules:'ل نۆرا خۆ زارێ بهاڤێژە و خالان کۆم بکە، هندی تە بڤێت. لێ ئەگەر ١ هات، خالێن ڤێ نۆرێ هەمی دچن! هەر دەمەکێ تە ڤیا «بپارێزە» بکە دا خال بۆ تە بمینن. یێ پێشی بگەهیتە ٥٠ دبەت.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,vsCpu=ps.some(p=>p.cpu);
  let tot=new Array(P).fill(0),run=0,turn=cfg.round%P,busy=false,dead=false,over=false,tms=[],stopRoll=null;
  const later=(f,ms)=>{const t=setTimeout(()=>{if(!dead)f()},ms);tms.push(t)};
  area.innerHTML='<div class="pig"><div class="mut" id="pg-who"></div><div class="tt" id="pg-run">٠</div><div class="mut">خالێن ڤێ نۆرێ</div>'+
   '<div class="dice"><div class="dwrap" id="pg-d">'+K.die(5)+'</div></div>'+
   '<div class="row" style="justify-content:center"><button class="btn big" id="pg-r">بهاڤێژە</button><button class="btn gh big" id="pg-h">بپارێزە</button></div>'+
   '<div class="goal">'+ps.map((p,i)=>'<div class="gl">'+K.icon(p.ci)+'<span class="tr"><i id="pg-t'+i+'" style="width:0;background:'+K.COL[p.ci].c+'"></i></span></div>').join('')+'<div class="mut" style="text-align:center">ئارمانج: '+K.kd(GOAL)+' خال</div></div></div>';
  const rb=document.getElementById('pg-r'),hb=document.getElementById('pg-h'),dw=document.getElementById('pg-d');
  rb.addEventListener('click',()=>{if(!ps[turn].cpu)roll()});
  hb.addEventListener('click',()=>{if(!ps[turn].cpu)hold()});

  function status(){
   api.chips(tot,over?-1:turn);
   document.getElementById('pg-run').textContent=K.kd(run);
   ps.forEach((p,i)=>{document.getElementById('pg-t'+i).style.width=Math.min(100,tot[i]/GOAL*100)+'%'});
   if(over)return;
   const p=ps[turn];
   document.getElementById('pg-who').textContent=p.cpu?'کۆمپیوتەر':p.name;
   api.status(vsCpu?(p.cpu?'کۆمپیوتەر یاری دکەت…':'نۆرا تەیە'):'نۆرا '+p.name,p.ci);
   rb.disabled=busy||p.cpu;hb.disabled=busy||p.cpu||run===0}
  function roll(){if(busy||dead||over)return;busy=true;rb.disabled=hb.disabled=true;stopRoll=K.roll(dw,got)}
  function got(v){
   busy=false;
   if(v===1){K.sfx('bad');K.toast('یەک هات! خالێن ڤێ نۆرێ چوون');run=0;later(next,700);rb.disabled=hb.disabled=true;document.getElementById('pg-run').textContent=K.kd(0);return}
   run+=v;
   if(tot[turn]+run>=GOAL)return hold();
   status();
   if(ps[turn].cpu)later(cpu,650)}
  function hold(){
   if(busy||over||run===0)return;
   tot[turn]+=run;run=0;K.sfx('good');
   if(tot[turn]>=GOAL){over=true;status();api.status(K.winText([turn],ps),ps[turn].ci);api.over([turn]);return}
   next()}
  function next(){turn=(turn+1)%P;run=0;status();if(ps[turn].cpu)later(cpu,800)}
  function cpu(){ // keep rolling until a target that grows when far behind
   if(dead||over)return;
   const lead=Math.max(...tot.filter((_,i)=>i!==turn)),need=GOAL-tot[turn];
   const aim=lead>=GOAL-10?need:Math.min(need,tot[turn]<lead-15?24:18);
   if(run>=aim){status();later(hold,500)}else roll()}
  status();if(ps[turn].cpu)later(cpu,900);
  return{destroy(){dead=true;tms.forEach(clearTimeout);if(stopRoll)stopRoll()}}}});
}
