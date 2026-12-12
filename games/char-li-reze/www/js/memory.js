/* جووتان ببینە — memory pairs with Kurdish words, 1–4 players */
{
const K=KG;
const FACES=[['pom','هنار'],['sun','ڕۆژ'],['m-moon','هەیڤ'],['m-star','ستێر'],['m-mount','چیا'],['m-leaf','بەلگ'],['m-flower','گول'],['m-grape','ترێ'],['m-apple','سێڤ'],['m-fish','ماسی'],['m-bird','تەیر'],['m-tree','دار']];
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#f4c37e"/>'+
 '<g transform="rotate(-8 50 52)"><rect x="26" y="22" width="44" height="58" rx="7" fill="#278e43"/><use href="#sun" x="36" y="39" width="24" height="24"/></g>'+
 '<g transform="rotate(7 112 52)"><rect x="90" y="22" width="44" height="58" rx="7" fill="#fff8ec"/><use href="#m-apple" x="98" y="30" width="28" height="28"/><text x="112" y="72" font-size="11" text-anchor="middle" font-weight="700" fill="#1d2f22">سێڤ</text></g>'+
 '<g><rect x="58" y="18" width="44" height="58" rx="7" fill="#fff8ec" stroke="#ed2024" stroke-width="3"/><use href="#pom" x="66" y="24" width="28" height="28"/><text x="80" y="68" font-size="11" text-anchor="middle" font-weight="700" fill="#1d2f22">هنار</text></g></svg>';

K.games.push({id:'memo',cat:'board',tc:'#278e43',title:'جووتان ببینە',min:1,max:4,cpu:false,art:ART,
 rules:'ل نۆرا خۆ دوو کارتان ڤەکە. ئەگەر وەکهەڤ بن، دبنە یێن تە و جارەکا دی ڤەدکەی. ئەگەر نە، نۆرە دچیتە یێ دی. دەمێ هەمی جووت هاتنە دیتن، یێ پتر جووت دیتین دبەت. ب تنێ: هەمیان ب کێمترین هەولان ببینە.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,pairs=P===1?8:P===2?10:12;
  const deck=K.shuffle(K.shuffle(FACES.slice()).slice(0,pairs).flatMap(f=>[f,f]));
  let turn=cfg.round%P,pts=new Array(P).fill(0),open=[],found=0,tries=0,lock=false,dead=false,tm=0;
  const best=K.ls.get('memo.best.'+pairs,0);
  area.innerHTML='<div class="mem">'+deck.map((f,i)=>'<button class="card" data-i="'+i+'" aria-label="کارتا '+K.kd(i+1)+'"><span class="in"><span class="b"><svg viewBox="0 0 100 100" aria-hidden="true"><path d="M50 8 92 50 50 92 8 50Z" fill="none" stroke="#fff8ec" stroke-width="7"/><path d="M50 30 70 50 50 70 30 50Z" fill="#febd11"/></svg></span><span class="f"><svg viewBox="0 0 100 100" aria-hidden="true"><use href="#'+f[0]+'"/></svg><span>'+f[1]+'</span></span></span></button>').join('')+'</div>';
  const cards=Array.from(area.querySelectorAll('.card'));
  area.firstChild.addEventListener('click',e=>{const c=e.target.closest('.card');if(c)flip(+c.dataset.i)});

  function flip(i){
   const c=cards[i];
   if(lock||dead||c.classList.contains('up')||open.length>=2)return;
   c.classList.add('up');c.setAttribute('aria-label',deck[i][1]);open.push(i);K.sfx('tap',open.length);
   if(open.length<2)return;
   tries++;const[a,b]=open;
   if(deck[a][0]===deck[b][0]){
    found++;pts[turn]++;open=[];
    [a,b].forEach(k=>{cards[k].classList.add('got');cards[k].style.setProperty('--pc',K.COL[ps[turn].ci].c)});
    K.sfx('good');
    if(found===pairs)return end();
    status();return}
   lock=true;status();
   tm=setTimeout(()=>{if(dead)return;[a,b].forEach(k=>{cards[k].classList.remove('up');cards[k].setAttribute('aria-label','کارتا '+K.kd(k+1))});open=[];lock=false;turn=(turn+1)%P;status()},950)}
  function status(){
   if(P===1){api.chips([tries],0);api.status('هەول: '+K.kd(tries)+(best?' · باشترین: '+K.kd(best):''),ps[0].ci);return}
   api.chips(pts,found===pairs?-1:turn);
   api.status('نۆرا '+ps[turn].name,ps[turn].ci)}
  function end(){
   if(P===1){const rec=!best||tries<best;if(rec)K.ls.set('memo.best.'+pairs,tries);api.chips([tries],-1);
    api.status('تە هەمی دیتن ب '+K.kd(tries)+' هەولان',ps[0].ci);
    api.over([0],'تە هەمی دیتن ب '+K.kd(tries)+' هەولان!'+(rec&&best?' ڕێکۆردەکێ نوو!':''));return}
   const mx=Math.max(...pts),win=pts.map((v,k)=>v===mx?k:-1).filter(k=>k>=0);
   api.chips(pts,-1);api.status(K.winText(win.length===P?[]:win,ps),-1);
   api.over(win.length===P?[]:win)}
  status();
  return{destroy(){dead=true;clearTimeout(tm)}}}});
}
