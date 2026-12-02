"""Bring still emotes to life: hop + squash-and-stretch + wiggle, and an optional moving
part (e.g. the Mega Knight's thumbs-up hand pumps) cut out of the still and rotated
around a pivot, with the hole behind it inpainted.

EMOTE_PARTS maps pack names to their moving part:
  box    [x0, y0, x1, y1]  region (fractions of the emote) that holds the part
  poly   [[x, y], ...]     optional outline of the part (fractions) - more exact than box
  pivot  [x, y]            rotation centre (fractions)
  angle  degrees           swing amplitude (negative = clockwise / upwards for a hand on the right)
  period seconds           one swing
  intro  {"bubble": [x0, y0, x1, y1], "lines": "pink"}  optional in-game style entrance: the empty
         bubble pops first, then the character pops in, then the part moves and the impact
         lines flash with every swing (as the emote plays in the game)
A plan can override it per scene with "part": {...} or turn motion off with "anim": "float".
"""
import math

import numpy as np
from PIL import Image

EMOTE_PARTS = {
    "emote_mega_knight_thumbs": {"box": [0.47, 0.24, 1.0, 0.84], "pivot": [0.97, 0.63], "angle": -11,
                                 "period": 0.52,
                                 "poly": [[0.58, 0.26], [0.71, 0.26], [0.74, 0.46], [1.0, 0.46], [1.0, 0.78],
                                          [0.72, 0.79], [0.52, 0.81], [0.47, 0.62], [0.51, 0.46], [0.57, 0.41]],
                                 "intro": {"bubble": [0.165, 0.065, 0.962, 0.972], "lines": "pink"}},
    "emote_hog_flex": {"box": [0.0, 0.0, 0.42, 0.75], "pivot": [0.36, 0.62], "angle": 9, "period": 0.6},
}


