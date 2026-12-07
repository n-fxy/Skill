"""Mishkat style: palette, fonts, global constants.

Every size in the engine is written for a 1080-wide canvas and multiplied by
U (= W / 1080) so 720p and 1080p renders look identical.
"""
import os
from functools import lru_cache

from PIL import ImageFont, features

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.normpath(os.path.join(HERE, "..", ".."))
FONT_DIR = os.path.join(SKILL_DIR, "assets", "fonts")

# ------------------------------------------------------------------ palette
C = {
    # manuscript paper (zar-afshan: ivory paper sprinkled with gold)
    "paper": (240, 230, 206),
    "paper_edge": (214, 196, 160),
    "ink": (38, 26, 16),            # black-brown manuscript ink
    "rubric": (160, 36, 28),        # red ink used for emphasis in manuscripts
    # gold leaf
    "gold": (202, 162, 76),
    "gold_light": (238, 208, 130),
    "gold_pale": (246, 228, 176),
    "gold_dark": (128, 94, 34),
    # lapis lazuli
    "lapis": (22, 40, 82),
    "lapis_light": (44, 72, 128),
    "lapis_dark": (8, 17, 40),
    # turquoise tile
    "turq": (40, 132, 132),
    "turq_light": (104, 186, 176),
    # night
    "night": (7, 20, 30),
    "night_light": (18, 44, 58),
    # text
    "ivory": (248, 239, 216),
    "ivory_dim": (214, 204, 182),
    "white": (255, 255, 255),
}

# background themes: which subtitle palette to use on top of them
BG_THEME = {"paper": "light", "lapis": "dark", "night": "dark", "footage": "dark"}

# --------------------------------------------------------------------- fonts
FONTS = {
    "sub": ("NotoNaskhArabic[wght].ttf", 700),      # subtitles, captions
    "sub_reg": ("NotoNaskhArabic[wght].ttf", 500),
    "body": ("Amiri-Regular.ttf", None),            # quotes
    "body_bold": ("Amiri-Bold.ttf", None),
    "quran": ("AmiriQuran-Regular.ttf", None),      # Qur'an only (Arabic only)
    "quran_hafs": ("UthmanicHafs1Ver18.ttf", None), # Madani mushaf (KFGQPC) for quran.com text_qpc_hafs
    "title": ("ArefRuqaa-Bold.ttf", None),          # calligraphic titles / names
    "title_reg": ("ArefRuqaa-Regular.ttf", None),
    "label": ("ReemKufi[wght].ttf", 600),           # kufic labels / refs
    "label_bold": ("ReemKufi[wght].ttf", 700),
    "number": ("Amiri-Bold.ttf", None),
}
FALLBACK_ROLE = "body_bold"   # Amiri covers Arabic, Kurdish, Persian, Urdu, ﷺ, ۝, ﴿﴾

HAS_RAQM = features.check("raqm")


@lru_cache(maxsize=512)
def font(role, size):
    fn, w = FONTS[role]
    kw = {}
    if HAS_RAQM:
        kw["layout_engine"] = ImageFont.Layout.RAQM
    f = ImageFont.truetype(os.path.join(FONT_DIR, fn), max(6, int(round(size))), **kw)
    if w is not None:
        try:
            f.set_variation_by_axes([w])
        except Exception:
            pass
    return f


@lru_cache(maxsize=32)
def _cmap(fn):
    try:
        from fontTools.ttLib import TTFont
        return frozenset(TTFont(os.path.join(FONT_DIR, fn)).getBestCmap().keys())
    except Exception:
        return None


KURDISH = set("ێۆڤڕڵەۊ")


def role_for(role, text):
    """Return `role`, or the fallback role if the font lacks a glyph in text.
    Ruqaa titles with Kurdish letters switch to Amiri Bold (cleaner joins)."""
    if role in ("title", "title_reg") and any(c in KURDISH for c in text):
        return "body_bold"
    cm = _cmap(FONTS[role][0])
    if cm is None:
        return role
    for ch in text:
        o = ord(ch)
        if o > 32 and o not in cm and not (0x200B <= o <= 0x200F):
            return FALLBACK_ROLE
    return role
