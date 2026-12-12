/* سێ ب سێ — three in a row on a 3×3 board; 1–2 players */
{
const K=KG,L=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
const ART='<svg viewBox="0 0 160 100"><rect width="160" height="100" fill="#2f6fb5"/><g stroke="#fff8ec" stroke-width="5" stroke-linecap="round"><path d="M66 14V86M94 14V86M44 38H116M44 62H116"/></g>'+
 '<use href="#pom" x="45" y="15" width="20" height="20"/><use href="#sun" x="70" y="40" width="20" height="20"/><use href="#pom" x="95" y="65" width="20" height="20"/><use href="#sun" x="95" y="15" width="20" height="20"/></svg>';
const winOf=b=>{for(const l of L)if(b[l[0]]>=0&&b[l[0]]===b[l[1]]&&b[l[1]]===b[l[2]])return l;return null};
function mm(b,me,turn,depth){const w=winOf(b);if(w)return b[w[0]]===me?10-depth:depth-10;if(b.every(v=>v>=0))return 0;
 let best=turn===me?-99:99;for(let k=0;k<9;k++)if(b[k]<0){b[k]=turn;const v=mm(b,me,1-turn,depth+1);b[k]=-1;best=turn===me?Math.max(best,v):Math.min(best,v)}return best}
K.games.push({id:'ttt',cat:'board',tc:'#2f6fb5',title:'سێ ب سێ',min:1,max:2,cpu:true,levels:true,art:ART,
 rules:'نۆرە ب نۆرە نیشانا خۆ (هنار یان ڕۆژ) ل خانەیەکا ڤالا دانێ. یێ پێشی سێ نیشانێن خۆ ل سەر ئێک ڕێزێ (ب درێژی، ب پانی یان ب لاری) دانیت دبەت.',
 start(area,cfg,api){
  const ps=cfg.players;let b=new Array(9).fill(-1),turn=cfg.round%2,done=false,dead=false,tm=0;
  area.innerHTML='<div class="ttt" role="grid" aria-label="تەختێ سێ ب سێ">'+b.map((v,k)=>'<button class="tc" data-k="'+k+'" aria-label="خانەیا '+K.kd(k+1)+'"></button>').join('')+'</div>';
  const cells=Array.from(area.querySelectorAll('.tc'));
  area.firstChild.addEventListener('click',e=>{const c=e.target.closest('.tc');if(c&&!ps[turn].cpu)play(+c.dataset.k)});
  function ui(){cells.forEach((c,k)=>{c.innerHTML=b[k]>=0?K.icon(ps[b[k]].ci):'';c.disabled=done||b[k]>=0||ps[turn].cpu});
   api.chips(null,done?-1:turn);if(!done)api.status(ps[turn].cpu?'کۆمپیوتەر هزر دکەت…':'نۆرا '+ps[turn].name,ps[turn].ci)}
  function play(k){if(done||b[k]>=0)return;b[k]=turn;K.sfx('drop',turn);
   const w=winOf(b);
   if(w){done=true;ui();w.forEach(k=>cells[k].classList.add('win'));api.status(K.winText([turn],ps),ps[turn].ci);api.over([turn]);return}
   if(b.every(v=>v>=0)){done=true;ui();api.status('وەکهەڤ!');api.over([]);return}
   turn=1-turn;ui();if(ps[turn].cpu)tm=setTimeout(()=>{if(!dead)play(think())},450)}
  function think(){const free=b.map((v,k)=>v<0?k:-1).filter(k=>k>=0),lv=cfg.level==null?1:cfg.level,me=turn;
   const find=who=>{for(const k of free){b[k]=who;const w=winOf(b);b[k]=-1;if(w)return k}return -1};
   if(lv===2){let best=-99,bk=free[0];K.shuffle(free).forEach(k=>{b[k]=me;const v=mm(b,me,1-me,1);b[k]=-1;if(v>best){best=v;bk=k}});return bk}
   if(lv===1||Math.random()<.4){let k=find(me);if(k>=0)return k;k=find(1-me);if(k>=0)return k;if(lv===1&&b[4]<0)return 4}
   return K.pick(free)}
  ui();if(ps[turn].cpu)tm=setTimeout(()=>{if(!dead)play(think())},600);
  return{destroy(){dead=true;clearTimeout(tm)}}}});
}
