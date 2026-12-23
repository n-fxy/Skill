"""Backgrounds: procedural (vault / arena / purple / rays) and the user's footage."""
import math
import os
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .icons import cr_manifest, icon
from .util import radial, vgrad


# ------------------------------------------------------------- procedural

def _bokeh(img, rnd, n, rmin, rmax, cols, blur, alpha=(60, 150)):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        r = rnd.uniform(rmin, rmax)
        x, y = rnd.uniform(0, img.width), rnd.uniform(0, img.height)
        c = rnd.choice(cols)
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (int(rnd.uniform(*alpha)),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))


def _vignette(img, strength=0.6):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w * 0.62)) ** 2 + ((yy - h * 0.48) / (h * 0.62)) ** 2)
    a = (np.clip(d - 0.45, 0, 1) ** 1.4 * 255 * strength).clip(0, 255).astype(np.uint8)
    v = Image.new("RGBA", img.size, (0, 0, 0, 0))
    v.putalpha(Image.fromarray(a))
    img.alpha_composite(v)


def make_bg(kind, W, H, u, seed=5):
    """Static base image, 12 % larger than the frame (for slow pan/zoom)."""
    w, h = int(W * 1.12), int(H * 1.12)
    rnd = random.Random(seed)
    if kind == "vault":
        img = vgrad(w, h, [(58, 34, 12), (96, 58, 16), (60, 34, 10), (22, 12, 6)]).convert("RGBA")
        img.alpha_composite(radial(int(w * 1.3), int(h * 0.8), (255, 190, 60), 1.8, 150).resize((w, int(h * 0.8))),
                            (0, int(h * 0.05)))
        _bokeh(img, rnd, 70, 8 * u, 46 * u, [(255, 214, 90), (255, 170, 40), (255, 236, 160)], 10 * u)
        _bokeh(img, rnd, 18, 60 * u, 120 * u, [(255, 196, 80)], 30 * u, (25, 60))
        # heaps of gold at the bottom
        heap = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        coin = icon("gold" if "gold" in cr_manifest() else "draw:coin", int(70 * u))
        for i in range(260):
            x = rnd.uniform(-0.05, 1.05) * w
            y = h * (0.80 + 0.22 * rnd.random() ** 0.7)
            s = rnd.uniform(0.6, 1.4)
            c = coin.resize((int(coin.width * s), int(coin.height * s * rnd.uniform(0.45, 0.8))))
            heap.alpha_composite(c, (int(x), int(y)))
        img.alpha_composite(heap.filter(ImageFilter.GaussianBlur(3 * u)))
        _vignette(img, 0.75)
    elif kind == "arena":
        img = vgrad(w, h, [(22, 36, 110), (40, 74, 190), (28, 48, 140), (10, 14, 50)]).convert("RGBA")
        img.alpha_composite(radial(int(w * 1.4), int(h * 0.7), (130, 180, 255), 2.0, 120).resize((w, int(h * 0.7))),
                            (0, int(h * 0.1)))
        # faint crown pattern
        pat = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cr = icon("draw:crown", int(90 * u)).copy()
        cr.putalpha(cr.getchannel("A").point(lambda v: int(v * 0.10)))
        for j, y in enumerate(range(0, h, int(190 * u))):
            for x in range(-int(95 * u) * (j % 2), w, int(190 * u)):
                pat.alpha_composite(cr, (x, y))
        img.alpha_composite(pat)
        _bokeh(img, rnd, 40, 6 * u, 30 * u, [(160, 200, 255), (255, 220, 120)], 8 * u, (40, 110))
        _vignette(img, 0.8)
    elif kind == "purple":
        img = vgrad(w, h, [(40, 12, 70), (92, 36, 150), (54, 18, 96), (16, 6, 30)]).convert("RGBA")
        img.alpha_composite(radial(int(w * 1.3), int(h * 0.7), (230, 140, 255), 2.0, 120).resize((w, int(h * 0.7))),
                            (0, int(h * 0.12)))
        _bokeh(img, rnd, 80, 4 * u, 26 * u, [(255, 200, 255), (200, 160, 255), (255, 230, 150)], 6 * u, (50, 140))
        _vignette(img, 0.8)
    elif kind == "dark":
        img = vgrad(w, h, [(24, 18, 40), (34, 26, 60), (14, 10, 26)]).convert("RGBA")
        _bokeh(img, rnd, 40, 6 * u, 30 * u, [(255, 214, 90), (160, 120, 255)], 10 * u, (30, 90))
        _vignette(img, 0.8)
    elif kind in ("tiles", "tiles_blue"):   # quilted diamond tiles, light in the middle (warm brown / royal blue)
        blue = kind == "tiles_blue"
        c_base, c_glow, c_hi = ([16, 46, 118], [34, 104, 176], [30, 70, 120]) if blue else \
            ([86, 50, 18], [110, 72, 30], [60, 44, 18])
        c_rad, c_dot = ((120, 200, 255), (170, 225, 255, 40)) if blue else ((255, 200, 110), (255, 226, 160, 40))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cw, ch = 118 * u, 78 * u
        a_, b_ = xx / cw + yy / ch, xx / cw - yy / ch
        fa, fb = a_ - np.floor(a_), b_ - np.floor(b_)
        edge = np.minimum(np.minimum(fa, 1 - fa), np.minimum(fb, 1 - fb))
        shade = 0.5 + 0.5 * ((1 - fa) - fb) * 0.5                  # light from the top of each tile
        line = np.clip(1 - edge / 0.035, 0, 1)
        d = np.sqrt(((xx - w / 2) / (w * 0.55)) ** 2 + ((yy - h * 0.42) / (h * 0.5)) ** 2)
        glow = np.clip(1.15 - d, 0, 1) ** 1.3
        base = np.array(c_base, np.float32) + np.array(c_glow, np.float32) * glow[..., None]
        col = base * (0.86 + 0.22 * shade[..., None]) * (1 - 0.38 * line[..., None])
        hi = np.clip(1 - np.abs(edge - 0.05) / 0.02, 0, 1) * (fa < 0.5) * (fb > 0.5)   # bevel catchlight
        col += np.array(c_hi, np.float32) * (hi * glow)[..., None]
        img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        img.alpha_composite(radial(int(w * 1.1), int(h * 0.7), c_rad, 1.8, 70).resize((w, int(h * 0.7))),
                            (0, int(h * 0.08)))
        dots = Image.new("RGBA", (w, h), (0, 0, 0, 0))          # a few soft light diamonds
        dd = ImageDraw.Draw(dots)
        for _ in range(26):
            x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(8, 18) * u
            dd.polygon([(x, y - r), (x + r * 0.7, y), (x, y + r), (x - r * 0.7, y)], fill=c_dot)
        img.alpha_composite(dots.filter(ImageFilter.GaussianBlur(2 * u)))
        _vignette(img, 0.9)
    else:
        raise ValueError(f"unknown background '{kind}' (vault, arena, purple, dark, tiles, tiles_blue, rays, footage)")
    return img.convert("RGB")


