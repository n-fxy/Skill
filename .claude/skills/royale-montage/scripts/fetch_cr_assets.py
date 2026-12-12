#!/usr/bin/env python3
"""Download Clash Royale game images (chests, Pass Royale, gold, wild cards, towers,
emotes, cards, characters) into the skill's asset pack: assets/cr/<name>.png + manifest.json.

  python3 fetch_cr_assets.py --pack                      # (re)build the default pack
  python3 fetch_cr_assets.py --search "lucky chest"      # list matching files on the CR wiki
  python3 fetch_cr_assets.py --wiki "Hog_Rider_Flex.png" --as emote_hog_flex --kind emote
  python3 fetch_cr_assets.py --card mega_knight          # card art from RoyaleAPI's CDN
  python3 fetch_cr_assets.py --card mega_knight --chr    # character render (RoyaleAPI repo)

Sources: the Clash Royale Fandom wiki (clashroyale.fandom.com, file API) and RoyaleAPI's
public asset repo / CDN (github.com/RoyaleAPI/cr-api-assets). All images are Supercell's;
they are used under Supercell's Fan Content Policy (unofficial fan content, not endorsed
by Supercell). Images are trimmed, scaled to <= 512 px and saved as RGBA PNG.
"""
import argparse
import io
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "assets", "cr"))
WIKI = "https://clashroyale.fandom.com/api.php"
RAPI_RAW = "https://raw.githubusercontent.com/RoyaleAPI/cr-api-assets/master"
RAPI_CDN = "https://cdn.royaleapi.com/static/img"
UA = {"User-Agent": "Mozilla/5.0 (video-montage asset fetch)"}

