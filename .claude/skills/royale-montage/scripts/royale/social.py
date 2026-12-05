"""Simple drawn platform badges for the outro (the user's own social pages):
instagram, youtube, tiktok, facebook, snapchat, telegram, x."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _rr_mask(size, r, ss=3):
    m = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] * ss - 1, size[1] * ss - 1), r * ss, fill=255)
    return m.resize(size, Image.LANCZOS)


def _diag_grad(S, stops):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    t = np.clip((xx * 0.35 + (S - yy) * 0.65) / S, 0, 1)      # bottom-left -> top-right
    pos = np.linspace(0, 1, len(stops))
    cols = np.array(stops, np.float32)
    out = np.stack([np.interp(t, pos, cols[:, c]) for c in range(3)], -1)
    return Image.fromarray(out.astype(np.uint8), "RGB")


def badge(platform, S):
    """Square app-style badge, S px, with a soft shadow."""
    ss = 3
    D = S * ss
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(D * 0.24)
    p = platform.lower()
    if p == "instagram":
        g = _diag_grad(D, [(254, 218, 117), (250, 126, 30), (214, 41, 118), (150, 47, 191), (79, 91, 213)]).convert("RGBA")
        g.putalpha(_rr_mask((D, D), r, 1))
        im.alpha_composite(g)
        w = int(D * 0.075)
        d.rounded_rectangle((D * 0.22, D * 0.22, D * 0.78, D * 0.78), int(D * 0.16), outline=(255, 255, 255, 255), width=w)
        d.ellipse((D * 0.36, D * 0.36, D * 0.64, D * 0.64), outline=(255, 255, 255, 255), width=w)
        d.ellipse((D * 0.64, D * 0.28, D * 0.71, D * 0.35), fill=(255, 255, 255, 255))
    elif p == "youtube":
        d.rounded_rectangle((0, 0, D - 1, D - 1), r, fill=(255, 255, 255, 255))
        d.rounded_rectangle((D * 0.12, D * 0.24, D * 0.88, D * 0.76), int(D * 0.14), fill=(255, 0, 0, 255))
        d.polygon([(D * 0.42, D * 0.37), (D * 0.42, D * 0.63), (D * 0.64, D * 0.50)], fill=(255, 255, 255, 255))
    elif p == "tiktok":
        d.rounded_rectangle((0, 0, D - 1, D - 1), r, fill=(10, 10, 14, 255))

        def note(dx, dy, col):
            x0, y0 = D * 0.30 + dx, D * 0.20 + dy
            sw = D * 0.10                                   # stem width
            d.rectangle((x0 + D * 0.20, y0, x0 + D * 0.20 + sw, y0 + D * 0.46), fill=col)
            d.ellipse((x0, y0 + D * 0.36, x0 + D * 0.30, y0 + D * 0.62), fill=col)
            d.ellipse((x0 + D * 0.075, y0 + D * 0.435, x0 + D * 0.225, y0 + D * 0.545), fill=(10, 10, 14, 255))
            d.pieslice((x0 + D * 0.10, y0 - D * 0.10, x0 + D * 0.52, y0 + D * 0.24), 0, 90, fill=col)
            d.pieslice((x0 + D * 0.20 + sw, y0 - D * 0.02, x0 + D * 0.42, y0 + D * 0.15), 0, 90, fill=(10, 10, 14, 255))
        o = D * 0.025
        note(-o, -o, (37, 244, 238, 255))
        note(o, o, (254, 44, 85, 255))
        note(0, 0, (255, 255, 255, 255))
    elif p == "facebook":
        d.rounded_rectangle((0, 0, D - 1, D - 1), r, fill=(24, 119, 242, 255))
        d.text((D * 0.36, D * 0.12), "f", fill=(255, 255, 255, 255))
    elif p == "snapchat":
        d.rounded_rectangle((0, 0, D - 1, D - 1), r, fill=(255, 252, 0, 255))
    elif p == "telegram":
        d.rounded_rectangle((0, 0, D - 1, D - 1), r, fill=(42, 171, 238, 255))
        d.polygon([(D * 0.22, D * 0.50), (D * 0.78, D * 0.28), (D * 0.66, D * 0.74), (D * 0.48, D * 0.60)],
                  fill=(255, 255, 255, 255))
    else:
        d.rounded_rectangle((0, 0, D - 1, D - 1), r, fill=(20, 20, 20, 255))
    out = im.resize((S, S), Image.LANCZOS)
    pad = int(S * 0.12)
    big = Image.new("RGBA", (S + 2 * pad, S + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", big.size, (0, 0, 0, 0))
    m = out.getchannel("A")
    sh.paste((0, 0, 0, 140), (pad, pad + int(S * 0.05)), m)
    big.alpha_composite(sh.filter(ImageFilter.GaussianBlur(S * 0.05)))
    # thin dark rim so every badge reads on bright art
    rim = Image.new("RGBA", big.size, (0, 0, 0, 0))
    rim.paste((20, 14, 30, 255), (pad, pad), m.filter(ImageFilter.MaxFilter(5)))
    big.alpha_composite(rim)
    big.alpha_composite(out, (pad, pad))
    return big


NAMES = {"instagram": "Instagram", "youtube": "YouTube", "tiktok": "TikTok", "facebook": "Facebook",
         "snapchat": "Snapchat", "telegram": "Telegram", "x": "X"}