class ProcBG:
    def __init__(self, kind, W, H, u, cache_dir, seed=5):
        self.kind, self.W, self.H, self.u = kind, W, H, u
        os.makedirs(cache_dir, exist_ok=True)
        base = "vault" if kind == "rays" else kind
        p = os.path.join(cache_dir, f"bg_{base}_{W}x{H}_{seed}.png")
        if not os.path.exists(p):                   # write then rename: parallel workers never read half a file
            tmp = f"{p}.{os.getpid()}.png"
            make_bg(base, W, H, u, seed).save(tmp)
            os.replace(tmp, p)
        self.img = Image.open(p).convert("RGB")
        self.rays = None
        if kind == "rays":
            self.rays = _rays_sprite(int(max(W, H) * 0.75), 22)

    def frame(self, t, zoom0=1.0, zoom1=1.06, dur=6.0):
        im = self.img
        z = zoom0 + (zoom1 - zoom0) * min(1.0, max(0.0, t / max(0.1, dur)))
        cw, ch = self.W / z * 1.0, self.H / z * 1.0
        # 12 % margin: slow pan
        ox = (im.width - cw) / 2 + math.sin(t * 0.25) * (im.width - self.W) * 0.25
        oy = (im.height - ch) / 2 + math.cos(t * 0.2) * (im.height - self.H) * 0.2
        fr = im.resize((self.W, self.H), Image.BILINEAR, box=(ox, oy, ox + cw, oy + ch))
        if self.rays is not None:
            r = self.rays.rotate(t * 9, resample=Image.BILINEAR)
            r = r.resize((int(r.width * 2.0), int(r.height * 2.0)), Image.BILINEAR)
            fr = fr.convert("RGBA")
            fr.alpha_composite(r, (int(self.W / 2 - r.width / 2), int(self.H * 0.40 - r.height / 2)))
            fr = fr.convert("RGB")
        return fr


