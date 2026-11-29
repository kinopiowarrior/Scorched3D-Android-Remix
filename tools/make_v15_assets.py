#!/usr/bin/env python3
# Makes what version 15 of the phone game adds to look at and to hear:
#
#   models    data/accessories/phone/<name>/<name>.txt with their textures -
#             a time bomb, a wind-up mouse, a snowball, a bowling ball, a
#             firework and its stars, an ice crystal, a thunder cloud, a
#             stone column, a whirl, a crate, a "wanted" poster
#             (made of simple shapes: tools/s3dmesh.py)
#   icons     the shop's 16x16 pictures of the thirteen new things, and of
#             the two states a tank can be in (frozen, wanted)
#   sounds    a few short ones the game had nothing like for
#
# All of it goes into the classic game's data (globalmods/none), where the
# Apocalypse mod finds it too.
# Usage: make_v15_assets.py <globalmods dir>
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s3dmesh import Mesh, write_model, write_bmp, noise, shade

base = sys.argv[1]
models = base + '/none/data/accessories/phone'

def clamp(c): return tuple(max(0, min(255, int(v))) for v in c)

# ---------------------------------------------------------------------------
# textures (64 x 64)

def plain(colour, grain=0.08, seed=1):
    return lambda x, y: shade(colour, 1.0 - grain + 2 * grain * noise(x, y, seed))

def clock(x, y):
    # a white face, twelve marks, two hands at five to twelve
    dx, dy = x - 32, y - 32
    r = math.hypot(dx, dy)
    if r > 30: return (30, 30, 34)
    if r > 27: return (190, 150, 50)
    a = math.atan2(dx, -dy)                      # 0 at twelve, clockwise
    if 21 <= r <= 25 and abs(((a / (math.pi / 6)) + 0.5) % 1.0 - 0.5) < 0.09: return (20, 20, 20)
    if abs(dx) < 1.6 and -22 <= dy <= 1: return (200, 30, 30)          # the long hand: at twelve
    ha = -math.pi / 6                                                  # the short one: at eleven
    along = dx * math.sin(ha) - dy * math.cos(ha)
    across = dx * math.cos(ha) + dy * math.sin(ha)
    if 0 <= along <= 14 and abs(across) < 1.8: return (20, 20, 20)
    if r < 2.5: return (20, 20, 20)
    return (245, 245, 238)

