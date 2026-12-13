"""Build index.html from template.html + card data + state (run with: python3 -I build.py [urls.json])."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
cards = json.load(open(os.path.join(HERE, "cards_slim.json")))
urls = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else {}
img = {c["k"]: urls.get("cards/" + c["k"] + ".webp", "") for c in cards}
byk = {c["k"]: c["id"] for c in cards}
NAMES = {"emote_barbarian_hype": "باربەری سەرسام", "emote_barbarian_king": "باربەر و پاشا",
         "emote_barbarian_laugh": "باربەری پێکەنین", "emote_barbarian_scream": "باربەری هاوار",
         "emote_barbarian_wink": "باربەری چاوداگرتن", "emote_goblin_cool": "گۆبلینی شاز",
         "emote_goblin_cry": "گۆبلینی گریان", "emote_goblin_fine": "هەموو شتێک باشە",
         "emote_goblin_laugh": "گۆبلینی پێکەنین", "emote_goblin_smirk": "گۆبلینی زیرەک",
         "emote_hog_confused": "هۆگ ڕایدەری سەرگەردان", "emote_king_crown": "پاشای تاجدار",
         "emote_king_cry": "پاشای گریان", "emote_king_gray": "پاشای خەمبار", "emote_king_happy": "پاشای دڵخۆش",
         "emote_king_hmm": "پاشا بیر دەکاتەوە", "emote_king_laugh_big": "پاشای پێکەنین",
         "emote_king_tears": "پاشای فرمێسک", "emote_king_thumbs": "پاشا: باشە", "emote_king_trophy": "پاشای براوە",
         "emote_mega_knight_thumbs": "مێگا نایت: باشە", "emote_princess_sad": "پرنسێسی خەمبار",
         "emote_sad_cry": "گریانی گەورە", "emote_skeleton_love": "ئێسکەپەیکەری عاشق",
         "emote_skeleton_sword": "ئێسکەپەیکەری شمشێر"}
emotes = []
for i, (k, n) in enumerate(NAMES.items()):
    u = urls.get("emotes/" + k + ".webp")
    if u:
        emotes.append({"id": "e%02d" % i, "name": n, "url": u})
deck = [byk[k] for k in ["archer-queen", "hog-rider", "musketeer", "valkyrie", "the-log", "fireball", "ice-spirit", "cannon"]]
state = {"v": 1,
         "decks": [{"id": "s1", "name": "ئیڤۆڵوشنی ئارچەر کوین و هۆگ", "tag": "هێرش", "sample": True,
                    "note": "ئەمە تەنها نموونەیە بۆ ئەوەی ببینیت تەشکیل چۆن دەردەکەوێت؛ بیسڕەوە و تەشکیلی خۆت زیاد بکە.",
                    "cards": deck, "link": "", "at": "2026-12-13"}],
         "posts": [{"id": "p1", "type": "news", "sample": True, "title": "بەخێربێن بۆ ماڵپەڕی Janaral",
                    "text": "لێرە تەشکیل، ئیمۆجی، هەواڵ و گیڤئەوەییەکانی کلاش ڕۆیاڵ دەبینیت.",
                    "img": "", "link": "https://www.youtube.com/@janaral_cr", "at": "2026-12-13"}],
         "emotes": emotes}
j = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
t = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
t = t.replace("__CARDS__", '<script type="application/json" id="cards">' + j({"list": cards, "img": img}) + "</script>")
t = t.replace("__STATE__", '<script type="application/json" id="state">' + j(state) + "</script>")
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(t)
print("index.html", len(t) // 1024, "KB; card images:", sum(1 for v in img.values() if v), "emotes:", len(emotes))
