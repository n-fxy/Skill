/* پەیڤا ڤەشارتی — guess the hidden word letter by letter before the flower loses its petals; 1–4 players */
{
const K=KG,MAX=7;
const AB='ئ ا ب پ ت ج چ ح خ د ر ڕ ز ژ س ش ع غ ف ڤ ق ک گ ل ڵ م ن ه ە و ۆ ی ێ'.split(' ');
const norm=s=>String(s||'').replace(/ه‌/g,'ە').replace(/[‌‍ـً-ٟ]/g,'').replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/ة/g,'ە').replace(/ھ/g,'ه').replace(/أ|إ|آ/g,'ا').replace(/\s+/g,' ').trim();
const okWord=w=>w.length>=2&&w.length<=16&&[...w].every(ch=>ch===' '||AB.includes(ch))&&/[^ ]/.test(w);
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#be3d7a"/><path d="M50 96V58" stroke="#3f9a4f" stroke-width="4"/><path d="M50 80C40 72 32 74 28 80 36 84 44 84 50 80Z" fill="#3f9a4f"/>'+
 '<g fill="#fff8ec"><circle cx="50" cy="30" r="9"/><circle cx="62" cy="38" r="9"/><circle cx="58" cy="52" r="9"/><circle cx="42" cy="52" r="9"/><circle cx="38" cy="38" r="9"/></g><circle cx="50" cy="42" r="7" fill="#febd11"/>'+
 '<g fill="#fff8ec"><rect x="80" y="56" width="14" height="3" rx="1.5"/><rect x="98" y="56" width="14" height="3" rx="1.5"/><rect x="116" y="56" width="14" height="3" rx="1.5"/><rect x="134" y="56" width="14" height="3" rx="1.5"/></g>'+
 '<text x="105" y="50" text-anchor="middle" font-size="18" font-weight="900" font-family="Kufi,sans-serif" fill="#fff8ec">ک</text><text x="141" y="50" text-anchor="middle" font-size="18" font-weight="900" font-family="Kufi,sans-serif" fill="#fff8ec">و</text></svg>';
const PET=[[50,22],[64,28],[68,43],[60,56],[40,56],[32,43],[36,28]];
const flower=n=>'<svg class="flw" viewBox="0 0 100 120" aria-hidden="true"><path d="M50 118V60" stroke="#3f9a4f" stroke-width="5"/><path d="M50 96C38 86 28 88 22 96 32 101 42 101 50 96Z" fill="#3f9a4f"/><path d="M50 86C62 76 72 78 78 86 68 91 58 91 50 86Z" fill="#3f9a4f"/>'+
 PET.map((p,k)=>'<circle class="pt'+(k<MAX-n?'':' off')+'" cx="'+p[0]+'" cy="'+p[1]+'" r="11" fill="#e2588f"/>').join('')+'<circle cx="50" cy="40" r="10" fill="#febd11"/>'+(n>=MAX?'<path d="M45 38h2M53 38h2M45 46q5-3 10 0" stroke="#1d2f22" stroke-width="1.6" fill="none" stroke-linecap="round"/>':'<path d="M45 37h2M53 37h2M45 43q5 4 10 0" stroke="#1d2f22" stroke-width="1.6" fill="none" stroke-linecap="round"/>')+'</svg>';