def fur(x, y):
    return shade((150, 150, 158), 0.82 + 0.3 * noise(x, y // 3, 201) + 0.06 * noise(x, y, 202))

def snow(x, y):
    # packed snow: blue in its hollows, so that it shows on white land and is seen to turn
    f = 0.9 + 0.1 * noise(x // 3, y // 3, 211) + 0.05 * noise(x, y, 212)
    hollow = noise(x // 7, y // 7, 213)
    if hollow > 0.55: return (150 * f, 190 * f, 240 * f)
    return (214 * f, 232 * f, 255 * min(1.0, f + 0.04))

def bowling(x, y):
    # dark and glossy, a swirl of blue in it; three finger holes
    for hx, hy in ((26, 14), (38, 14), (32, 24)):
        if math.hypot(x - hx, y - hy) < 3.2: return (4, 4, 6)
    a = math.sin((x + y * 0.6) * 0.22 + 3.0 * noise(x // 6, y // 6, 221))
    f = 0.5 + 0.5 * a
    return (20 + 20 * f, 24 + 40 * f, 70 + 110 * f)

def rocketpaper(x, y):
    if (x + y) // 8 % 2 == 0: return shade((220, 35, 45), 0.92 + 0.12 * noise(x, y, 231))
    return shade((250, 248, 240), 0.94 + 0.1 * noise(x, y, 232))

def starry(x, y):
    if noise(x // 3, y // 3, 233) > 0.86: return (255, 240, 120)
    return shade((40, 60, 170), 0.9 + 0.2 * noise(x, y, 234))

def ice(x, y):
    n = noise(x // 4, y // 4, 241)
    if abs(noise(x // 2, y // 5, 242) - n) < 0.035: return (255, 255, 255)   # cracks
    f = 0.75 + 0.35 * n
    return (150 * f, 215 * f, 255 * min(1.0, f + 0.1))

def storm(x, y):
    # darker below (y runs down the cloud)
    f = 0.95 - 0.4 * (y / 63.0) + 0.14 * noise(x // 5, y // 5, 251) + 0.05 * noise(x, y, 252)
    return (88 * f, 92 * f, 108 * f)

def stone(x, y):
    f = 0.72 + 0.3 * noise(x // 3, y // 3, 261) + 0.1 * noise(x, y, 262)
    if abs(noise(x // 2, y // 7, 263) - noise(x // 7, y // 2, 264)) < 0.03: f *= 0.5   # cracks
    if y % 16 == 0: f *= 0.7                                                         # courses
    return (158 * f, 152 * f, 140 * f)

def whirl(x, y):
    f = 0.5 + 0.5 * math.sin((x * 0.5 + y * 1.1) * 0.6)
    g = 0.9 + 0.2 * noise(x, y, 271)
    return (clampf(120 + 90 * f) * g, clampf(118 + 88 * f) * g, clampf(112 + 86 * f) * g)

def clampf(v): return max(0.0, min(255.0, v))

QUESTION = ["..####..",
            ".##..##.",
            ".....##.",
            "....##..",
            "...##...",
            "...##...",
            "........",
            "...##..."]

def planks(x, y):
    # boards with dark gaps, an iron band round the edge, a question mark
    if x < 4 or x >= 60 or y < 4 or y >= 60: return shade((70, 72, 78), 0.85 + 0.3 * noise(x, y, 281))
    qx, qy = (x - 16) // 4, (y - 16) // 4
    if 0 <= qx < 8 and 0 <= qy < 8 and QUESTION[qy][qx] == '#': return (250, 215, 60)
    f = 0.82 + 0.25 * noise(x // 14, y // 2, 282) + 0.08 * noise(x, y, 283)
    if (x - 4) % 14 == 0: f *= 0.5
    return shade((168, 118, 64), f)

WANTED = ["#...#..#..#..#.###.###.##..",
          "#...#.#.#.##.#..#..#...#.#.",
          "#.#.#.###.#.##..#..##..#.#.",
          "##.##.#.#.#..#..#..#...#.#.",
          "#...#.#.#.#..#..#..###.##.."]

def poster(x, y):
    # parchment, WANTED across the top, a dark head and shoulders, a price
    paper = shade((222, 196, 140), 0.9 + 0.14 * noise(x // 2, y // 2, 291) + 0.05 * noise(x, y, 292))
    if x < 2 or x >= 62 or y < 2 or y >= 62: return shade((120, 90, 50), 1.0)
    wx, wy = (x - 5) // 2, (y - 6) // 2
    if 0 <= wy < 5 and 0 <= wx < len(WANTED[0]) and WANTED[wy][wx] == '#': return (60, 30, 20)
    if math.hypot(x - 32, y - 30) < 7: return (70, 50, 40)                         # a head
    if 38 <= y < 48 and abs(x - 32) < 13 - (48 - y) * 0.2 and math.hypot(x - 32, (y - 50) * 1.3) < 16: return (70, 50, 40)
    if 52 <= y < 57 and 14 <= x < 50 and (x // 3) % 2 == 0: return (60, 30, 20)       # the price
    return paper

def tex(folder, name, fn):
    write_bmp('%s/%s/%s.bmp' % (models, folder, name), 64, 64, lambda x, y: clamp(fn(x, y)))

def folder(name):
    os.makedirs('%s/%s' % (models, name), exist_ok=True)
    return name

def cyl(mesh, r, y0, y1, segments=10, capped=True):
    profile = [(0, y0), (r, y0), (r, y1), (0, y1)] if capped else [(r, y0), (r, y1)]
    return mesh.lathe(profile, segments)

# ---------------------------------------------------------------------------
# the models.  A thing that stands on the land (a target) has y up and its
# foot at y = 0; a thing that flies or runs has y forward and z up.

def timebomb():
    f = folder('timebomb')
    tex(f, 'iron', plain((30, 30, 34), 0.12, 301)); tex(f, 'clock', clock)
    tex(f, 'brass', plain((205, 160, 60), 0.08, 302)); tex(f, 'lamp', plain((255, 40, 30), 0.03, 303))
    body = Mesh('Body', 0).ball((0, 6.0, 0), (5.2, 5.2, 5.2), 14, 9)
    for x in (-2.6, 2.6):
        body.add(cyl(Mesh('', 0), 0.9, 0.0, 1.6, 6).shift((x, 0, 0)))
    # the face looks out of the front (+z): a disc turned to stand up
    face = Mesh('Face', 1)
    disc = Mesh('', 0).lathe([(0, 0), (3.6, 0), (3.6, 0.5), (0, 0.5)], 16)
    for p, n, uv in disc.tris:
        # (the texture across the disc, not round it)
        q = tuple((p[k][0], p[k][2] + 6.0, p[k][1] + 4.9) for k in range(3))
        nn = tuple((n[k][0], n[k][2], n[k][1]) for k in range(3))
        uu = tuple((0.5 + p[k][0] / 7.6, 0.5 + p[k][2] / 7.6) for k in range(3))
        face.tris.append((q, nn, uu))
    bells = Mesh('Bells', 2)
    for x in (-2.3, 2.3):
        bells.ball((x, 11.3, 0), (1.9, 1.5, 1.9), 8, 5)
    bells.add(Mesh('', 0).box((-0.3, 11.0, -0.3), (0.3, 13.2, 0.3)))
    lamp = Mesh('Lamp', 3).ball((0, 13.6, 0), (0.8, 0.8, 0.8), 6, 4)
    write_model('%s/%s/timebomb.txt' % (models, f), [body, face, bells, lamp],
        [('Iron', 'iron.bmp', None, 0.0), ('Clock', 'clock.bmp', None, 0.25), ('Brass', 'brass.bmp', None, 0.1),
         ('Lamp', 'lamp.bmp', None, 1.0)], flip_v=True)

def mouse():
    f = folder('mouse')
    tex(f, 'fur', fur); tex(f, 'pink', plain((240, 150, 165), 0.06, 311)); tex(f, 'brass', plain((215, 170, 60), 0.08, 312))
    tex(f, 'eye', plain((12, 12, 14), 0.04, 313))
    body = Mesh('Body', 0)
    body.ball((0, -0.5, 2.3), (2.7, 4.6, 2.4), 12, 8)
    body.ball((0, 4.4, 2.0), (1.8, 2.3, 1.7), 10, 6)
    pink = Mesh('Pink', 1)
    pink.ball((0, 6.7, 1.8), (0.55, 0.55, 0.55), 6, 4)
    for x in (-1.5, 1.5):
        pink.ball((x, 3.4, 4.1), (1.3, 0.35, 1.4), 8, 5)
    # (the tail: a thin rod out behind)
    pink.add(cyl(Mesh('', 0), 0.28, -11.0, -4.6, 6).shift((0, 0, 1.0)))
    key = Mesh('Key', 2)
    key.add(Mesh('', 0).box((-0.3, -1.3, 4.4), (0.3, -0.7, 6.6)))
    key.add(Mesh('', 0).torus(1.3, 0.35, 0.0, 12, 6).turn('z', 90).shift((-1.5, -1.0, 7.4)))
    key.add(Mesh('', 0).torus(1.3, 0.35, 0.0, 12, 6).turn('z', 90).shift((1.5, -1.0, 7.4)))
    for x in (-2.5, 2.5):
        key.add(cyl(Mesh('', 0), 1.0, -0.4, 0.4, 8).turn('z', 90).shift((x, -2.2, 0.9)))
        key.add(cyl(Mesh('', 0), 0.8, -0.35, 0.35, 8).turn('z', 90).shift((x * 0.8, 2.6, 0.7)))
    eyes = Mesh('Eyes', 3)
    for x in (-0.9, 0.9):
        eyes.ball((x, 5.6, 2.9), (0.4, 0.4, 0.4), 6, 4)
    write_model('%s/%s/mouse.txt' % (models, f), [body, pink, key, eyes],
        [('Fur', 'fur.bmp', None, 0.0), ('Pink', 'pink.bmp', None, 0.1), ('Brass', 'brass.bmp', None, 0.15),
         ('Eye', 'eye.bmp', None, 0.0)], flip_v=True)

def snowball():
    f = folder('snowball')
    tex(f, 'snow', snow)
    ball = Mesh('Snow', 0).ball((0, 0, 0), (4.2, 4.2, 4.2), 14, 9)
    for i, (x, y, z) in enumerate([(3.0, 1.5, 1.2), (-2.6, 2.2, -1.6), (0.8, -3.0, 2.2), (-1.4, -1.2, -3.2),
                                   (1.8, 2.4, -2.4), (-2.8, -1.8, 1.8)]):
        ball.ball((x, y, z), (1.5, 1.4, 1.5), 7, 5)
    write_model('%s/%s/snowball.txt' % (models, f), [ball], [('Snow', 'snow.bmp', None, 0.35)], flip_v=True)

def bowlingball():
    f = folder('bowling')
    tex(f, 'ball', bowling)
    ball = Mesh('Ball', 0).ball((0, 0, 0), (4.6, 4.6, 4.6), 16, 10)
    write_model('%s/%s/bowling.txt' % (models, f), [ball], [('Ball', 'ball.bmp', None, 0.1)], flip_v=True)

def firework():
    f = folder('firework')
    tex(f, 'paper', rocketpaper); tex(f, 'cap', starry); tex(f, 'stick', plain((180, 140, 90), 0.1, 321))
    tex(f, 'star', plain((255, 250, 210), 0.02, 322))
    body = cyl(Mesh('Body', 0), 1.5, -5.0, 4.0, 10)
    cap = Mesh('Cap', 1).lathe([(1.9, 4.0), (1.3, 6.4), (0, 8.4)], 10)
    cap.add(Mesh('', 0).lathe([(0, 3.6), (1.9, 3.6), (1.9, 4.0)], 10))
    stick = cyl(Mesh('Stick', 2), 0.28, -17.0, -1.0, 5).shift((1.7, 0, 0))
    write_model('%s/%s/firework.txt' % (models, f), [body, cap, stick],
        [('Paper', 'paper.bmp', None, 0.0), ('Cap', 'cap.bmp', None, 0.1), ('Stick', 'stick.bmp', None, 0.0)], flip_v=True)
    star = Mesh('Star', 0)
    star.ball((0, 0, 0), (1.3, 1.3, 1.3), 6, 4)
    for axis in ('x', 'z'):
        star.add(Mesh('', 0).lathe([(0, -3.2), (0.7, 0), (0, 3.2)], 4, flat=True).turn(axis, 90))
    star.add(Mesh('', 0).lathe([(0, -3.2), (0.7, 0), (0, 3.2)], 4, flat=True))
    write_model('%s/%s/star.txt' % (models, f), [star], [('Star', 'star.bmp', None, 1.0)], flip_v=True)

def icebomb():
    f = folder('icebomb')
    tex(f, 'ice', ice); tex(f, 'frost', plain((250, 252, 255), 0.03, 331))
    crystal = Mesh('Crystal', 0).lathe([(0, -6.5), (3.4, -2.6), (4.3, 0.6), (2.6, 4.4), (0, 6.8)], 6, flat=True)
    shards = Mesh('Shards', 1)
    for i in range(6):
        a = 2 * math.pi * (i + 0.5) / 6
        shards.add(Mesh('', 0).lathe([(0, -2.2), (0.9, 0), (0, 2.6)], 4, flat=True)
                   .turn('z', 62).turn('y', math.degrees(a)).shift((4.6 * math.cos(a), 0.4, -4.6 * math.sin(a))))
    write_model('%s/%s/icebomb.txt' % (models, f), [crystal, shards],
        [('Ice', 'ice.bmp', None, 0.4), ('Frost', 'frost.bmp', None, 0.6)], flip_v=True)

def cloud():
    f = folder('cloud')
    tex(f, 'storm', storm); tex(f, 'bolt', plain((255, 235, 80), 0.03, 341))
    puffs = Mesh('Puffs', 0)
    for (x, y, z), (rx, ry, rz) in [((0, 0, 0), (9.5, 4.2, 7.0)), ((7.5, -0.4, 1.0), (6.0, 3.3, 5.0)),
                                    ((-7.5, -0.4, 1.0), (6.0, 3.3, 5.0)), ((3.2, 2.6, -2.2), (5.6, 3.6, 4.6)),
                                    ((-3.4, 2.4, -2.0), (5.4, 3.4, 4.4)), ((0, 1.4, 4.2), (6.0, 3.0, 4.4)),
                                    ((0, 3.6, 0.5), (4.6, 2.8, 4.0))]:
        puffs.ball((x, y, z), (rx, ry, rz), 10, 6)
    # (a bolt hanging out of it, to say what kind of cloud this is)
    bolt = Mesh('Bolt', 1)
    bolt.plate([(-1.4, -3.0), (0.4, -6.4), (1.6, -6.4), (1.2, -3.0)], 0.5)
    bolt.plate([(-0.4, -6.0), (1.6, -6.4), (0.2, -10.6), (-0.4, -10.6)], 0.5)
    write_model('%s/%s/cloud.txt' % (models, f), [puffs, bolt],
        [('Storm', 'storm.bmp', None, 0.0), ('Bolt', 'bolt.bmp', None, 1.0)], flip_v=True)

def column():
    f = folder('column')
    tex(f, 'stone', stone)
    shaft = Mesh('Shaft', 0).lathe([(0, -7.5), (3.4, -7.5), (3.4, -6.2), (2.5, -5.6), (2.5, 5.6), (3.4, 6.2),
                                    (3.4, 7.5), (0, 7.5)], 8)
    write_model('%s/%s/column.txt' % (models, f), [shaft], [('Stone', 'stone.bmp', None, 0.0)], flip_v=True)

def whirlcone():
    f = folder('whirl')
    tex(f, 'whirl', whirl)
    cone = Mesh('Whirl', 0).lathe([(0, -8.0), (0.5, -7.0), (1.4, -3.0), (2.8, 1.5), (4.6, 5.5), (5.2, 7.5), (0, 7.5)], 12)
    write_model('%s/%s/whirl.txt' % (models, f), [cone], [('Whirl', 'whirl.bmp', None, 0.15)], flip_v=True)

def crate():
    f = folder('crate')
    tex(f, 'planks', planks)
    box = Mesh('Box', 0).box((-4.5, 0.0, -4.5), (4.5, 9.0, 4.5))
    write_model('%s/%s/crate.txt' % (models, f), [box], [('Planks', 'planks.bmp', None, 0.1)], flip_v=True)

def wantedposter():
    f = folder('poster')
    tex(f, 'poster', poster)
    sheet = Mesh('Sheet', 0).box((-4.2, -5.2, -0.2), (4.2, 5.2, 0.2))
    write_model('%s/%s/poster.txt' % (models, f), [sheet], [('Poster', 'poster.bmp', None, 0.2)], flip_v=True)

timebomb(); mouse(); snowball(); bowlingball(); firework(); icebomb(); cloud(); column(); whirlcone(); crate()
wantedposter()

# ---------------------------------------------------------------------------
# the shop's icons: 16 x 16, pure black is see-through (as in the game's own)

PALETTE = {
    '.': (0, 0, 0), 'k': (8, 8, 8), 'w': (236, 236, 236), 'g': (150, 150, 150), 'd': (80, 80, 86),
    'r': (232, 28, 28), 'y': (255, 214, 64), 'o': (255, 140, 30), 'b': (60, 110, 240), 'c': (90, 220, 245),
    'n': (150, 100, 60), 'm': (104, 70, 40), 'p': (240, 60, 190), 'v': (170, 95, 235), 'G': (60, 190, 70),
    'L': (130, 235, 120), 'e': (98, 108, 62), 's': (222, 196, 140), 'i': (170, 230, 255), 'P': (245, 160, 175),
}

def icon(name, rows):
    assert len(rows) == 16, (name, len(rows))
    for i, r in enumerate(rows):
        assert len(r) == 16, (name, i, len(r))
    write_bmp(base + '/none/data/textures/wicons/' + name, 16, 16, lambda x, y: PALETTE[rows[y][x]])

icon('timebomb.bmp', [
    "................",
    "....yy....yy....",
    "...yyyy..yyyy...",
    "....yy.rr.yy....",
    ".....dddddd.....",
    "...dddwwwwddd...",
    "..ddwwwkwwwwdd..",
    "..dwwwwkwwwwwd..",
    ".ddwwwwkwwwwwdd.",
    ".ddwwwwkkkwwwdd.",
    ".ddwwwwwwwwwwdd.",
    "..dwwwwwwwwwwd..",
    "..ddwwwwwwwwdd..",
    "...dddwwwwddd...",
    "....dd....dd....",
    "................"])
icon('mouse.bmp', [
    "................",
    "................",
    "..........yy....",
    ".........y..y...",
    "..PP......yy....",
    ".PPPP.....y.....",
    "..PPgggggggg....",
    "..ggggggggggg...",
    ".gkggggggggggg..",
    "Pggggggggggggg.P",
    ".ggggggggggggPP.",
    "..gggggggggg....",
    "...dd....dd.....",
    "...dd....dd.....",
    "................",
    "................"])
icon('snowball.bmp', [
    "................",
    "................",
    "......wwww......",
    "....wwwwwwww....",
    "...wwwwwwwwww...",
    "..wwwwwwwwwwii..",
    "..wwwwwwwwwwii..",
    ".wwwwwwwwwwwiii.",
    ".wwwwwwwwwwiiii.",
    ".wwwwwwwwwiiiii.",
    "..wwwwwwwiiiii..",
    "..wwwwwiiiiiii..",
    "...wiiiiiiiii...",
    "....iiiiiiii....",
    "......iiii......",
    "................"])
icon('bowling.bmp', [
    "................",
    "................",
    "......bbbb......",
    "....bbbbbbbb....",
    "...bbkbbkbbbb...",
    "..bbbkbbkbbbbb..",
    "..bbbbbbbbbbbb..",
    ".bbbbbkbbbbbbbb.",
    ".bbbbbkbbbbbbbb.",
    ".bbbbbbbbbbbbdd.",
    "..bbbbbbbbbbdd..",
    "..bbbbbbbbbddd..",
    "...bbbbbbdddd...",
    "....bbdddddd....",
    "......dddd......",
    "................"])
icon('fireworks.bmp', [
    "....y......r....",
    ".y..y..y..r.r...",
    "..y.y.y....r....",
    "...yyy....c.....",
    "yyyyoyyyy.c.c...",
    "...yyy...ccccc..",
    "..y.y.y...c.c...",
    ".y..y..y..c.....",
    "....y...........",
    ".......G..p.....",
    "......GGG.p.p...",
    ".......G.ppppp..",
    "..........p.p...",
    "...n......p.....",
    "..n.............",
    ".n.............."])
icon('freeze.bmp', [
    "................",
    ".......i........",
    "....i..i..i.....",
    ".....i.i.i......",
    "..i...iii...i...",
    "...i..wiw..i....",
    "....iiwiwii.....",
    ".iiiiwwwwwiiii..",
    "....iiwiwii.....",
    "...i..wiw..i....",
    "..i...iii...i...",
    ".....i.i.i......",
    "....i..i..i.....",
    ".......i........",
    "................",
    "................"])
icon('cloud.bmp', [
    "................",
    ".....dddd.......",
    "...ddddddddd....",
    "..ddddddddddd...",
    ".dddddddddddddd.",
    ".dddddddddddddd.",
    "..dddddddddddd..",
    "......yy........",
    ".....yy.........",
    "....yyyy....c...",
    "......yy...c....",
    ".....yy.........",
    "..c.yy....c.....",
    ".c..y....c......",
    "................",
    "................"])
icon('pillar.bmp', [
    "................",
    "....gggggggg....",
    "....gwwwwwwg....",
    ".....gggggg.....",
    ".....gwgggd.....",
    ".....gwgggd.....",
    ".....gwgggd.....",
    ".....gwgggd.....",
    ".....gwgggd.....",
    ".....gwgggd.....",
    ".....gwgggd.....",
    ".....gggggg.....",
    "....gwwwwwwg....",
    "..GGggggggggGG..",
    ".GGGGGGGGGGGGGG.",
    "................"])
icon('tornado.bmp', [
    "................",
    ".gggggggggggggg.",
    "..wwwwwwwwwwww..",
    "...gggggggggg...",
    "....wwwwwwwww...",
    "....ggggggg.....",
    ".....wwwwww.....",
    "......ggggg.....",
    "......wwww......",
    ".......ggg......",
    ".......ww.......",
    "......gg........",
    "......w.........",
    ".....g..n.......",
    "...nnnnnn.......",
    "................"])
icon('flare.bmp', [
    "................",
    "......www.......",
    ".....w...w......",
    "....w.....w.....",
    "....w.....w.....",
    ".....k...k......",
    "......k.k.......",
    ".....nnnnn......",
    "....nnnnnnn.....",
    "....nmyyymn.....",
    "....nmmymmn.....",
    "....nmmymmn.....",
    "....nmmmmmn.....",
    "....nmmymmn.....",
    "....nnnnnnn.....",
    "................"])
icon('bounty.bmp', [
    "................",
    "..ssssssssssss..",
    "..smmsmmsmmsms..",
    "..ssssssssssss..",
    "..ssssmmmmssss..",
    "..sssmmmmmmsss..",
    "..sssmmmmmmsss..",
    "..ssssmmmmssss..",
    "..sssmmmmmmsss..",
    "..ssmmmmmmmmss..",
    "..ssssssssssss..",
    "..ssyyysyyysss..",
    "..ssssssssssss..",
    "..ssssssssssss..",
    "................",
    "................"])
icon('anchor.bmp', [
    "................",
    ".......gg.......",
    "......g..g......",
    "......g..g......",
    ".......gg.......",
    ".....gggggg.....",
    ".......gg.......",
    ".......gg.......",
    ".......gg.......",
    ".g.....gg.....g.",
    ".gg....gg....gg.",
    ".ggg...gg...ggg.",
    "..ggg..gg..ggg..",
    "...gggggggggg...",
    ".....gggggg.....",
    "................"])
icon('repairbot.bmp', [
    "................",
    ".......r........",
    ".......d........",
    "....dddddddd....",
    "....dwwwwwwd....",
    "....dwcwwcwd....",
    "....dwwwwwwd....",
    "....dddddddd....",
    "..g..dddddd..g..",
    "..gggdGGGGdggg..",
    ".....dGwwGd.....",
    ".....dGGGGd.....",
    ".....dddddd.....",
    "......d..d......",
    ".....dd..dd.....",
    "................"])
icon('frozen.bmp', [
    "................",
    ".......w........",
    "....w..w..w.....",
    ".....w.w.w......",
    "..w...www...w...",
    "...w..wiw..w....",
    "....wwiiiww.....",
    ".wwwwiiiiiwwww..",
    "....wwiiiww.....",
    "...w..wiw..w....",
    "..w...www...w...",
    ".....w.w.w......",
    "....w..w..w.....",
    ".......w........",
    "................",
    "................"])
icon('wanted.bmp', [
    "................",
    "..yyyyyyyyyyyy..",
    "..yrryrryrryry..",
    "..yyyyyyyyyyyy..",
    "..yyyymmmmyyyy..",
    "..yyymmmmmmyyy..",
    "..yyymmmmmmyyy..",
    "..yyyymmmmyyyy..",
    "..yyymmmmmmyyy..",
    "..yymmmmmmmmyy..",
    "..yyyyyyyyyyyy..",
    "..yyrrryrrryyy..",
    "..yyyyyyyyyyyy..",
    "..yyyyyyyyyyyy..",
    "................",
    "................"])

# ---------------------------------------------------------------------------
# sounds: 22050 Hz, 16 bit, one channel

RATE = 22050

def wav(name, seconds, fn):
    n = int(RATE * seconds)
    samples = bytearray()
    for i in range(n):
        v = max(-1.0, min(1.0, fn(i / RATE)))
        samples += struct.pack('<h', int(v * 30000))
    header = b'RIFF' + struct.pack('<I', 36 + len(samples)) + b'WAVEfmt ' + \
        struct.pack('<IHHIIHH', 16, 1, 1, RATE, RATE * 2, 2, 16) + b'data' + struct.pack('<I', len(samples))
    open(base + '/none/data/wav/misc/' + name, 'wb').write(header + bytes(samples))

def rnd(i, seed=0):
    return noise(i, seed, 77) * 2.0 - 1.0

def tick(t):
    # tick, tock, tick, tock: a clockwork
    v = 0.0
    for k in range(4):
        s = t - 0.22 * k
        if s >= 0:
            freq = 2100.0 if k % 2 == 0 else 1500.0
            v += math.sin(2 * math.pi * freq * s) * math.exp(-60.0 * s) * 0.8
            v += rnd(int(s * RATE), 31 + k) * math.exp(-140.0 * s) * 0.5
    return v

def squeak(t):
    # wound up - a ratchet, faster and faster - and let go with a squeak
    v = 0.0
    if t < 0.45:
        k = int(18.0 * t * (1.0 + 2.0 * t))
        s = t - (-1.0 + math.sqrt(1.0 + 8.0 * k / 18.0)) / 4.0 if k > 0 else t
        if s >= 0: v += rnd(int(s * RATE), 41) * math.exp(-220.0 * s) * 0.7
    else:
        s = t - 0.45
        freq = 2300.0 + 900.0 * math.sin(2 * math.pi * 3.2 * s) + 600.0 * s
        env = min(1.0, s * 40.0) * math.exp(-4.5 * s)
        v += math.sin(2 * math.pi * freq * s) * env * 0.6
        v += math.sin(2 * math.pi * freq * 2.0 * s) * env * 0.15
    return v

def freeze(t):
    # ice forming: a crackle that thins out, glassy notes falling over it
    i = int(t * RATE)
    v = 0.0
    if noise(i // 40, 3, 51) > 0.6 + 0.35 * t: v += rnd(i, 52) * 0.5 * math.exp(-2.0 * t)
    for k, freq in enumerate((3136.0, 2637.0, 2093.0, 1568.0)):
        s = t - 0.11 * k
        if s >= 0: v += math.sin(2 * math.pi * freq * s) * math.exp(-7.0 * s) * 0.22
    return v

def tornado(t):
    # wind that howls up and dies down
    i = int(t * RATE)
    env = min(1.0, t * 2.0) * min(1.0, (3.0 - t) * 1.2)
    low = 0.0
    for k in range(8):
        low += rnd(i // 6 + k, 61)
    low /= 8.0
    howl = math.sin(2 * math.pi * (180.0 + 90.0 * math.sin(2 * math.pi * 0.7 * t)) * t)
    return (low * 1.8 + howl * 0.18 * (0.5 + 0.5 * math.sin(2 * math.pi * 1.3 * t))) * env * 0.8

def wanted(t):
    # a whistle - two notes, the second one bent - and a twang
    v = 0.0
    for start, f0, f1 in ((0.0, 988.0, 988.0), (0.28, 1319.0, 1175.0)):
        s = t - start
        if 0 <= s < 0.45:
            freq = f0 + (f1 - f0) * s / 0.45
            vib = 1.0 + 0.012 * math.sin(2 * math.pi * 6.0 * s)
            env = min(1.0, s * 30.0) * min(1.0, (0.45 - s) * 8.0)
            v += math.sin(2 * math.pi * freq * vib * s) * env * 0.45
    s = t - 0.75
    if s >= 0:
        v += math.sin(2 * math.pi * (196.0 + 60.0 * math.exp(-9.0 * s)) * s) * math.exp(-5.0 * s) * 0.5
    return v

def bowl(t):
    # a ball into the pins: a thud, and wood clattering
    i = int(t * RATE)
    v = math.sin(2 * math.pi * (90.0 * math.exp(-6.0 * t) + 50.0) * t) * math.exp(-9.0 * t) * 0.8
    for k, start in enumerate((0.02, 0.07, 0.11, 0.17, 0.24, 0.33)):
        s = t - start
        if s >= 0:
            v += math.sin(2 * math.pi * (900.0 + 170.0 * k) * s) * math.exp(-55.0 * s) * 0.35
            v += rnd(int(s * RATE), 71 + k) * math.exp(-90.0 * s) * 0.25
    return v

def prize(t):
    # three notes up and a shimmer: something good
    v = 0.0
    for k, freq in enumerate((784.0, 988.0, 1319.0)):
        s = t - 0.1 * k
        if s >= 0:
            v += math.sin(2 * math.pi * freq * s) * math.exp(-5.0 * s) * 0.3
            v += math.sin(2 * math.pi * freq * 3.0 * s) * math.exp(-9.0 * s) * 0.08
    s = t - 0.3
    if s >= 0: v += math.sin(2 * math.pi * 2637.0 * s) * math.exp(-4.0 * s) * 0.12 * (0.6 + 0.4 * math.sin(2 * math.pi * 11 * s))
    return v

def firework(t):
    # a bang high up, and a crackle of sparks after it
    i = int(t * RATE)
    v = rnd(i // 2, 81) * math.exp(-12.0 * t) * 0.9
    v += math.sin(2 * math.pi * 70.0 * t) * math.exp(-8.0 * t) * 0.6
    if t > 0.15 and noise(i // 25, 5, 82) > 0.78: v += rnd(i, 83) * 0.45 * math.exp(-2.2 * (t - 0.15))
    return v

wav('tick.wav', 1.0, tick)
wav('squeak.wav', 1.1, squeak)
wav('freeze.wav', 1.0, freeze)
wav('tornado.wav', 3.0, tornado)
wav('wanted.wav', 1.3, wanted)
wav('bowl.wav', 0.6, bowl)
wav('prize.wav', 1.0, prize)
wav('firework.wav', 1.3, firework)
print('models, icons and sounds written under', base + '/none/data')