# name -> (kind, source); source "wiki:<File title>" or "rapi:<path in cr-api-assets>"
PACK = {
    # rewards / currencies
    "pass_royale": ("reward", "wiki:Pass_Royale_Crown_Solo.png"),
    "pass_royale_logo": ("reward", "wiki:Pass_Royale_Icon.png"),
    "gold": ("reward", "wiki:Gold.png"),
    "gold_crate": ("reward", "rapi:chests/chest-plentifulgoldcrate.png"),
    "gold_crate_small": ("reward", "rapi:chests/chest-goldcrate.png"),
    "gold_crate_big": ("reward", "rapi:chests/chest-overflowgoldcrate.png"),
    "magic_coin": ("reward", "wiki:Magic_Coin.png"),
    "gem_icon": ("reward", "wiki:Gem.png"),
    "golden_elixir": ("reward", "wiki:Golden_Elixir.png"),
    "book_of_books": ("reward", "wiki:Book_of_Books.png"),
    "evo_shard": ("reward", "wiki:PEKKAEvoShard.png"),
    "banner_token": ("reward", "wiki:Banner_Token.png"),
    "lucky_drop": ("reward", "wiki:Lucky_Drop.png"),
    "trophy": ("reward", "wiki:Trophy.png"),
    "goblin_trophy": ("reward", "wiki:Goblin_Trophy.png"),
    "wild_common": ("reward", "wiki:Common_Wild_Card.png"),
    "wild_rare": ("reward", "wiki:Rare_Wild_Card.png"),
    "wild_epic": ("reward", "wiki:Epic_Wild_Card.png"),
    "wild_legendary": ("reward", "wiki:Legendary_Wild_Card.png"),
    "wild_champion": ("reward", "wiki:Champion_Wild_Card.png"),
    "wild_elite": ("reward", "wiki:Elite_Wild_Card.png"),
    "token_common": ("reward", "rapi:trade-tokens/tt-common.png"),
    "token_rare": ("reward", "rapi:trade-tokens/tt-rare.png"),
    "token_epic": ("reward", "rapi:trade-tokens/tt-epic.png"),
    "token_legendary": ("reward", "rapi:trade-tokens/tt-legendary.png"),
    # chests
    "lucky_chest": ("chest", "wiki:Common_Lucky_Chest.png"),
    "lucky_chest_magic": ("chest", "wiki:Magic_Lucky_Chest.png"),
    "lucky_chest_frost": ("chest", "wiki:Frostfire_Lucky_Chest.png"),
    "lucky_chest_phantom": ("chest", "wiki:Phantom_Lucky_Chest.png"),
    "lucky_chest_triple": ("chest", "wiki:Triple_Threat_Lucky_Chest.png"),
    "chest_wooden": ("chest", "rapi:chests/chest-wooden.png"),
    "chest_silver": ("chest", "rapi:chests/chest-silver.png"),
    "chest_gold": ("chest", "rapi:chests/chest-gold.png"),
    "chest_magical": ("chest", "rapi:chests/chest-magical.png"),
    "chest_giant": ("chest", "rapi:chests/chest-giant.png"),
    "chest_epic": ("chest", "rapi:chests/chest-epic.png"),
    "chest_legendary": ("chest", "rapi:chests/chest-legendary.png"),
    "chest_supermagical": ("chest", "rapi:chests/chest-supermagical.png"),
    "chest_lightning": ("chest", "rapi:chests/chest-lightning.png"),
    "chest_megalightning": ("chest", "rapi:chests/chest-megalightning.png"),
    "chest_king": ("chest", "rapi:chests/chest-king.png"),
    "chest_kinglegendary": ("chest", "rapi:chests/chest-kinglegendary.png"),
    "chest_royalwild": ("chest", "rapi:chests/chest-royalwild.png"),
    "chest_fortune": ("chest", "rapi:chests/chest-fortune.png"),
    "chest_crown": ("chest", "wiki:Crown_Chest.png"),
    "chest_kings": ("chest", "wiki:King's_Chest.png"),
    # tower skins
    "tower_crown": ("tower", "wiki:Crown_Tower_Skin.png"),
    "tower_king_blue": ("tower", "wiki:King_Tower_Blue.png"),
    "tower_king_red": ("tower", "wiki:King_Tower_Red.png"),
    "tower_princess": ("tower", "wiki:Princesstower.png"),
    "tower_bouncy_bastille": ("tower", "wiki:Bouncy_Bastille_Tower.png"),
    "tower_camouflage": ("tower", "wiki:Camouflage_Castle_Tower.png"),
    "tower_fortress": ("tower", "wiki:Fortress_Tower.png"),
    "tower_furnace": ("tower", "wiki:Furnace_Tower.png"),
    "tower_lunar_lantern": ("tower", "wiki:Lunar_Lantern_Tower.png"),
    "tower_shark_tank": ("tower", "wiki:Shark_Tank_Tower.png"),
    "tower_clashmas": ("tower", "wiki:Clashmas_Tower.png"),
    "tower_rock": ("tower", "wiki:Rock_Tower.png"),
    "tower_logendary": ("tower", "wiki:Log-endary_Tower.png"),
    "tower_barebones": ("tower", "wiki:Barebones_Tower.png"),
    # emotes
    "emote_king_laugh": ("emote", "wiki:King_Hi_hi_hi_Ha.png"),
    "emote_king_gg": ("emote", "wiki:King_GG.png"),
    "emote_king_think": ("emote", "wiki:King_Clap.png"),
    "emote_king_rocket": ("emote", "wiki:King_Rocket_Ride.png"),
    "emote_king_cry": ("emote", "wiki:King_Share_Cry.png"),
    "emote_king_scream": ("emote", "wiki:King_Classic_Icon_Scream.png"),
    "emote_king_angry": ("emote", "wiki:King_Grrr.png"),
    "emote_king_lol": ("emote", "wiki:King_L0L.png"),
    "emote_baby_dragon_yawn": ("emote", "wiki:Baby_Dragon_Evo_Cute_Yawn_Emote.png"),
    "emote_barbarian_scream": ("emote", "wiki:Barbarian_Scream.png"),
    "emote_goblin_cry": ("emote", "wiki:Goblin_Boohoo.png"),
    "emote_hog_flex": ("emote", "wiki:Hog_Rider_Flex.png"),
    "emote_hog_kiss": ("emote", "wiki:Hog_Rider_Kiss.png"),
    "emote_mega_knight_thumbs": ("emote", "wiki:Mega_Knight_Thumbs_Up.png"),
    "emote_pekka_balloons": ("emote", "wiki:PEKKA_with_Balloons.png"),
    "emote_princess_shush": ("emote", "wiki:Princess_Shush.png"),
    "emote_skeleton_dance": ("emote", "wiki:Skeleton_Dancing.png"),
    "emote_goblin_grinch": ("emote", "wiki:Goblin_Grinch.png"),
    "emote_hog_santa": ("emote", "wiki:Hog_Rider_Santa_Sack.png"),
    "emote_king_chess_piece": ("emote", "wiki:King_Chess_Crush.png"),
    "tower_snowman": ("tower", "wiki:Freezey_the_Snowman_Tower.png"),
}
CARDS = ["knight", "archers", "giant", "musketeer", "mini_pekka", "fireball", "arrows", "hog_rider", "valkyrie",
         "baby_dragon", "prince", "witch", "skeleton_army", "pekka", "balloon", "wizard", "golem", "goblin_barrel",
         "mega_knight", "electro_wizard", "princess", "miner", "the_log", "ice_wizard", "lava_hound", "sparky",
         "inferno_dragon", "royal_giant", "zap", "goblin_gang", "bandit", "night_witch", "lumberjack",
         "magic_archer", "ram_rider", "royal_ghost", "golden_knight", "archer_queen", "skeleton_king",
         "mighty_miner", "monk", "little_prince", "goblinstein", "boss_bandit", "electro_giant", "firecracker"]
