"""Turn the still emote PNGs (from the royale-montage skill) into looping animated WebPs.
run: python3 -I animate_emotes.py [key ...]   e.g. king_laugh

Turn still emote PNGs into looping animated WebPs (game-style wiggle)."""
import math, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", ".claude", "skills", "royale-montage", "assets", "cr", "emote_{}.png")
DST = os.path.join(HERE, "assets", "emotes", "emote_{}_a.webp")  # _a: new name so browsers drop the cached still picture
S = 2            # supersample
W = 180          # output canvas
FIT = 150        # max image side inside canvas
N = 28           # frames
MS = 55          # ms per frame

STYLE = {
    "king_angry": "shake", "king_scream": "shake", "king_rocket": "rocket",
    "king_laugh": "laugh", "king_lol": "laugh", "king_gg": "bounce",
    "king_think": "sway", "princess_shush": "sway", "king_chess": "sway",
    "king_chess_piece": "hop", "skeleton_dance": "dance", "hog_kiss": "pulse",
    "hog_santa": "dance", "goblin_grinch": "laugh", "baby_dragon_yawn": "yawn",
    "pekka_balloons": "float", "archer_headband": "bounce",
}

def trim(im):
    bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    return im.crop(bb) if bb else im

def motion(style, t):
    """returns (dx, dy, rot_deg, sx, sy) for t in [0,1)."""
    s2 = math.sin(2 * math.pi * t)
    s4 = math.sin(4 * math.pi * t)
    if style == "shake":
        j = math.sin(12 * math.pi * t) * (1 if t < .6 else .2)
        return 4 * j, 0, 3 * j, 1 + .04 * abs(s2), 1 + .04 * abs(s2)
    if style == "rocket":
        return 0, -6 * abs(s2), 2 * math.sin(8 * math.pi * t), 1, 1 + .03 * abs(s4)
    if style == "laugh":
        b = abs(math.sin(6 * math.pi * t))
        return 0, -5 * b, 4 * math.sin(2 * math.pi * t), 1 + .03 * b, 1 - .03 * b
    if style == "sway":
        return 3 * s2, 0, 6 * s2, 1, 1 + .02 * abs(s2)
    if style == "hop":
        h = abs(s2)
        return 0, -12 * h, 8 * math.sin(2 * math.pi * t), 1 + .05 * (1 - h), 1 - .05 * (1 - h)
    if style == "dance":
        return 5 * s2, -6 * abs(s4), 9 * s2, 1, 1
    if style == "pulse":
        p = max(0, math.sin(4 * math.pi * t)) ** 2
        return 0, 0, 3 * s2, 1 + .10 * p, 1 + .10 * p
    if style == "yawn":
        p = (1 - math.cos(2 * math.pi * t)) / 2
        return 0, -2 * p, 4 * s2, 1 - .03 * p, 1 + .07 * p
    if style == "float":
        return 4 * s2, -6 * (1 - math.cos(2 * math.pi * t)) / 2, 4 * math.sin(2 * math.pi * t + 1), 1, 1
    # bounce
    return 0, -6 * abs(s4), 4 * s2, 1 - .04 * s4, 1 + .06 * s4

def frames(key):
    im = trim(Image.open(SRC.format(key)).convert("RGBA"))
    k = FIT * S / max(im.size)
    base = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    st = STYLE.get(key, "bounce")
    out = []
    for i in range(N):
        dx, dy, rot, sx, sy = motion(st, i / N)
        f = base.resize((max(1, round(base.width * sx)), max(1, round(base.height * sy))), Image.BICUBIC)
        f = f.rotate(rot, resample=Image.BICUBIC, expand=True)
        c = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
        # anchor: bottom-centre of the base image sits near bottom of canvas
        x = (W * S - f.width) // 2 + round(dx * S)
        y = W * S - 12 * S - f.height + round(dy * S) + (f.height - round(base.height * sy)) // 2
        c.alpha_composite(f, (x, max(-f.height // 4, y)))
        out.append(c.resize((W, W), Image.LANCZOS))
    return out

if __name__ == "__main__":
    keys = sys.argv[1:] or list(STYLE)
    for key in keys:
        fr = frames(key)
        fr[0].save(DST.format(key), save_all=True, append_images=fr[1:], duration=MS,
                   loop=0, quality=82, method=6, lossless=False, allow_mixed=False)
        print(key, STYLE.get(key), os.path.getsize(DST.format(key)) // 1024, "KB")