def split_part(sprite, part):
    """-> (base with the part removed and the hole filled, part layer, pivot px)."""
    import cv2
    w, h = sprite.size
    x0, y0, x1, y1 = [int(v * s) for v, s in zip(part["box"], (w, h, w, h))]
    a = np.asarray(sprite).copy()
    rgb, alpha = a[..., :3], a[..., 3]
    region = np.zeros((h, w), np.uint8)
    if part.get("poly"):
        cv2.fillPoly(region, [np.array([[px * w, py * h] for px, py in part["poly"]], np.int32)], 1)
    else:
        region[y0:y1, x0:x1] = 1
    # the part = opaque, non-white pixels in the box (emote bubbles are white)
    white = (rgb.min(axis=2) > 225)
    m = ((alpha > 40) & ~white & (region == 1)).astype(np.uint8)
    k = max(3, w // 90) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    # drop thin lines (the bubble's own outline) so only the solid part moves
    if not part.get("poly"):
        ko = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 2 + 1, k * 2 + 1))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, ko)
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 1:
        return None
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m = (lbl == big).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m)
    cv2.drawContours(m, cnts, -1, 1, -1)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    part_a = a.copy()
    part_a[..., 3] = np.where(m == 1, alpha, 0)
    hole = cv2.dilate(m, np.ones((k + 2, k + 2), np.uint8))
    base_rgb = cv2.inpaint(np.ascontiguousarray(rgb), hole, k * 2, cv2.INPAINT_TELEA)
    # where the part stuck out of the bubble, the base must become transparent: keep only the
    # convex hull of the remaining bubble around the box, and redraw its outline there
    far = cv2.dilate(hole, np.ones((k * 3, k * 3), np.uint8))
    rest = ((alpha > 128) & (far == 0)).astype(np.uint8)
    near = np.zeros_like(rest)
    near[max(0, y0 - k * 4):min(h, y1 + k * 4), max(0, x0 - k * 4):min(w, x1 + k * 4)] = 1
    pts = cv2.findNonZero(rest * near)
    base_a = alpha.copy()
    if pts is not None:
        hull = cv2.convexHull(pts)
        inside = np.zeros_like(rest)
        cv2.fillConvexPoly(inside, hull, 1)
        base_a = np.where(hole == 1, np.where(inside == 1, 255, 0), alpha).astype(np.uint8)
        ring = np.zeros_like(rest)
        cv2.polylines(ring, [hull], True, 1, max(2, w // 75))
        ring &= hole
        ink = np.array([22, 18, 30], np.uint8)
        base_rgb[ring == 1] = ink
        base_a[ring == 1] = 255
    base = np.dstack([base_rgb, base_a])
    pv = (part["pivot"][0] * w, part["pivot"][1] * h)
    return Image.fromarray(base.astype(np.uint8), "RGBA"), Image.fromarray(part_a, "RGBA"), pv


def ease_back(x, s=1.8):
    x = min(1.0, max(0.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def draw_bubble(size, box):
    """Empty emote bubble: white rounded box, thick dark outline, heavier at the bottom."""
    from PIL import ImageDraw
    w, h = size
    ss = 2
    x0, y0, x1, y1 = box[0] * w * ss, box[1] * h * ss, box[2] * w * ss, box[3] * h * ss
    bw = max(4, int(w * 0.022)) * ss
    r = (y1 - y0) * 0.2
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), r, fill=(14, 12, 20, 255))
    d.rounded_rectangle((x0 + bw, y0 + bw, x1 - bw, y1 - bw * 2.2), r - bw, fill=(255, 255, 255, 255))
    return im.resize((w, h), Image.LANCZOS)


def split_lines(sprite, inside=None):
    """Magenta impact lines -> (sprite without them, lines layer, their centre).
    inside: bool mask of the bubble interior (lines there are painted white, elsewhere removed)."""
    import cv2
    a = np.asarray(sprite).copy()
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    m = ((r > 170) & (b > 130) & (g < 160) & (al > 60)).astype(np.uint8)
    if m.sum() < 20:
        return sprite, None, None
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    lay = a.copy()
    lay[..., 3] = np.where(m == 1, al, 0)
    rest = a.copy()
    if inside is None:
        inside = (al > 200)
    rest[..., :3][(m == 1) & inside] = 255
    rest[..., 3] = np.where((m == 1) & ~inside, 0, al)
    ys, xs = np.nonzero(m)
    return Image.fromarray(rest), Image.fromarray(lay), (xs.mean(), ys.max())


class SequenceIcon:
    """An emote animated from a game recording: plays its frames in a loop (with a short pop-in)."""

    def __init__(self, frames, fps, pop=0.22):
        self.frames, self.fps, self.pop = frames, fps, pop
        self.sprite = frames[-1]

    has_intro = True

    def frame(self, t):
        i = int(max(0.0, t) * self.fps) % len(self.frames)
        s = ease_back(t / self.pop, 2.0) if t < self.pop else 1.0
        return self.frames[i], max(0.05, s), max(0.05, s), 0.0, 0.0


class AnimatedIcon:
    """frame(t) -> (sprite, sx, sy, rot, dy_px_at_1080) for local time t since the icon appeared."""

    def __init__(self, sprite, mode="emote", part=None, strength=1.0):
        self.sprite, self.mode, self.k = sprite, mode, strength
        self.part = None
        self.intro = (part or {}).get("intro") if strength >= 0.99 else None
        self.lines = None
        inside = None
        if self.intro and self.intro.get("bubble"):
            self.bubble = draw_bubble(sprite.size, self.intro["bubble"])
            bx = self.intro["bubble"]
            self.bubble_c = ((bx[0] + bx[2]) / 2 * sprite.width, (bx[1] + bx[3]) / 2 * sprite.height)
            inside = np.asarray(self.bubble)[..., :3].min(axis=2) > 240
        if self.intro and self.intro.get("lines"):
            sprite, self.lines, self.lines_c = split_lines(sprite, inside)
            self.sprite = sprite
        if part:
            try:
                sp = split_part(sprite, part)
            except Exception:  # noqa: BLE001  (opencv missing etc.: keep the body motion only)
                sp = None
            if sp:
                self.base, self.layer, self.pivot = sp
                self.part = part

    T_BUBBLE, T_POP = 0.28, 0.36

    @property
    def has_intro(self):
        return bool(self.intro and self.intro.get("bubble"))

    def _scaled_about(self, layer, s, c):
        w, h = layer.size
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if s <= 0.02:
            return out
        L = layer.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)
        out.alpha_composite(L, (int(c[0] - c[0] * s), int(c[1] - c[1] * s))) if s <= 1 else \
            out.paste(L.crop((int(c[0] * s - c[0]), int(c[1] * s - c[1]), int(c[0] * s - c[0]) + w,
                              int(c[1] * s - c[1]) + h)), (0, 0))
        return out

    def frame(self, t):
        im = self.sprite
        if self.has_intro:
            if t < self.T_BUBBLE:                  # 1) the empty bubble pops
                b = self._scaled_about(self.bubble, ease_back(t / self.T_BUBBLE, 2.2), self.bubble_c)
                return b, 1.0, 1.0, 0.0, 0.0
            t2 = t - self.T_BUBBLE
            if t2 < self.T_POP:                    # 2) the character pops into it (squash and settle)
                q = t2 / self.T_POP
                fr = self.base.copy() if self.part else self.sprite.copy()
                if self.part:
                    fr.alpha_composite(self.layer)
                out = self.bubble.copy()
                a = min(1.0, q * 4)
                fr.putalpha(fr.getchannel("A").point(lambda v: int(v * a)))
                out.alpha_composite(fr)
                s = 1 + 0.12 * math.sin(math.pi * q) * (1 - q)
                return out, s, 2 - s, 0.0, -10 * math.sin(math.pi * q)
            t = t2 - self.T_POP                    # 3) the gesture loops
        swing = 0.0
        if self.part:
            P = self.part.get("period", 0.55)
            swing = abs(math.sin(math.pi * t / P)) ** 1.5
            ang = self.part.get("angle", -10) * swing
            im = self.base.copy()
            im.alpha_composite(self.layer.rotate(ang, resample=Image.BICUBIC, center=self.pivot))
        if self.lines is not None:                 # impact lines flash with every swing
            la = min(1.0, swing * 1.8)
            if la > 0.02:
                L = self._scaled_about(self.lines, 0.75 + 0.25 * swing, self.lines_c)
                L.putalpha(L.getchannel("A").point(lambda v: int(v * la)))
                im = im.copy()
                im.alpha_composite(L)
        if self.mode != "emote":
            return im, 1.0, 1.0, 0.0, 0.0
        k = self.k
        P = 0.62
        ph = t / P
        hop = abs(math.sin(math.pi * ph))
        land = (1 - hop) ** 6                                   # squash when touching down
        sx = 1 + (0.07 * land - 0.03 * hop) * k
        sy = 1 - (0.07 * land - 0.04 * hop) * k
        rot = 4.5 * math.sin(2 * math.pi * t / (2 * P)) * k
        return im, sx, sy, rot, -hop * 20 * k