def _rays_sprite(S, n):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = a0 + math.pi / n * 0.9
        d.polygon([(c, c), (c + S * math.cos(a0), c + S * math.sin(a0)), (c + S * math.cos(a1), c + S * math.sin(a1))],
                  fill=(255, 220, 110, 70))
    m = radial(S, S, (0, 0, 0), 1.2, 255).getchannel("A")
    a = Image.fromarray((np.asarray(im.getchannel("A"), np.float32) * np.asarray(m, np.float32) / 255).astype(np.uint8))
    im.putalpha(a)
    return im.filter(ImageFilter.GaussianBlur(2))


# --------------------------------------------------------------- footage

class VideoReader:
    """Sequential ffmpeg reader, cover-cropped to (w, h). clean=(y0, y1) inpaints burned-in text there."""

    def __init__(self, path, w, h, fps, clean=None, crop=None):
        self.path, self.w, self.h, self.fps = path, int(w), int(h), fps
        self.clean = clean
        self.crop = crop          # [x0, y0, x1, y1] fractions: zoom into the action, drop game UI
        self.proc = None
        self.t0 = None
        self.k = -1
        self.last = None

    def _start(self, t):
        self.close()
        pre = ""
        if self.crop:
            x0, y0, x1, y1 = self.crop
            pre = f"crop=iw*{x1 - x0:.4f}:ih*{y1 - y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f},"
        vf = (f"fps={self.fps},{pre}scale={self.w}:{self.h}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={self.w}:{self.h}")
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", self.path, "-an", "-vf", vf,
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.t0 = max(0, t)
        self.k = -1
        self.last = None

    def frame(self, t):
        target = int(round((t - self.t0) * self.fps)) if self.proc is not None else None
        if self.proc is None or target < self.k or target - self.k > self.fps * 2:
            self._start(t)
            target = 0
        n = self.w * self.h * 3
        while self.k < target:
            buf = self.proc.stdout.read(n)
            if len(buf) < n:
                break
            self.k += 1
            self.last = buf
        if self.last is None:
            return Image.new("RGB", (self.w, self.h), (20, 16, 30))
        im = Image.frombuffer("RGB", (self.w, self.h), self.last, "raw", "RGB", 0, 1)
        if self.clean:
            im = remove_text(im, *self.clean)
        return im

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
                self.proc.kill()
                self.proc.wait()
            except Exception:
                pass
        self.proc = None


def remove_text(im, y0f, y1f):
    """Inpaint bright burned-in captions (white / yellow + dark outline) inside a horizontal band."""
    try:
        import cv2
    except ImportError:
        return _blur_band(im, y0f, y1f)
    a = np.asarray(im).copy()
    h, w = a.shape[:2]
    y0, y1 = int(y0f * h), int(y1f * h)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    white = (hsv[..., 2] > 185) & (hsv[..., 1] < 70)
    gold = (r > 200) & (g > 140) & (b < 140) & (hsv[..., 2] > 200)
    m = np.zeros((h, w), np.uint8)
    m[y0:y1] = ((white | gold)[y0:y1] * 255).astype(np.uint8)
    k = max(3, int(w / 52)) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    kd = np.zeros((int(w / 20) | 1, int(w / 27) | 1), np.uint8)
    kd[kd.shape[0] // 7:, :] = 1
    m = cv2.dilate(m, kd)
    out = cv2.inpaint(a, m, max(3, w // 64), cv2.INPAINT_TELEA)
    return Image.fromarray(out)


def _blur_band(im, y0f, y1f):
    h = im.height
    y0, y1 = int(y0f * h), int(y1f * h)
    band = im.crop((0, y0, im.width, y1)).filter(ImageFilter.GaussianBlur(h / 60))
    out = im.copy()
    out.paste(band, (0, y0))
    return out


def vivid(img, sat=1.18, con=1.06, bright=1.0):
    img = ImageEnhance.Color(img).enhance(sat)
    img = ImageEnhance.Contrast(img).enhance(con)
    if abs(bright - 1) > 0.01:
        img = ImageEnhance.Brightness(img).enhance(bright)
    return img


def soft_bg(img, blur, dim):
    if blur > 0.5:
        w, h = img.size
        small = img.resize((w // 4, h // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur / 4))
        img = small.resize((w, h), Image.BILINEAR)
    if dim > 0.01:
        img = ImageEnhance.Brightness(img).enhance(1 - dim)
    return img
