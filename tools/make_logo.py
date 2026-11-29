#!/usr/bin/env python3
"""The game's name, burning: the pictures the phone's menu draws its logo from.

    make_logo.py <game/data/images> [--preview <file.png>]

Writes two pictures (see client/touch/BurningLogo.cpp, which draws them):

  burnlogo.png   1024 x 256, RGBA: the letters - hot at the top, scorched
                 at the bottom, a dark edge and a smoky shadow round them so
                 that they read on any sky.  The lower two thirds of the
                 picture; the room above them is for the flames.
  burnseed.png   512 x 128, grey (stored as RGB: the game's PNG reader
                 takes nothing else): where the fire is fed - the letters, on
                 the grid the game's fire is worked out on.  The grid lies
                 over the letters' picture and half as much again above it,
                 where the flames go.

The fire itself is not a picture: the game works it out as it goes (heat
rising and cooling over the grid, fed from the seed), so it never repeats.
--preview paints a few moments of the same fire here, over a sky, to look
at without the game.

The letters are set in Inter Display Black Italic (SIL Open Font License),
read from the system's fonts; only the pictures made from it go into the
game.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

W, H = 1024, 256          # the letters' picture
SS = 2                    # drawn this many times as big, then made small
GW, GH = 512, 128         # the fire's grid
# The fire has the letters' picture and half as much again above it to burn
# in: its grid lies over a field 1024 x 384, the letters over the lower 256
# of that (so a cell is two pixels wide and three high: flames stand tall).
FIELD_H = 384
FONTS = [
    "/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf",
    "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf",
]
TEXT_A, TEXT_B = "Scorched", "3D"


def load_font(size):
    for path in FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise SystemExit("make_logo: no Inter Black Italic among the system's fonts")


def gradient(stops, t):
    """stops: [(position, (r, g, b)), ...] in rising order; t: array 0..1 -> array (..., 3)"""
    t = np.clip(t, 0.0, 1.0)
    out = np.zeros(t.shape + (3,), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        k = np.clip((t - p0) / max(p1 - p0, 1e-6), 0.0, 1.0)[..., None]
        seg = (t >= p0)[..., None]
        out = np.where(seg, np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k, out)
    return out


def over(dst, src_rgb, src_a):
    """straight alpha 'over' on float arrays: dst (h, w, 4), 0..1"""
    a = src_a[..., None]
    out_a = a + dst[..., 3:4] * (1 - a)
    rgb = (src_rgb * a + dst[..., :3] * dst[..., 3:4] * (1 - a)) / np.maximum(out_a, 1e-6)
    return np.concatenate([rgb, out_a], axis=2)


def letters():
    w, h = W * SS, H * SS
    # the size that fills the width with a margin for the edge and the shadow
    size = 200 * SS
    for _ in range(80):
        font = load_font(size)
        wa = font.getlength(TEXT_A)
        wb = font.getlength(TEXT_B)
        if wa + wb > w * 0.91:
            size -= 2 * SS
        else:
            break
    font = load_font(size)
    wa, wb = font.getlength(TEXT_A), font.getlength(TEXT_B)
    x0 = (w - (wa + wb)) / 2.0
    asc, desc = font.getmetrics()
    # the letters stand on a line a little above the bottom
    base = h - int(0.105 * h)

    def mask(text, x):
        im = Image.new("L", (w, h), 0)
        ImageDraw.Draw(im).text((x, base), text, font=font, fill=255, anchor="ls")
        return np.asarray(im, np.float32) / 255.0

    ma, mb = mask(TEXT_A, x0), mask(TEXT_B, x0 + wa)
    m = np.maximum(ma, mb)
    ys = np.where(m.max(axis=1) > 0.5)[0]
    top, bottom = ys[0], ys[-1]
    yy = (np.arange(h, dtype=np.float32)[:, None] - top) / float(bottom - top)
    yy = np.repeat(yy, w, axis=1)

    # a grain of our own: scorch marks that creep up from the bottom
    rng = np.random.default_rng(13)
    grain = ndimage.gaussian_filter(rng.random((h, w)).astype(np.float32), 5 * SS)
    grain = (grain - grain.min()) / (grain.max() - grain.min())
    fine = ndimage.gaussian_filter(rng.random((h, w)).astype(np.float32), 1.2 * SS)
    fine = (fine - fine.min()) / (fine.max() - fine.min())
    t = yy + (grain - 0.5) * 0.22

    # hot at the top, glowing, then scorched
    hot = [(0.0, (255, 250, 200)), (0.22, (255, 214, 70)), (0.50, (255, 138, 16)),
           (0.78, (214, 58, 10)), (1.0, (120, 22, 8))]
    hotter = [(0.0, (255, 255, 235)), (0.25, (255, 236, 130)), (0.55, (255, 176, 40)),
              (0.82, (240, 96, 14)), (1.0, (160, 40, 10))]
    fill = gradient(hot, t) * ma[..., None] + gradient(hotter, t) * mb[..., None]
    fill = fill / np.maximum((ma + mb)[..., None], 1e-6)
    # embers: darker specks low down
    speck = np.clip((fine - 0.56) * 6.0, 0.0, 1.0) * np.clip((yy - 0.45) * 2.2, 0.0, 1.0)
    fill = fill * (1.0 - 0.45 * speck[..., None])
    # light on the upper edges, shade on the lower ones
    shift = 3 * SS
    up = np.roll(m, shift, axis=0)
    up[:shift] = 0
    rim = np.clip(m - up, 0.0, 1.0)
    down = np.roll(m, -shift, axis=0)
    down[-shift:] = 0
    shade = np.clip(m - down, 0.0, 1.0)
    fill = fill + (255.0 - fill) * (0.55 * rim[..., None])
    fill = fill * (1.0 - 0.42 * shade[..., None])
    fill = np.clip(fill, 0, 255) / 255.0

    # the dark edge, and a smoky shadow beyond it
    edge = ndimage.grey_dilation(m, size=(7 * SS + 1, 7 * SS + 1))
    edge = ndimage.gaussian_filter(edge, 0.8 * SS)
    smoke = ndimage.gaussian_filter(ndimage.grey_dilation(m, size=(11 * SS + 1, 11 * SS + 1)), 9 * SS)
    smoke = np.clip(smoke * 1.35, 0.0, 1.0)

    out = np.zeros((h, w, 4), np.float32)
    out = over(out, np.broadcast_to(np.array([0.10, 0.02, 0.01], np.float32), (h, w, 3)), smoke * 0.62)
    out = over(out, np.broadcast_to(np.array([0.13, 0.035, 0.02], np.float32), (h, w, 3)), np.clip(edge, 0, 1))
    out = over(out, fill, m)

    im = Image.fromarray((np.clip(out, 0, 1) * 255.0 + 0.5).astype(np.uint8), "RGBA")
    im = im.resize((W, H), Image.LANCZOS)

    # the seed: the letters on the fire's grid (the lower two thirds of it) -
    # their upper parts feed most
    feed = m * np.clip(1.15 - yy * 0.75, 0.25, 1.0)
    rows = GH * H // FIELD_H
    small = Image.fromarray((np.clip(feed, 0, 1) * 255.0 + 0.5).astype(np.uint8), "L").resize((GW, rows), Image.BOX)
    seed = Image.new("L", (GW, GH), 0)
    seed.paste(small, (0, GH - rows))
    return im, seed


# --- the fire, as the game works it out (BurningLogo.cpp) ---

PALETTE = [  # heat -> (r, g, b, a)
    (0.00, (255, 80, 0, 0)),
    (0.10, (255, 96, 0, 40)),
    (0.26, (255, 122, 4, 150)),
    (0.44, (255, 160, 20, 225)),
    (0.64, (255, 212, 70, 248)),
    (0.84, (255, 246, 180, 255)),
    (1.00, (255, 255, 240, 255)),
]


def palette(heat):
    heat = np.clip(heat, 0.0, 1.0)
    out = np.zeros(heat.shape + (4,), np.float32)
    for (p0, c0), (p1, c1) in zip(PALETTE, PALETTE[1:]):
        k = np.clip((heat - p0) / (p1 - p0), 0.0, 1.0)[..., None]
        seg = (heat >= p0)[..., None]
        out = np.where(seg, np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k, out)
    return out


class Fire:
    """Row 0 is the top of the picture; heat rises towards it.

    Every cell takes the heat of the cells under it - the one below and its
    neighbours, and now and then one a step to the side instead - less a
    little that is lost on the way up.  The letters feed it, and not
    evenly: hot spots come and go along them, a few cells wide, and over
    each a tongue of flame stands up, leans and dies down.
    """

    SPOT = 6          # cells to a hot spot
    EVERY = 5         # steps a hot spot lasts

    def __init__(self, seed, rng):
        self.seed = np.asarray(seed, np.float32) / 255.0
        self.heat = np.zeros((GH, GW), np.float32)
        self.rng = rng
        self.steps = 0
        n = GW // self.SPOT + 2
        self.spots = rng.random(n).astype(np.float32)
        self.next = rng.random(n).astype(np.float32)

    def step(self):
        h = self.heat
        if self.steps % self.EVERY == 0:
            self.spots = self.next
            self.next = self.rng.random(self.spots.size).astype(np.float32)
        k = (self.steps % self.EVERY) / float(self.EVERY)
        self.steps += 1
        below = np.vstack([h[1:], np.zeros((1, GW), np.float32)])        # the row under each row
        below2 = np.vstack([h[2:], np.zeros((2, GW), np.float32)])
        left = np.roll(below, 1, axis=1)
        right = np.roll(below, -1, axis=1)
        left[:, 0] = 0
        right[:, -1] = 0
        rise = (below * 3.0 + left + right + below2) / 6.0
        # (a step to the side, one cell in four)
        pick = self.rng.integers(0, 8, size=(GH, GW))
        rise = np.where(pick == 0, left, np.where(pick == 1, right, rise))
        cool = 0.004 + 0.024 * self.rng.random((GH, GW)).astype(np.float32)
        h = np.maximum(rise - cool, 0.0)
        # fed from the letters, through hot spots that come and go
        x = np.arange(GW)
        at = x // self.SPOT
        frac = (x % self.SPOT) / float(self.SPOT)
        now = self.spots[at] * (1 - frac) + self.spots[at + 1] * frac
        then = self.next[at] * (1 - frac) + self.next[at + 1] * frac
        spot = now * (1 - k) + then * k
        spot = np.clip((spot - 0.20) * 1.6, 0.0, 1.0) ** 1.5
        feed = self.seed * (0.34 + 0.66 * spot[None, :]) * (0.80 + 0.20 * self.rng.random((GH, GW)).astype(np.float32))
        self.heat = np.maximum(h, feed)

    def picture(self):
        return palette(self.heat)


def preview(logo, seed, path):
    rng = np.random.default_rng(7)
    fire = Fire(seed, rng)
    for _ in range(150):
        fire.step()
    frames = []
    skies = [((96, 150, 214), (190, 214, 236)), ((24, 34, 60), (70, 60, 80)), ((226, 232, 240), (160, 190, 220))]
    for n in range(3):
        for _ in range(17):
            fire.step()
        top, bot = skies[n]
        t = np.linspace(0.0, 1.0, FIELD_H, dtype=np.float32)[:, None, None]
        sky = np.array(top, np.float32) * (1 - t) + np.array(bot, np.float32) * t
        sky = np.repeat(sky, W, axis=1)
        flames = Image.fromarray(fire.picture().astype(np.uint8), "RGBA").resize((W, FIELD_H), Image.BILINEAR)
        frame = Image.fromarray(sky.astype(np.uint8), "RGB").convert("RGBA")
        frame.alpha_composite(flames)
        frame.alpha_composite(logo, (0, FIELD_H - H))
        frames.append(frame)
    sheet = Image.new("RGBA", (W, FIELD_H * len(frames)))
    for n, frame in enumerate(frames):
        sheet.paste(frame, (0, n * FIELD_H))
    sheet.convert("RGB").save(path)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    logo, seed = letters()
    logo.save(out + "/burnlogo.png", optimize=True)
    seed.convert("RGB").save(out + "/burnseed.png", optimize=True)
    if "--preview" in sys.argv:
        preview(logo, seed, sys.argv[sys.argv.index("--preview") + 1])
    print("make_logo: burnlogo.png %dx%d, burnseed.png %dx%d" % (W, H, GW, GH))


if __name__ == "__main__":
    main()
