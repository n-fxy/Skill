"""Bottom subtitles: the spoken word in a dark rounded pill (word mode), or short
chunks whose words appear as they are spoken with the current word in gold (chunk mode)."""
from PIL import Image, ImageChops

from .style import C, is_rtl
from .text import plain
from .util import clamp01, comp, ease_back, rrect_mask

STRIP = "،,.؛;:"


class Subtitles:
    def __init__(self, words, W, H, u, cfg=None, keywords=None):
        cfg = cfg or {}
        self.W, self.H, self.u = W, H, u
        self.mode = cfg.get("mode", "chunk")        # user preference: whole phrase, spoken word gold
        self.size = int(cfg.get("size", 56 if self.mode == "chunk" else 62) * u)
        self.y = cfg.get("y", 0.80 if self.mode == "chunk" else 0.75)
        self.max_words = cfg.get("max_words", 4)
        self.frame = cfg.get("frame", False)       # box with a thin gold border instead of the round pill
        kws = set(k.strip() for k in (keywords or []))
        self.words = []
        for w in words:
            txt = w["w"].strip()
            if not txt:
                continue
            self.words.append(dict(w=txt, s=float(w["s"]), e=float(w.get("e", w["s"] + 0.3)),
                                   k=bool(w.get("k")) or txt.strip(STRIP + "!?؟") in kws, br=w.get("br", False)))
        self.chunks = self._chunks() if self.mode == "chunk" else None
        self._pill = {}

    def _chunks(self):
        out, cur = [], []
        for i, w in enumerate(self.words):
            gap = w["s"] - self.words[i - 1]["e"] if i else 0
            if cur and (len(cur) >= self.max_words or w["br"] or gap > 0.35 or cur[-1]["w"][-1] in ".،,!?؟"):
                out.append(cur)
                cur = []
            cur.append(w)
        if cur:
            out.append(cur)
        return out

    def _word_at(self, t):
        cur = None
        for i, w in enumerate(self.words):
            if w["s"] <= t:
                nxt = self.words[i + 1]["s"] if i + 1 < len(self.words) else w["e"] + 0.4
                end = min(nxt, w["e"] + 0.45)
                if t < end:
                    cur = (i, w)
            else:
                break
        return cur

    def pill(self, w, h):
        key = (w, h)
        if key not in self._pill:
            if self.frame:
                o = max(2, int(self.size * 0.07))
                r = int(h * 0.24)
                inner = Image.new("L", (w, h), 0)
                inner.paste(rrect_mask(w - 2 * o, h - 2 * o, max(1, r - o)), (o, o))
                rim = ImageChops.subtract(rrect_mask(w, h, r), inner)
                p = Image.new("RGBA", (w, h), (40, 24, 10, 0))
                p.putalpha(inner.point(lambda v: int(v * 0.92)))
                g = Image.new("RGBA", (w, h), (255, 200, 70, 0))
                g.putalpha(rim)
                p.alpha_composite(g)
            else:
                p = Image.new("RGBA", (w, h), C["pill"] + (0,))
                p.putalpha(rrect_mask(w, h, h // 2).point(lambda v: int(v * 0.80)))
            self._pill[key] = p
        return self._pill[key]

    def draw(self, img, t, alpha=1.0):
        if self.mode == "chunk":
            return self._draw_chunk(img, t, alpha)
        cw = self._word_at(t)
        if cw is None:
            return
        i, w = cw
        txt = w["w"].strip(STRIP) or w["w"]
        col = C["gold"] if w["k"] else (255, 255, 255)
        spr = plain(txt, self.size, col, stroke=max(2, int(self.size * 0.06)))
        pw, ph = int(spr.width + self.size * 1.0), int(self.size * 1.62)
        p = ease_back(clamp01((t - w["s"]) / 0.14), 2.0)
        sc = 0.78 + 0.22 * p
        canvas = self.pill(pw, ph).copy()
        canvas.alpha_composite(spr, ((pw - spr.width) // 2, (ph - spr.height) // 2 - int(self.size * 0.04)))
        if abs(sc - 1) > 0.01:
            canvas = canvas.resize((max(1, int(pw * sc)), max(1, int(ph * sc))), Image.BILINEAR)
        cx, cy = self.W / 2, self.y * self.H
        comp(img, canvas, cx - canvas.width / 2, cy - canvas.height / 2, alpha * clamp01((t - w["s"]) / 0.05 + 0.3))

    def _draw_chunk(self, img, t, alpha):
        """The whole phrase is shown at once; the word being spoken is gold."""
        ch = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["e"] + 0.35:
                ch = c
        if ch is None:
            return
        cur = None
        for w in ch:
            if w["s"] <= t:
                cur = w
        rtl = any(is_rtl(w["w"]) for w in ch)
        sprs = []
        for w in ch:
            col = C["gold"] if w is cur else (255, 255, 255)
            sprs.append(plain(w["w"].strip(STRIP) or w["w"], self.size, col, stroke=max(2, int(self.size * 0.06))))
        gap = int(self.size * 0.32)
        total = sum(s.width for s in sprs) + gap * (len(sprs) - 1)
        pw, ph = int(total + self.size * 1.1), int(self.size * 1.62)
        canvas = self.pill(pw, ph).copy()
        x = pw - self.size * 0.55 if rtl else self.size * 0.55
        for w, sp in zip(ch, sprs):
            if rtl:
                x -= sp.width
                pos = x
                x -= gap
            else:
                pos = x
                x += sp.width + gap
            canvas.alpha_composite(sp, (int(pos), (ph - sp.height) // 2 - int(self.size * 0.04)))
        q = ease_back(clamp01((t - ch[0]["s"] + 0.05) / 0.16), 1.8)
        sc = (0.85 + 0.15 * q) * min(1.0, 0.94 * self.W / pw)    # long phrases shrink to stay inside the frame
        if abs(sc - 1) > 0.01:
            canvas = canvas.resize((max(1, int(pw * sc)), max(1, int(ph * sc))), Image.BILINEAR)
        cx, cy = self.W / 2, self.y * self.H
        comp(img, canvas, cx - canvas.width / 2, cy - canvas.height / 2, alpha * clamp01(q * 3))