CHAMPIONS = {"chr_archer_queen": "chr_champions/champion_hires_archer_queen.png",
             "chr_golden_knight": "chr_champions/champion_hires_golden_knight.png",
             "chr_mighty_miner": "chr_champions/champion_hires_mighty_miner_dl.png",
             "chr_skeleton_king": "chr_champions/champion_hires_skeleton_king.png"}
CHARS = ["knight", "archers", "giant", "musketeer", "mini_pekka", "hog_rider", "valkyrie", "baby_dragon", "prince",
         "witch", "pekka", "wizard", "mega_knight", "electro_wizard", "princess", "miner", "royal_giant", "bandit",
         "goblins", "barbarians", "bowler", "ice_spirit", "lumberjack", "night_witch", "magic_archer"]


def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def wiki_url(title):
    q = urllib.parse.urlencode({"action": "query", "titles": "File:" + title, "prop": "imageinfo",
                                "iiprop": "url|size", "format": "json"})
    d = json.loads(get(f"{WIKI}?{q}"))
    for p in d.get("query", {}).get("pages", {}).values():
        ii = p.get("imageinfo")
        if ii:
            return ii[0]["url"]
    raise FileNotFoundError(f"wiki file not found: {title}")


def wiki_search(query):
    q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrnamespace": 6, "gsrsearch": query,
                                "gsrlimit": 50, "prop": "imageinfo", "iiprop": "size", "format": "json"})
    d = json.loads(get(f"{WIKI}?{q}"))
    rows = []
    for p in d.get("query", {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        t = p["title"][5:].replace(" ", "_")
        if t.lower().endswith((".png", ".webp")):
            rows.append((t, ii.get("width"), ii.get("height")))
    return sorted(rows)


def rapi_bytes(path, local_repo=None):
    if local_repo and os.path.exists(os.path.join(local_repo, path)):
        return open(os.path.join(local_repo, path), "rb").read()
    return get(f"{RAPI_RAW}/{path}")


def normalize(data, max_side=512):
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGBA")
    bb = im.getchannel("A").getbbox()
    if bb:
        im = im.crop(bb)
    s = max_side / max(im.width, im.height)
    if s < 1:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return im


def save(name, kind, im, src, manifest):
    os.makedirs(OUT, exist_ok=True)
    fn = f"{name}.png"
    im.save(os.path.join(OUT, fn), optimize=True)
    manifest[name] = {"file": fn, "kind": kind, "w": im.width, "h": im.height, "src": src}
    print(f"  {name:28s} {im.width}x{im.height}  <- {src}")


def load_manifest():
    p = os.path.join(OUT, "manifest.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def write_manifest(m):
    os.makedirs(OUT, exist_ok=True)
    json.dump(dict(sorted(m.items())), open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), indent=1)


def fetch_one(name, kind, src, manifest, local_repo=None):
    try:
        if src.startswith("wiki:"):
            url = wiki_url(src[5:])
            if "/revision/latest" in url:      # let the wiki CDN scale big originals down
                url = url.replace("/revision/latest", "/revision/latest/scale-to-width-down/700")
            data = get(url)
        elif src.startswith("rapi:"):
            try:
                data = rapi_bytes(src[5:], local_repo)
            except Exception:
                data = rapi_bytes(src[5:].replace(".png", "_dl.png"), local_repo)
        elif src.startswith("cdn:"):
            data = get(f"{RAPI_CDN}/{src[4:]}")
        else:
            data = get(src)
        max_side = 300 if kind == "card" else 512
        save(name, kind, normalize(data, max_side), src, manifest)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  !! {name}: {e}", file=sys.stderr)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", action="store_true")
    ap.add_argument("--search")
    ap.add_argument("--wiki")
    ap.add_argument("--card")
    ap.add_argument("--chr", action="store_true", help="with --card: character render instead of card art")
    ap.add_argument("--as", dest="name")
    ap.add_argument("--kind", default="item")
    ap.add_argument("--repo", default=os.environ.get("CR_ASSETS_REPO"),
                    help="local clone of RoyaleAPI/cr-api-assets (faster than raw downloads)")
    a = ap.parse_args()
    if a.search:
        for t, w, h in wiki_search(a.search):
            print(f"{t}  ({w}x{h})")
        return
    m = load_manifest()
    if a.wiki:
        name = a.name or os.path.splitext(a.wiki)[0].lower().replace("-", "_").replace("'", "")
        fetch_one(name, a.kind, "wiki:" + a.wiki, m)
    elif a.card:
        key = a.card.lower().replace(" ", "_").replace("-", "_").replace(".", "")
        if a.chr:
            fetch_one(a.name or f"chr_{key}", "character", f"rapi:chr/{key}.png", m, a.repo)
        else:
            ok = fetch_one(a.name or f"card_{key}", "card", f"rapi:cards-150/{key.replace('_', '-')}.png", m, a.repo)
            if not ok:
                fetch_one(a.name or f"card_{key}", "card", f"cdn:cards-150/{key.replace('_', '-')}.png", m)
    elif a.pack:
        print("[pack] rewards, chests, towers, emotes")
        for name, (kind, src) in PACK.items():
            fetch_one(name, kind, src, m, a.repo)
        print("[pack] cards")
        for c in CARDS:
            fetch_one(f"card_{c}", "card", f"rapi:cards-150/{c.replace('_', '-')}.png", m, a.repo)
        print("[pack] champions")
        for name, path in CHAMPIONS.items():
            fetch_one(name, "character", "rapi:" + path, m, a.repo)
        print("[pack] characters")
        for c in CHARS:
            fetch_one(f"chr_{c}", "character", f"rapi:chr/{c}.png", m, a.repo)
    else:
        ap.error("give --pack, --search, --wiki or --card")
    write_manifest(m)
    print(f"{len(m)} assets in {OUT}")


if __name__ == "__main__":
    main()
