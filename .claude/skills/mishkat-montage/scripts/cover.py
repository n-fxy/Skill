#!/usr/bin/env python3
"""Instagram / Reels cover image (1080x1920) in the house style.

  python3 cover.py cover.json -o work/cover.jpg

cover.json:
  {"title": "زکرێ پاراستنێ",               # big gold Kufi title (the topic, in the narration's language)
   "icon": "shield",                         # centre medallion icon (see house.ICONS)
   "portrait": "portrait.jpg",               # or a photo in the gold arch (portrait_w/_h, medal_y)
   "side_icons": ["sun", "moon"],            # optional, right then left
   "line": "سێ جارا · سپێدێ و ئێڤارێ",       # key phrase on a gold-framed plate
   "small": "بِسْمِ اللَّهِ الَّذِي ...",      # optional Arabic line (dhikr) in gold
   "verse": "...",                           # or Qur'an words from quran.com text_qpc_hafs:
                                             # Madani mushaf font between the ayah brackets
   "banner": "القارئ ...", "banner_note": "…", # reciter name banner (lafita) instead of "line"
   "logo": "../assets/brand/logo.png",       # default: the brand logo
   "bg": "lapis"}                            # lapis | night | paper
Everything sits inside the 4:5 centre crop that the profile grid shows; a grid preview
is written next to the output (…_grid.jpg).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from mishkat import bgs, house, orn  # noqa: E402
from mishkat import scenes as S  # noqa: E402
from mishkat.style import C  # noqa: E402

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.spec))
    W, H, u = 1080, 1920, 1.0
    place = S.place
    bg = spec.get("bg", "lapis")
    dark = bg != "paper"
    img = bgs.get_bg(bg, W, H, u, os.path.join(base, ".mishkat_cache")).convert("RGBA")
    if dark:
        place(img, orn.glow(620, (255, 205, 120), 0.35), W / 2, 1000)

    logo_p = spec.get("logo") or os.path.join(SK, "assets", "brand", "logo.png")
    logo_p = logo_p if os.path.isabs(logo_p) else os.path.join(base, logo_p)
    if os.path.exists(logo_p):
        logo = S.cover(Image.open(logo_p).convert("RGBA"), 150, 150)
        m = Image.new("L", (600, 600), 0)
        ImageDraw.Draw(m).ellipse([0, 0, 599, 599], fill=255)
        logo.putalpha(m.resize((150, 150), Image.LANCZOS))
        ring = Image.new("RGBA", (166 * 4, 166 * 4), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([0, 0, ring.width - 1, ring.height - 1], fill=C["gold"] + (255,))
        ring = orn.premul_resize(ring, (166, 166))
        ring.alpha_composite(logo, (8, 8))
        ly = float(spec.get("logo_y", 395))
        place(img, S.shadow_sprite(ring, 10, 0.6), W / 2 + 3, ly + 6)
        place(img, ring, W / 2, ly)

    if spec.get("title"):
        title = S.TextBlock([spec["title"]], "label_bold", float(spec.get("title_size", 138)), C["ink"],
                            gold=dark, glow=(16, (255, 200, 110), 0.4, 0) if dark else None,
                            shadow=(6, 0, 3, (0, 0, 0), 0.7) if dark else (4, 0, 2, (120, 90, 40), 0.25))
        if title.w > 960:
            title = S.TextBlock([spec["title"]], "label_bold", 138 * 960 / title.w, C["ink"], gold=dark,
                                shadow=(6, 0, 3, (0, 0, 0), 0.7) if dark else None)
        ty = float(spec.get("title_y", 600))
        place(img, title.img, W / 2, ty)
        if not spec.get("portrait"):
            place(img, orn.divider(520, u), W / 2, ty + title.h / 2 + 22)

    R = float(spec.get("medal_r", 215))
    my = float(spec.get("medal_y", 1000))
    if spec.get("portrait"):    # a person (e.g. the reciter) in the gold mihrab arch, sunburst behind
        pp = spec["portrait"] if os.path.isabs(spec["portrait"]) else os.path.join(base, spec["portrait"])
        pw_, ph_ = float(spec.get("portrait_w", 560)), float(spec.get("portrait_h", 600))
        rays, _disc = orn.shamsa(pw_ * 0.56, 32, u=u)
        place(img, orn.glow(int(pw_ * 0.9), (255, 205, 120), 0.45), W / 2, my)
        place(img, rays, W / 2, my - ph_ * 0.06, 1.0, 0.55)
        frame, mask = orn.arch_frame(pw_, ph_, band=18 * u, u=u, fill=None)
        photo = S.cover(Image.open(pp).convert("RGB"), int(pw_), int(ph_))
        photo = photo.filter(ImageFilter.UnsharpMask(2, 60, 2)).convert("RGBA")
        photo.putalpha(mask)
        photo.alpha_composite(frame)
        place(img, S.shadow_sprite(photo, 22, 0.65), W / 2 + 8, my + 20)
        place(img, photo, W / 2, my)
    else:
        medal = house.make_medal(R, u)
        place(img, S.shadow_sprite(medal, 22, 0.6), W / 2 + 6, my + 16)
        place(img, medal, W / 2, my)
        place(img, house.ICONS[spec.get("icon", "shield")](R * 1.45, u), W / 2, my)
    side = spec.get("side_icons") or []
    r2 = 92
    small = house.make_medal(r2, u)
    for k, name in enumerate(side[:2]):
        x = W / 2 + (330 if k == 0 else -330)
        place(img, S.shadow_sprite(small, 12, 0.6), x + 4, 1010)
        place(img, small, x, 1000)
        place(img, house.ICONS[name](r2 * 1.45, u), x, 1000)

    if spec.get("banner"):     # reciter name banner (lafita), as on the recite scenes
        rib, bh = S.name_banner(spec["banner"], spec.get("banner_note"), u, size=float(spec.get("banner_size", 58)))
        y = float(spec.get("banner_y", 1345))
        place(img, S.shadow_sprite(rib, 12, 0.6), W / 2 + 4, y + 10)
        place(img, rib, W / 2, y)
    elif spec.get("line"):
        line = S.TextBlock([spec["line"]], "label_bold", 66, C["ivory"] if dark else C["ink"],
                           shadow=(6, 0, 3, (0, 0, 0), 0.8) if dark else None)
        pw, ph = int(line.w + 120), int(line.h + 40)
        plate = Image.new("RGBA", (pw * 4, ph * 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(plate)
        fill = (8, 15, 36, 190) if dark else (250, 243, 226, 220)
        d.rounded_rectangle([0, 0, plate.width - 1, plate.height - 1], radius=120, fill=fill,
                            outline=C["gold"] + (230,), width=10)
        d.rounded_rectangle([32, 32, plate.width - 33, plate.height - 33], radius=88, outline=C["gold"] + (120,), width=5)
        plate = orn.premul_resize(plate, (pw, ph))
        place(img, plate, W / 2, 1335)
        place(img, line.img, W / 2, 1335)
        star = orn.star_sprite(14, u, C["gold_light"])
        place(img, star, W / 2 - pw / 2, 1335)
        place(img, star, W / 2 + pw / 2, 1335)

    if spec.get("verse"):      # Qur'an words cut from quran.com text_qpc_hafs (never retyped)
        v = S.quran_line(spec["verse"], float(spec.get("verse_size", 66)), 980, u, dark=dark)
        place(img, v, W / 2, float(spec.get("verse_y", 1545)))
    elif spec.get("small"):
        sm = S.TextBlock([spec["small"]], "quran", 50, C["lapis"], gold=dark, shadow=(4, 0, 2, (0, 0, 0), 0.6) if dark else None)
        if sm.w > 980:
            sm = S.TextBlock([spec["small"]], "quran", 50 * 980 / sm.w, C["lapis"], gold=dark)
        place(img, sm.img, W / 2, 1490)

    out = img.convert("RGB")
    out.save(a.out, quality=95)
    stem, ext = os.path.splitext(a.out)
    out.crop((0, (H - 1350) // 2, W, (H + 1350) // 2)).resize((540, 675)).save(stem + "_grid" + ext, quality=90)
    print(a.out)


if __name__ == "__main__":
    main()
