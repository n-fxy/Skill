"""Word-by-word subtitles in Naskh.

Light scenes (paper): manuscript ink with keywords in red ink (rubrication).
Dark scenes: ivory with keywords in gold.
Each word fades/rises in exactly when it is spoken (not shown dimmed before);
keywords get a short calligraphic underline drawn right-to-left."""
from PIL import ImageDraw

from .style import C
from .util import comp, ease_out, prog, render_text, text_width, normalize_word

SENT_END = tuple("،.؟?!:؛;")


def build_chunks(words, max_words=7, max_chars=40, gap=0.55):
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur:
            prev = cur[-1]
            chars = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            if (len(cur) >= max_words or chars > max_chars or w["s"] - prev["e"] > gap
                    or prev["w"].endswith(SENT_END) or w.get("br")):
                chunks.append(cur)
                cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    # avoid 1-word orphan chunks by merging into previous when it fits
    out = []
    for c in chunks:
        if out and len(c) == 1 and len(out[-1]) < max_words + 1 and c[0]["s"] - out[-1][-1]["e"] < 0.3 \
                and not out[-1][-1]["w"].endswith(SENT_END):
            out[-1] = out[-1] + c
        else:
            out.append(c)
    return out


class Subtitles:
    def __init__(self, words, ctx, cfg=None, keywords=None):
        cfg = cfg or {}
        self.ctx = ctx
        u = ctx.u
        self.size = float(cfg.get("size", 58)) * u
        self.max_w = float(cfg.get("max_width", 900)) * u
        self.y = float(cfg.get("y", 0.755)) * ctx.H
        self.line_h = self.size * float(cfg.get("line_h", 1.5))
        kw = {normalize_word(k) for k in (keywords or []) if k}
        for w in words:
            if w.get("k") is None:
                w["k"] = 1 if normalize_word(w["w"]) in kw else 0
        chunks = build_chunks(words, int(cfg.get("max_words", 7)), int(cfg.get("max_chars", 40)))
        self.chunks = []
        for i, c in enumerate(chunks):
            lines = self._layout(c)
            if len(lines) > 2:   # split oversize chunk in two
                half = len(c) // 2
                for part in (c[:half], c[half:]):
                    self.chunks.append(self._mk(part, self._layout(part)))
            else:
                self.chunks.append(self._mk(c, lines))
        # timing windows: from first word start to (next chunk start | last end + hold)
        for i, ch in enumerate(self.chunks):
            ch["t0"] = ch["words"][0]["s"] - 0.06
            nxt = self.chunks[i + 1]["words"][0]["s"] - 0.06 if i + 1 < len(self.chunks) else 1e9
            ch["t1"] = min(ch["words"][-1]["e"] + 0.7, nxt - 0.02)
        self._sprites = {}

    def _mk(self, words, lines):
        return {"words": words, "lines": lines}

    def _layout(self, chunk):
        sp = text_width(" ", "sub", self.size)
        lines, cur, cw = [], [], 0.0
        for w in chunk:
            ww = text_width(w["w"], "sub", self.size)
            if cur and cw + sp + ww > self.max_w:
                lines.append(cur)
                cur, cw = [], 0.0
            cur.append((w, ww))
            cw += (sp if len(cur) > 1 else 0) + ww
        if cur:
            lines.append(cur)
        if len(lines) == 2:   # balance two lines
            flat = [x for l_ in lines for x in l_]
            total = sum(x[1] for x in flat) + sp * (len(flat) - 1)
            best, bi = 1e9, 1
            for k in range(1, len(flat)):
                a = sum(x[1] for x in flat[:k]) + sp * (k - 1)
                b = total - a - sp
                if a <= self.max_w and b <= self.max_w and abs(a - b) < best:
                    best, bi = abs(a - b), k
            lines = [flat[:bi], flat[bi:]]
        return lines

    def _sprite(self, word, theme, key):
        k = (word, theme, key)
        if k not in self._sprites:
            u = self.ctx.u
            if theme == "light":
                col = C["rubric"] if key else C["ink"]
                spr = render_text(word, "sub", self.size, col,
                                  glow=(7 * u, C["paper"], 1.6, int(3 * u)))
            else:
                col = C["gold_light"] if key else C["ivory"]
                spr = render_text(word, "sub", self.size, col,
                                  shadow=(6 * u, 0, 3 * u, (0, 0, 0), 0.85))
            if len(self._sprites) > 600:
                self._sprites.clear()
            self._sprites[k] = spr
        return self._sprites[k]

    def draw(self, img, t, theme):
        u = self.ctx.u
        W = self.ctx.W
        sp = text_width(" ", "sub", self.size)
        for ch in self.chunks:
            if not (ch["t0"] <= t < ch["t1"]):
                continue
            fade = 1 - prog(t, ch["t1"] - 0.14, ch["t1"])
            n = len(ch["lines"])
            base0 = self.y - (n - 1) * self.line_h / 2 + self.size * 0.35
            for li, line in enumerate(ch["lines"]):
                lw = sum(x[1] for x in line) + sp * (len(line) - 1)
                xr = W / 2 + lw / 2
                by = base0 + li * self.line_h
                for (w, ww) in line:
                    xr -= ww
                    a = ease_out(prog(t, w["s"] - 0.07, w["s"] + 0.13))
                    if a > 0:
                        spr = self._sprite(w["w"], theme, w.get("k", 0))
                        dy = (1 - a) * 12 * u
                        comp(img, spr.img, xr - spr.bx, by - spr.by + dy, a * fade)
                        if w.get("k") and t > w["s"] + 0.1:
                            pl = ease_out(prog(t, w["s"] + 0.1, w["s"] + 0.4))
                            col = C["rubric"] if theme == "light" else C["gold"]
                            y = by + self.size * 0.42
                            x1 = xr + ww
                            x0 = x1 - ww * pl
                            d = ImageDraw.Draw(img)
                            d.line([(x0, y), (x1, y)], fill=tuple(col) + (int(255 * fade),), width=max(2, int(3.5 * u)))
                            r = 3.5 * u
                            d.ellipse([x0 - r, y - r, x0 + r, y + r], fill=tuple(col) + (int(255 * fade),))
                    xr -= sp
