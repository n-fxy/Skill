"""Channel name tag shown on every frame (top corner): gold-ringed round badge with an icon
+ a white game-style label with the account name, a soft shine sweeping over it.

plan.meta.tag = {"text": "janaral", "icon": "draw:crown", "pos": "right", "y": 0.035}
(or just "tag": "janaral").
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .icons import icon
from .style import C, font_for, draw_kwargs, shape
from .util import clamp01, ease_back, place, vgrad


class NameTag:
    def __init__(self, spec, W, H, u, base_dir=None):
        if isinstance(spec, str):
            spec = {"text": spec}
        self.W, self.H, self.u = W, H, u
        self.pos = spec.get("pos", "right")
        self.y = float(spec.get("y", 0.035)) * H
        self.at = float(spec.get("at", 0.4))
        self.sprite = self._build(spec.get("text", ""), spec.get("icon", "draw:crown"), base_dir)

    def _build(self, text, icon_name, base_dir):
        u = self.u
        ss = 2
        fs = int(50 * u)
        fnt = font_for(text, fs * ss)
        kw = draw_kwargs(text)
        s = shape(text)
        bb = fnt.getbbox(s, **kw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        D = int(104 * u) * ss                      # badge diameter
        lh = int(76 * u) * ss                      # label height
        bw = max(3, int(5 * u)) * ss               # outline
        lw = tw + int(78 * u) * ss + D // 2
        Wt, Ht = D // 2 + lw + bw * 2 + 8 * ss, D + 14 * ss
        im = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ly0 = (Ht - lh) // 2
        lx0 = D // 2
        # label: drop shadow, dark outline, 3D bottom, white -> ice gradient face
        sh = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((lx0, ly0 + 8 * ss, lx0 + lw, ly0 + lh + 8 * ss), lh // 2,
                                             fill=(0, 0, 0, 120))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * ss)))
        d.rounded_rectangle((lx0, ly0, lx0 + lw, ly0 + lh), lh // 2, fill=C["ink"] + (255,))
        d.rounded_rectangle((lx0 + bw, ly0 + bw, lx0 + lw - bw, ly0 + lh - bw), lh // 2 - bw,
                            fill=(176, 190, 220, 255))
        face = vgrad(lw - 2 * bw, lh - 2 * bw - int(6 * u) * ss,
                     [(255, 255, 255), (246, 249, 255), (214, 224, 244)]).convert("RGBA")
        m = Image.new("L", face.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, face.width - 1, face.height - 1), face.height // 2, fill=255)
        face.putalpha(m)
        im.alpha_composite(face, (lx0 + bw, ly0 + bw))
        # name
        tx = lx0 + D // 2 + int(30 * u) * ss
        ty = ly0 + (lh - th) // 2 - bb[1] - int(4 * u) * ss
        d.text((tx, ty + 3 * ss), s, font=fnt, fill=(150, 160, 190, 255), **kw)
        d.text((tx, ty), s, font=fnt, fill=(26, 26, 46, 255), **kw)
        self.label_box = (lx0 // ss, ly0 // ss, (lx0 + lw) // ss, (ly0 + lh) // ss)
        # badge: outline, gold ring, royal-blue core, icon, gloss
        cx, cy = D // 2 + 2 * ss, Ht // 2
        r = D // 2
        d.ellipse((cx - r - bw, cy - r - bw + 4 * ss, cx + r + bw, cy + r + bw + 4 * ss), fill=(0, 0, 0, 90))
        d.ellipse((cx - r - bw, cy - r - bw, cx + r + bw, cy + r + bw), fill=C["ink"] + (255,))
        ring = vgrad(2 * r, 2 * r, [(255, 246, 170), (246, 176, 20), (186, 98, 0)]).convert("RGBA")
        mk = Image.new("L", ring.size, 0)
        ImageDraw.Draw(mk).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
        ring.putalpha(mk)
        im.alpha_composite(ring, (cx - r, cy - r))
        ri = int(r * 0.78)
        core = vgrad(2 * ri, 2 * ri, [(80, 140, 255), (40, 80, 200), (20, 36, 120)]).convert("RGBA")
        mk = Image.new("L", core.size, 0)
        ImageDraw.Draw(mk).ellipse((0, 0, 2 * ri - 1, 2 * ri - 1), fill=255)
        core.putalpha(mk)
        im.alpha_composite(core, (cx - ri, cy - ri))
        ic = icon(icon_name, int(ri * 1.45), base_dir)
        im.alpha_composite(ic, (cx - ic.width // 2, cy - ic.height // 2 - int(2 * u) * ss))
        gl = Image.new("L", (2 * ri, 2 * ri), 0)
        ImageDraw.Draw(gl).ellipse((int(ri * 0.25), int(ri * 0.1), int(ri * 1.4), int(ri * 0.8)), fill=110)
        gl = gl.filter(ImageFilter.GaussianBlur(6 * ss))
        glo = Image.new("RGBA", gl.size, (255, 255, 255, 0))
        glo.putalpha(Image.fromarray(np.minimum(np.asarray(gl), np.asarray(mk))))
        im.alpha_composite(glo, (cx - ri, cy - ri))
        out = im.resize((Wt // ss, Ht // ss), Image.LANCZOS)
        self.mask = out.getchannel("A")
        return out

    def draw(self, img, t):
        dt = t - self.at
        if dt < 0:
            return
        p = ease_back(clamp01(dt / 0.45), 1.8)
        spr = self.sprite
        # shine: a soft diagonal band sweeping across the label every 4.5 s
        ph = (dt % 4.5) / 0.9
        if ph < 1.0:
            spr = spr.copy()
            w, h = spr.size
            x0, y0, x1, y1 = self.label_box
            band = Image.new("L", (w, h), 0)
            bx = x0 + (x1 - x0 + 120 * self.u) * ph - 60 * self.u
            ImageDraw.Draw(band).polygon([(bx, y0), (bx + 34 * self.u, y0), (bx + 4 * self.u, y1), (bx - 30 * self.u, y1)],
                                         fill=150)
            band = band.filter(ImageFilter.GaussianBlur(8 * self.u))
            lab = Image.new("L", (w, h), 0)
            ImageDraw.Draw(lab).rounded_rectangle(self.label_box, (y1 - y0) // 2, fill=255)
            a = Image.fromarray(np.minimum(np.asarray(band), np.asarray(lab)))
            shine = Image.new("RGBA", (w, h), (255, 255, 255, 0))
            shine.putalpha(a)
            spr.alpha_composite(shine)
        margin = 26 * self.u
        if self.pos == "left":
            cx = margin + spr.width / 2
        else:
            cx = self.W - margin - spr.width / 2
        cy = self.y + spr.height / 2
        place(img, spr, cx, cy, 0.4 + 0.6 * p, clamp01(dt / 0.12), rot=(1 - p) * 8)
