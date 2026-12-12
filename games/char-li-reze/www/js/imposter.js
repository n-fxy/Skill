/* کێ نزانیت؟ — everyone sees the secret word except one; find them. 3–8 players, one phone passed round */
{
const K=KG,TALK=180;
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#4c2c86"/><g><circle cx="34" cy="58" r="15" fill="#ed2024"/><circle cx="62" cy="52" r="15" fill="#febd11"/><circle cx="98" cy="52" r="15" fill="#3fbf62"/><circle cx="126" cy="58" r="15" fill="#3a8dde"/></g>'+
 '<rect x="20" y="70" width="120" height="30" rx="10" fill="#3a2366"/><rect x="58" y="10" width="44" height="30" rx="8" fill="#fff8ec"/><text x="80" y="33" text-anchor="middle" font-size="22" font-weight="900" font-family="Kufi,sans-serif" fill="#ed2024">؟</text><path d="M74 40 80 48 86 40Z" fill="#fff8ec"/>'+
 '<g fill="#1d2f22"><circle cx="30" cy="56" r="2"/><circle cx="38" cy="56" r="2"/><circle cx="58" cy="50" r="2"/><circle cx="66" cy="50" r="2"/><circle cx="94" cy="50" r="2"/><circle cx="102" cy="50" r="2"/><circle cx="122" cy="56" r="2"/><circle cx="130" cy="56" r="2"/></g></svg>';
K.games.push({id:'imposter',cat:'word',tc:'#5b3fa0',title:'کێ نزانیت؟',min:3,max:8,cpu:false,pass:true,art:ART,
 opts:[{k:'cat',t:'جۆرێ پەیڤان',v:[['all','هەمی']].concat(Object.keys(K.WORDS).map(k=>[k,K.WORDS[k].t]))}],
 rules:'مۆبایل دەست ب دەست دگەڕیت و هەر ئێک ب نهێنی پەیڤەکێ دبینیت؛ ب تنێ ئێک ژ هەوە پەیڤێ نابینیت و نزانیت! پاشی ب نۆرە هەر ئێک تشتەکی کورت دەربارەی پەیڤێ دبێژیت، بێی کو پەیڤێ ب خۆ بێژیت. یێ نزانیت دڤێت خۆ ڤەشێریت. ل دویماهیێ پێکڤە دەنگ بدەن کا کێ نزانیت. ئەگەر هەوە دیت، ئەو دشێت پەیڤێ تەخمین بکەت دا هێشتا ببەت.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,cat=cfg.opts&&cfg.opts.cat||'all',dead={v:false};
  const pool=cat==='all'||!K.WORDS[cat]?K.allWords():K.WORDS[cat].w.map(w=>[w,cat]);
  const [word,wc]=K.pick(pool),fake=K.rand(P),first=K.rand(P);
  let tm=0,left=TALK,vote=-1;
  area.innerHTML='<div class="imp" aria-live="polite"></div>';const box=area.firstChild;
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const who=i=>'<div class="who">'+K.icon(ps[i].ci,'ic big')+'<b>'+esc(ps[i].name)+'</b></div>';
  const btn=(id,t,cls)=>'<button class="btn big '+(cls||'')+'" id="'+id+'">'+t+'</button>';
  const on=(id,f)=>{const b=document.getElementById(id);if(b)b.addEventListener('click',()=>{if(!dead.v)f()})};
  api.chips(null,-1);
  function pass(i){api.chips(null,i);api.status('پەیڤ دیتن: '+K.kd(i)+' / '+K.kd(P));
   box.innerHTML='<p class="mut">مۆبایلێ بدە</p>'+who(i)+'<p class="mut">بلا کەسێ دی تەماشە نەکەت!</p>'+btn('im-see','ئەز '+esc(ps[i].name)+' م — پەیڤێ نیشانم بدە');
   on('im-see',()=>see(i))}
  function see(i){K.sfx('tap');
   box.innerHTML=(i===fake?'<div class="card2 fk"><small>تو</small><b>نزانی! 🤫</b><small>جۆر: '+K.WORDS[wc].t+'</small></div><p class="mut">خۆ ئاشکرا نەکە. گوهـ بدە یێن دی و وەسا بکە کو تو دزانی.</p>':
    '<div class="card2"><small>پەیڤ</small><b>'+esc(word)+'</b><small>جۆر: '+K.WORDS[wc].t+'</small></div><p class="mut">پەیڤێ ب بیر بینە و بۆ کەسێ نەبێژە.</p>')+
    btn('im-ok',i<P-1?'باشە، ڤەشێرە و بدە یێ دی':'باشە، ڤەشێرە');
   on('im-ok',()=>{if(i<P-1)pass(i+1);else talk()})}
  function talk(){api.chips(null,first);api.status('ئاخفتن');left=TALK;
   box.innerHTML='<p class="mut">هەمیان پەیڤ دیت. مۆبایلێ ل ناڤەڕاستێ دانێن.</p>'+who(first)+'<p>دەست پێ دکەت. ب نۆرە هەر ئێک تشتەکێ کورت دەربارەی پەیڤێ بێژیت — نە پەیڤ ب خۆ! پاشی پسیاران ژ ئێکودوو بکەن.</p><div class="clock" id="im-t"></div>'+btn('im-v','دەنگدان');
   const t=document.getElementById('im-t'),upd=()=>{t.textContent=K.kd(Math.floor(left/60)+':'+String(left%60).padStart(2,'0'));t.classList.toggle('end',left<=0)};upd();
   clearInterval(tm);tm=setInterval(()=>{if(dead.v)return;if(left>0){left--;upd();if(left===0){K.sfx('down');api.status('دەم ب دویماهی هات — دەنگ بدەن!')}}},1000);
   on('im-v',voteUI)}
  function voteUI(){clearInterval(tm);api.chips(null,-1);api.status('دەنگدان');vote=-1;
   box.innerHTML='<p><b>پێکڤە بڕیار بدەن: کێ نزانیت؟</b></p><div class="vg">'+ps.map((p,i)=>'<button class="vb" data-i="'+i+'" style="--pc:'+K.COL[p.ci].c+'">'+K.icon(p.ci)+'<span>'+esc(p.name)+'</span></button>').join('')+'</div>'+btn('im-go','ئەڤە بوو!')+'';
   const go=document.getElementById('im-go');go.disabled=true;
   box.querySelector('.vg').addEventListener('click',e=>{const b=e.target.closest('.vb');if(!b)return;vote=+b.dataset.i;box.querySelectorAll('.vb').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));go.disabled=false});
   on('im-go',()=>{if(vote>=0)reveal()})}
  function reveal(){const caught=vote===fake;K.sfx(caught?'good':'bad');
   if(!caught){finish([fake],esc(ps[vote].name)+' دزانی! یێ نەدزانی '+esc(ps[fake].name)+' بوو.',false);return}
   const opts=K.shuffle([word].concat(K.shuffle((K.WORDS[wc]?K.WORDS[wc].w:pool.map(x=>x[0])).filter(w=>w!==word)).slice(0,5)));
   api.chips(null,fake);api.status('دوماهیک دەلیڤە');
   box.innerHTML='<p>هەوە دیت! 👏</p>'+who(fake)+'<p>نەدزانی. لێ هێشتا دشێت ببەت: <b>'+esc(ps[fake].name)+'</b>، تو دبێژی پەیڤ چ بوو؟</p><div class="vg">'+opts.map((w,k)=>'<button class="vb w" data-k="'+k+'">'+esc(w)+'</button>').join('')+'</div>';
   box.querySelector('.vg').addEventListener('click',e=>{const b=e.target.closest('.vb');if(!b||dead.v)return;const ok=opts[+b.dataset.k]===word;
    if(ok)finish([fake],esc(ps[fake].name)+' پەیڤ تەخمین کر!',true);else finish(ps.map((p,i)=>i).filter(i=>i!==fake),'پەیڤ نەزانی — هەوە بر!',true)})}
  function finish(win,msg,caught){api.chips(null,-1);
   box.innerHTML='<div class="card2"><small>پەیڤ</small><b>'+esc(word)+'</b><small>یێ نەدزانی: '+esc(ps[fake].name)+'</small></div><p>'+msg+'</p>';
   api.status(win.length===1?esc(ps[win[0]].name)+' بر':'هەوە بر');
   api.over(win,win.length===1?'سەرکەفتن بۆ '+ps[win[0]].name+'!':'یێن دزانی بر!');
   setTimeout(()=>{if(!dead.v)api.chips(null,-1)},800)}
  pass(0);
  return{destroy(){dead.v=true;clearInterval(tm)}}}});
}