K.games.push({id:'hangman',cat:'word',tc:'#be3d7a',title:'پەیڤا ڤەشارتی',min:1,max:4,cpu:false,pass:true,art:ART,
 rules:'پەیڤەکا ڤەشارتی هەیە. پیتان ئێک ب ئێک هەلبژێرە. هەر پیتەکا خەلەت بەلگەکێ ژ گولێ دوەرینیت؛ ئەگەر هەر '+K.kd(MAX)+' بەلگ وەریان، تە دۆڕاند. ب تنێ: کۆمپیوتەر پەیڤێ هەلدبژێریت. ب ٢–٤ کەسان: ب نۆرە ئێک پەیڤەکێ ب نهێنی دنڤیسیت و یێن دی پێکڤە تەخمین دکەن.',
 start(area,cfg,api){
  const ps=cfg.players,P=ps.length,setter=P>1?cfg.round%P:-1,dead={v:false};
  const pool=K.allWords().filter(x=>okWord(x[0]));
  let word='',hint='',used=new Set(),miss=0,done=false;
  area.innerHTML='<div class="hm"></div>';const box=area.firstChild;
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const guessers=()=>ps.map((p,i)=>i).filter(i=>i!==setter);
  api.chips(null,setter);
  function ask(){api.status('نۆرا '+ps[setter].name+' یە پەیڤەکێ دانیت',ps[setter].ci);
   box.innerHTML='<p class="mut">مۆبایلێ بدە</p><div class="who">'+K.icon(ps[setter].ci,'ic big')+'<b>'+esc(ps[setter].name)+'</b></div><p class="mut">بلا یێن دی تەماشە نەکەن!</p><button class="btn big" id="hm-me">ئەز ئامادەمە</button>';
   document.getElementById('hm-me').addEventListener('click',()=>{if(!dead.v)enter()})}
  function enter(){
   box.innerHTML='<p><b>پەیڤەکێ بنڤیسە</b></p><input class="inp" id="hm-in" maxlength="16" autocomplete="off" autocorrect="off" spellcheck="false" aria-label="پەیڤا ڤەشارتی" style="font-size:22px;text-align:center"><p class="mut" id="hm-err" style="min-height:1.6em"></p><input class="inp" id="hm-h" maxlength="20" placeholder="ئاماژە (بۆ نموونە: فێقی) — ب دلێ خۆ" aria-label="ئاماژە"><div class="row" style="justify-content:center;margin-top:12px"><button class="btn big" id="hm-ok">باشە</button><button class="btn gh" id="hm-rnd">پەیڤەکا ب هەلکەفت</button></div>';
   const inp=document.getElementById('hm-in'),err=document.getElementById('hm-err');inp.type='password';
   const tog=document.createElement('button');tog.className='btn gh';tog.textContent='نیشان بدە';tog.style.marginTop='8px';inp.after(tog);
   tog.addEventListener('click',()=>{inp.type=inp.type==='password'?'text':'password';tog.textContent=inp.type==='password'?'نیشان بدە':'ڤەشێرە'});
   document.getElementById('hm-ok').addEventListener('click',()=>{const w=norm(inp.value);if(!okWord(w)){err.textContent='ب تنێ پیتێن کوردی (٢ تا ١٦ پیت)';K.sfx('bad');return}word=w;hint=K.clean(document.getElementById('hm-h').value);handBack()});
   document.getElementById('hm-rnd').addEventListener('click',()=>{const x=K.pick(pool);word=x[0];hint=K.WORDS[x[1]].t;handBack()});
   inp.focus()}
  function handBack(){K.sfx('tap');
   box.innerHTML='<p>پەیڤ ئامادەیە!</p><p class="mut">نوکە مۆبایلێ بدە '+guessers().map(i=>esc(ps[i].name)).join(' و ')+'</p><button class="btn big" id="hm-go">دەست پێ بکەن</button>';
   document.getElementById('hm-go').addEventListener('click',()=>{if(!dead.v)play()})}
  function play(){done=false;miss=0;used=new Set();
   box.innerHTML='<div class="flwr"></div><div class="hint mut"></div><div class="slots" dir="rtl"></div><div class="kb">'+AB.map(ch=>'<button data-c="'+ch+'">'+ch+'</button>').join('')+'</div>';
   box.querySelector('.hint').textContent=hint?'ئاماژە: '+hint:'';
   box.querySelector('.kb').addEventListener('click',e=>{const b=e.target.closest('button');if(b&&!b.disabled)guess(b.dataset.c)});
   draw()}
  function draw(){
   box.querySelector('.flwr').innerHTML=flower(miss);
   box.querySelector('.slots').innerHTML=[...word].map(ch=>ch===' '?'<i class="sp"></i>':'<span class="sl'+(used.has(ch)||done?' on':'')+(done&&!used.has(ch)?' miss':'')+'">'+(used.has(ch)||done?ch:'')+'</span>').join('');
   box.querySelectorAll('.kb button').forEach(b=>{const c=b.dataset.c,u=used.has(c);b.disabled=u||done;b.className=u?(word.includes(c)?'ok':'no'):''});
   api.status(done?'':'بەلگێن مایی: '+K.kd(MAX-miss))}
  function guess(c){if(done||used.has(c))return;used.add(c);
   if(word.includes(c))K.sfx('good');else{miss++;K.sfx('bad')}
   const solved=[...word].every(ch=>ch===' '||used.has(ch)),lost=miss>=MAX;
   if(solved||lost){done=true;draw();
    const gw=P===1?[0]:guessers();
    if(solved){api.status('ئافەرین! پەیڤ دیت');api.over(gw,P===1?'تە پەیڤ دیت! پیرۆزە':'هەوە پەیڤ دیت!')}
    else{api.status('پەیڤ «'+word+'» بوو');api.over(P===1?[]:[setter],P===1?'گول ڕووت بوو! پەیڤ «'+word+'» بوو':'سەرکەفتن بۆ '+ps[setter].name+'!')}
    return}
   draw()}
  if(P===1){const x=K.pick(pool);word=x[0];hint=K.WORDS[x[1]].t;play()}else ask();
  return{destroy(){dead.v=true}}}});
}
