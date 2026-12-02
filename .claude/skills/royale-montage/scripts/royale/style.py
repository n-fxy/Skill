"""Palette, fonts and the Royale text style (gold / white game-title lettering)."""
import os
import re

from PIL import ImageFont, features

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "fonts"))
KUFI = os.path.join(FONT_DIR, "NotoKufiArabic[wght].ttf")
LATIN = os.path.join(FONT_DIR, "LilitaOne-Regular.ttf")
HAS_RAQM = features.check("raqm")

C = {
    "ink": (26, 14, 38),            # text outline (deep purple-black)
    "navy": (22, 24, 58),
    "navy_dark": (12, 12, 30),
    "royal": (44, 74, 190),
    "royal_dark": (18, 28, 86),
    "purple": (110, 52, 190),
    "gold": (255, 200, 30),
    "gold_light": (255, 240, 140),
    "gold_dark": (196, 110, 0),
    "orange": (240, 124, 0),
    "green": (96, 226, 74),
    "red": (226, 52, 60),
    "white": (255, 255, 255),
    "pill": (16, 12, 30),
}

# vertical gradient stops for letter fills
PAL = {
    "gold": [(255, 248, 160), (255, 220, 50), (255, 172, 0), (236, 116, 0)],
    "white": [(255, 255, 255), (255, 255, 255), (232, 238, 250), (196, 210, 236)],
    "green": [(214, 255, 150), (130, 236, 70), (60, 190, 40), (30, 140, 30)],
    "red": [(255, 190, 170), (255, 96, 80), (226, 40, 50), (170, 20, 40)],
    "blue": [(200, 236, 255), (110, 196, 255), (40, 130, 240), (24, 80, 200)],
    "purple": [(240, 200, 255), (196, 120, 255), (140, 60, 230), (96, 30, 170)],
}

ARABIC = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")

_cache = {}


def is_rtl(s):
    return bool(ARABIC.search(s or ""))


def font_for(text, size, weight=900):
    """Arabic-script text -> Noto Kufi Arabic Black; Latin/digits -> Lilita One."""
    kind = "kufi" if is_rtl(text) else "latin"
    key = (kind, int(size), weight)
    if key not in _cache:
        if kind == "kufi":
            f = ImageFont.truetype(KUFI, int(size), layout_engine=ImageFont.Layout.RAQM if HAS_RAQM
                                   else ImageFont.Layout.BASIC)
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
        else:
            # Lilita looks smaller than Kufi at the same pt size
            f = ImageFont.truetype(LATIN, int(size * 1.1))
        _cache[key] = f
    return _cache[key]


def shape(text):
    """Visual-order text for PIL without raqm (fallback)."""
    if HAS_RAQM or not is_rtl(text):
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def draw_kwargs(text):
    if HAS_RAQM and is_rtl(text):
        return {"direction": "rtl", "language": "ckb"}
    return {}
