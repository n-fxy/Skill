"""Build the standalone website in web/ from template.html (run: python3 -I build_web.py [--reset-data]).

web/index.html   the page (cards embedded, CSS and app code from template.html, made static)
web/data.js      the content Janaral edits: decks, posts, emotes (kept unless --reset-data)
web/img/         card and emote pictures
Open web/index.html?admin to edit; "داگرتنی data.js" downloads the new data.js to upload in place of the old one.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
cards = json.load(open(os.path.join(HERE, "cards_slim.json")))
src = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()

css = re.search(r'<style id="css">.*?</style>', src, re.S).group(0)
fonts = "\n".join(re.findall(r'<link [^>]*>', src))
js = re.search(r'<script id="appjs">\n(.*?)</script>', src, re.S).group(1)


def sub(old, new, count=1):
    global js
    n = js.count(old)
    assert n == count, (n, old[:60])
    js = js.replace(old, new)


sub("""const safeUrl=u=>{u=String(u||'').trim();return (/^https:\\/\\//i.test(u)||/^\\/_blob\\//.test(u))?u:''};""",
    """const safeUrl=u=>{u=String(u||'').trim();return (/^https:\\/\\//i.test(u)||/^img\\/[\\w\\/.-]+$/.test(u)||/^data:image\\/(png|jpeg|gif|webp);base64,[\\w+\\/=]+$/.test(u))?u:''};""")
sub("""const ORIG=$('#state').textContent;
let S=JSON.parse(ORIG);
let edit=false,dirty=0,canEdit=false,art=null,assets=null,confirmDel=null,qrOpen={},msg='';""",
    """const DATA=window.JANARAL||{v:1,decks:[],posts:[],emotes:[]};
const ORIG=JSON.stringify(DATA);
const ADMIN=/(^|[?&#])admin\\b/.test(location.search.slice(1)+'#'+location.hash.slice(1));
const DKEY='janaral-draft';
const store={get(){try{return JSON.parse(localStorage.getItem(DKEY)||'null')}catch(e){return null}},set(v){try{localStorage.setItem(DKEY,JSON.stringify(v))}catch(e){}},del(){try{localStorage.removeItem(DKEY)}catch(e){}}};
let S=JSON.parse(ORIG);
if(ADMIN){const d=store.get();if(d&&d.state&&d.state.updated&&d.state.updated===DATA.updated)store.del();else if(d&&d.state&&d.from===(DATA.updated||''))S=d.state;else store.del()}
let edit=false,canEdit=ADMIN,confirmDel=null,qrOpen={},msg='';
const isDirty=()=>JSON.stringify(S)!==ORIG;
function changed(){store.set({from:DATA.updated||'',state:S});msg=''}""")
sub("dirty++;", "changed();", 4)
sub("""(dirty||msg?'<div class="savebar"><b>'+(msg?esc(msg):dirty+' گۆڕانکاری پاشەکەوت نەکراوە')+'</b>'+(dirty?""",
    """(isDirty()||msg?'<div class="savebar"><b>'+(msg?esc(msg):'گۆڕانکاری هەیە کە هێشتا بڵاو نەکراوەتەوە')+'</b>'+(isDirty()?""")
sub("پاشەکەوتکردن و بڵاوکردنەوە", "داگرتنی data.js")
sub("S=JSON.parse(ORIG);dirty=0;msg='';render()", "S=JSON.parse(ORIG);store.del();msg='';render()")
sub("""if(!assets){$('#eerr').textContent='بارکردنی وێنە لێرە بەردەست نییە.';return}
  try{$('#eerr').textContent='بار دەکرێت…';const r=await assets.upload(f);S.emotes.push({id:uid(),name:$('#ename').value.trim(),url:r.url});""",
    """
  try{$('#eerr').textContent='ئامادە دەکرێت…';const url=await fileUrl(f,240);S.emotes.push({id:uid(),name:$('#ename').value.trim(),url});""")
sub("""if(!assets)throw{message:'بارکردنی وێنە لێرە بەردەست نییە.'};$('#perr').textContent='بار دەکرێت…';img=(await assets.upload(f)).url""",
    """$('#perr').textContent='ئامادە دەکرێت…';img=await fileUrl(f,900)""")
i, k = js.index("const RESET="), js.index("render();\n(async()=>")
js = js[:i] + r"""function fileUrl(f,max){return new Promise((ok,no)=>{if(!/^image\/(png|jpeg|gif|webp)$/.test(f.type))return no({message:'تەنها وێنەی PNG، JPG، GIF یان WEBP.'});
 const rd=new FileReader();rd.onerror=()=>no({message:'وێنەکە نەخوێندرایەوە.'});
 rd.onload=()=>{const raw=rd.result;
  if((f.type==='image/gif'||f.type==='image/webp')&&f.size<=1200000)return ok(raw);
  const im=new Image();im.onerror=()=>no({message:'وێنەکە نەخوێندرایەوە.'});
  im.onload=()=>{const s=Math.min(1,max/Math.max(im.width,im.height));const c=document.createElement('canvas');c.width=Math.round(im.width*s);c.height=Math.round(im.height*s);c.getContext('2d').drawImage(im,0,0,c.width,c.height);ok(c.toDataURL('image/webp',.85))};
  im.src=raw};
 rd.readAsDataURL(f)})}
function save(){S.updated=new Date().toISOString();
 const txt='window.JANARAL='+JSON.stringify(S,null,1)+';\n';
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:'text/javascript'}));a.download='data.js';document.body.appendChild(a);a.click();a.remove();
 store.set({from:DATA.updated||'',state:S});
 msg='data.js داگیرا. لە GitHub بیخە شوێنی data.js ی کۆن (Add file ← Upload files)؛ دوای خولەکێک ماڵپەڕەکە نوێ دەبێتەوە.';render()}
render();
}
"""
assert "assets" not in js and "art." not in js and "dirty" not in js, "leftover artifact code"

CROWN = re.search(r"const CROWN='(<svg.*?</svg>)';", js).group(1)
RESET = "img{max-width:100%}[hidden]{display:none!important}"
cards_json = json.dumps({"list": cards, "img": {c["k"]: "img/cards/" + c["k"] + ".webp" for c in cards}},
                        ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
SITE = "https://n-fxy.github.io/janaral/"
DESC = "تەشکیل، ئیمۆجی، هەواڵ و گیڤئەوەییەکانی کلاش ڕۆیاڵ لە Janaral: تەشکیلەکە بە یەک کلیک یان بە QR کۆد بخەرە ناو یارییەکەت."
page = f"""<!doctype html>
<html lang="ckb" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Janaral | تەشکیل و ئیمۆجیی کلاش ڕۆیاڵ</title>
<meta name="description" content="{DESC}">
<meta name="theme-color" content="#0b1533">
<meta property="og:type" content="website">
<meta property="og:title" content="Janaral | کلاش ڕۆیاڵ">
<meta property="og:description" content="{DESC}">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}img/og.png">
<link rel="canonical" href="{SITE}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
{fonts}
{css.replace('<style id="css">', '<style id="css">' + RESET, 1)}
</head>
<body>
<script type="application/json" id="cards">{cards_json}</script>
<div id="app" dir="rtl" lang="ckb"><div class="band"><div class="wrap"><h1>Janaral</h1><p class="lead">تەشکیل، ئیمۆجی و هەواڵی کلاش ڕۆیاڵ</p></div></div></div>
<script src="vendor/qrcode.min.js"></script>
<script src="data.js"></script>
<script id="appjs">
{js}</script>
</body>
</html>
"""
os.makedirs(WEB, exist_ok=True)
open(os.path.join(WEB, "index.html"), "w", encoding="utf-8").write(page)
open(os.path.join(WEB, ".nojekyll"), "w").close()
open(os.path.join(WEB, "favicon.svg"), "w", encoding="utf-8").write(CROWN.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1))

for sub_dir in ("cards", "emotes"):
    dst = os.path.join(WEB, "img", sub_dir)
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(os.path.join(HERE, "assets", sub_dir)):
        if f != "cr_logo.webp":
            shutil.copy2(os.path.join(HERE, "assets", sub_dir, f), os.path.join(dst, f))

data_path = os.path.join(WEB, "data.js")
if "--reset-data" in sys.argv or not os.path.exists(data_path):
    sys.argv = [sys.argv[0]]
    # reuse build.py's sample deck, sample post and Sorani emote names (the part before it writes index.html)
    exec(open(os.path.join(HERE, "build.py"), encoding="utf-8").read().split("j = lambda")[0])
    emotes = [{"id": "e%02d" % i, "name": n, "url": "img/emotes/" + k + ".webp"} for i, (k, n) in enumerate(NAMES.items())]
    data = {"v": 1, "updated": "", "decks": state["decks"], "posts": state["posts"], "emotes": emotes}
    open(data_path, "w", encoding="utf-8").write("window.JANARAL=" + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
print("web/index.html", len(page) // 1024, "KB")
