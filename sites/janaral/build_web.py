"""Build the Janaral website into web/ (run: python3 -I build_web.py [--reset-data]).

web/index.html   from web_template.html, with the 120 cards embedded
web/data.js      the content Janaral edits: decks, posts, emotes (kept unless --reset-data)
web/functions/   Cloudflare Pages Functions for /api/* (needs the CR_API_KEY secret in Cloudflare)
web/img/         card pictures, emotes, emote stickers (img/stickers), and the game UI art (img/ui) from the royale-montage skill assets
Open index.html?admin to edit; "داگرتنی data.js" downloads the new data.js to upload in place of the old one.
web/ is copied into the n-fxy/janaral repo (served by Cloudflare Pages at https://janaral.pages.dev). Take data.js from that repo before rebuilding.
"""
import hashlib, json, os, shutil, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
CR = os.path.join(HERE, "..", "..", ".claude", "skills", "royale-montage", "assets")
SITE = "https://janaral.pages.dev/"
DESC = "تەشکیل، ئیمۆجی، هەواڵ و گیڤئەوەییەکانی کلاش ڕۆیاڵ لە Janaral: تەشکیلەکە بە یەک کلیک یان بە QR کۆد بخەرە ناو یارییەکەت."

cards = json.load(open(os.path.join(HERE, "cards_slim.json")))
cards_json = json.dumps({"list": cards, "img": {c["k"]: "img/cards/" + c["k"] + ".webp" for c in cards}},
                        ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
def sticker_hash():
    """8 hex digits that change whenever a sticker file changes: the download links carry it (?v=) past the 7-day cache"""
    h = hashlib.sha1()
    d = os.path.join(HERE, "assets", "stickers")
    for f in sorted(os.listdir(d)):
        h.update(f.encode())
        h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()[:8]


page = open(os.path.join(HERE, "web_template.html"), encoding="utf-8").read()
page = (page.replace("__CARDS__", '<script type="application/json" id="cards">' + cards_json + "</script>")
            .replace("__SITE__", SITE).replace("__DESC__", DESC)
            # emotes that have a GIF and a key-colour video for Instagram/TikTok (make_stickers.py)
            .replace("__STKV__", json.dumps(sorted(f[:-4] for f in os.listdir(os.path.join(HERE, "assets", "stickers")) if f.endswith(".mp4"))))
            .replace("__STKH__", sticker_hash()))
assert "__" not in page.replace("__proto__", ""), "unfilled placeholder"
os.makedirs(WEB, exist_ok=True)
open(os.path.join(WEB, "index.html"), "w", encoding="utf-8").write(page)
open(os.path.join(WEB, ".nojekyll"), "w").close()

crown = page.split("const CROWN='", 1)[1].split("';", 1)[0]
open(os.path.join(WEB, "favicon.svg"), "w", encoding="utf-8").write(
    crown.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1).replace(' aria-hidden="true"', ""))

# stickers (make_stickers.py): 512x512 WebP + PNG of every emote, GIF + MP4 of the animated ones
for sub_dir in ("cards", "emotes", "stickers"):
    dst = os.path.join(WEB, "img", sub_dir)
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(os.path.join(HERE, "assets", sub_dir)):
        if f != "cr_logo.webp":
            shutil.copy2(os.path.join(HERE, "assets", sub_dir, f), os.path.join(dst, f))

# Cloudflare Pages Functions (/api/*: account lookup, clans, cards, automatic meta decks).
# They read the Clash Royale API key from the Cloudflare secret CR_API_KEY; _routes.json keeps
# every other path static so it never spends a Function call.
shutil.copytree(os.path.join(HERE, "functions"), os.path.join(WEB, "functions"), dirs_exist_ok=True)
json.dump({"version": 1, "include": ["/api/*"], "exclude": []}, open(os.path.join(WEB, "_routes.json"), "w"))

# chest pictures for the account page's upcoming chests
CHESTS = {"silver": "chest_silver", "gold": "chest_gold", "giant": "chest_giant", "magical": "chest_magical", "epic": "chest_epic",
          "legendary": "chest_legendary", "megalightning": "chest_megalightning", "lightning": "chest_lightning",
          "supermagical": "chest_supermagical", "royalwild": "chest_royalwild", "crown": "chest_crown", "king": "chest_king",
          "kinglegendary": "chest_kinglegendary", "fortune": "chest_fortune", "wooden": "chest_wooden",
          "crate_small": "gold_crate_small", "crate": "gold_crate", "crate_big": "gold_crate_big"}
os.makedirs(os.path.join(WEB, "img", "chests"), exist_ok=True)
for name, src in CHESTS.items():
    im = Image.open(os.path.join(CR, "cr", src + ".png")).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox() or (0, 0) + im.size)
    im.thumbnail((112, 112))
    im.save(os.path.join(WEB, "img", "chests", name + ".webp"), "WEBP", quality=88, method=6)

# game UI art: (output name, source, max size, crop box as fractions or None)
UI = [("home", "cr/tower_king_blue.png", 128, None), ("decks", "cr/wild_legendary.png", 128, None),
      ("emotes", "cr/emote_king_laugh.png", 128, None), ("news", "cr/chest_crown.png", 128, None),
      ("cards", "cr/book_of_books.png", 128, None), ("build", "cr/golden_elixir.png", 128, None),
      ("account", "cr/trophy.png", 128, None), ("evo", "cr/evo_shard.png", 64, None),
      ("meta", "cr/wild_champion.png", 128, None),
      ("chest", "cr/chest_magical.png", 320, None), ("queen", "cr/chr_archer_queen.png", 420, None),
      ("hero", "cr_bg/royales_9th_birthday.jpg", 1080, (0, 0.06, 1, 0.62))]
os.makedirs(os.path.join(WEB, "img", "ui"), exist_ok=True)
for name, src, size, box in UI:
    im = Image.open(os.path.join(CR, src))
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if box:
        w, h = im.size
        im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    im.thumbnail((size, size) if not box else (size, 10000))
    im.save(os.path.join(WEB, "img", "ui", name + ".webp"), "WEBP", quality=78 if box else 90, method=6)

data_path = os.path.join(WEB, "data.js")
if "--reset-data" in sys.argv or not os.path.exists(data_path):
    sys.argv = [sys.argv[0]]
    # reuse build.py's sample deck, sample post and Sorani emote names (the part before it writes index.html)
    exec(open(os.path.join(HERE, "build.py"), encoding="utf-8").read().split("j = lambda")[0])
    names = json.load(open(os.path.join(HERE, "emotes.json"), encoding="utf-8"))  # [{k, n}] in display order
    emotes = [{"id": "e%02d" % i, "name": e["n"], "url": "img/emotes/" + e["k"] + ".webp"} for i, e in enumerate(names)]
    data = {"v": 1, "updated": "", "decks": state["decks"], "posts": state["posts"], "emotes": emotes}
    open(data_path, "w", encoding="utf-8").write("window.JANARAL=" + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
print("web/index.html", len(page) // 1024, "KB")
