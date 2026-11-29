#!/usr/bin/env python3
# Makes what version 14 of the phone game adds to look at and to hear:
#
#   models    data/accessories/phone/<name>/<name>.txt with their textures -
#             a powder keg, a boxing glove, a magnet, a bomber and its
#             bombs, a drone ... (made of simple shapes: tools/s3dmesh.py)
#   icons     the shop's 16x16 pictures of the eleven new things
#   sounds    a few short ones the game had nothing like for
#
# All of it goes into the classic game's data (globalmods/none), where the
# Apocalypse mod finds it too.
# Usage: make_v14_assets.py <globalmods dir>
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s3dmesh import Mesh, write_model, write_bmp, noise, shade

base = sys.argv[1]
models = base + '/none/data/accessories/phone'

def clamp(c): return tuple(max(0, min(255, v)) for v in c)

# ---------------------------------------------------------------------------
# textures (64 x 64)

def plain(colour, grain=0.08, seed=1):
    return lambda x, y: shade(colour, 1.0 - grain + 2 * grain * noise(x, y, seed))

def wood(x, y):
    c = (150, 100, 55)
    f = 0.85 + 0.25 * noise(x // 2, y // 9, 3) + 0.1 * noise(x, y, 4)
    if x % 8 == 0: f *= 0.55                      # between two staves
    return shade(c, f)

def cuff(x, y):
    if 22 <= y < 42: return shade((200, 30, 30), 0.9 + 0.2 * noise(x, y, 5))
    return shade((240, 240, 235), 0.92 + 0.12 * noise(x, y, 6))

def rocket(x, y):
    if 10 <= y < 16 or 44 <= y < 50: return (50, 110, 220)
    return shade((245, 245, 245), 0.94 + 0.1 * noise(x, y, 7))

def drill(x, y):
    f = 0.55 if ((x + y * 2) % 16) < 5 else 1.0
    return shade((185, 190, 198), f * (0.92 + 0.14 * noise(x, y, 8)))

def band(colour, band_colour, lo, hi, seed):
    return lambda x, y: shade(band_colour if lo <= y < hi else colour, 0.9 + 0.2 * noise(x, y, seed))

def camo(x, y):
    n = 0.5 * noise(x // 9, y // 9, 11) + 0.3 * noise(x // 4, y // 4, 12) + 0.2 * noise(x, y, 13)
    if n < 0.38: return (70, 84, 60)
    if n < 0.62: return (104, 116, 84)
    return (128, 132, 118)

def electric(x, y):
    n = noise(x // 3, y // 3, 21)
    m = noise(x // 5, y // 2, 22)
    if abs(n - m) < 0.05: return (255, 255, 255)
    return shade((40, 90, 255), 0.75 + 0.5 * noise(x, y, 23))

def swirl(x, y):
    a = math.atan2(y - 32, x - 32) + math.hypot(x - 32, y - 32) * 0.18
    f = 0.5 + 0.5 * math.sin(a * 3)
    return (int(150 + 100 * f), int(120 + 110 * f), 255)

def wrap(x, y):
    if 26 <= x < 38 or 26 <= y < 38: return shade((250, 205, 50), 0.92 + 0.14 * noise(x, y, 31))
    f = 0.9 + 0.2 * noise(x, y, 32)
    if ((x // 6) + (y // 6)) % 2 == 0: f *= 0.9
    return shade((205, 35, 45), f)

def stripes(x, y):
    return (215, 40, 40) if (x // 8) % 2 == 0 else (245, 245, 240)

def pebble(x, y):
    return shade((150, 150, 145), 0.75 + 0.5 * noise(x // 2, y // 2, 41))

def tex(folder, name, fn):
    write_bmp('%s/%s/%s.bmp' % (models, folder, name), 64, 64, lambda x, y: clamp(fn(x, y)))

def folder(name):
    os.makedirs('%s/%s' % (models, name), exist_ok=True)
    return name

def cyl(mesh, r, y0, y1, segments=10, capped=True):
    profile = [(0, y0), (r, y0), (r, y1), (0, y1)] if capped else [(r, y0), (r, y1)]
    return mesh.lathe(profile, segments)

# ---------------------------------------------------------------------------
# the models

def keg():
    f = folder('keg')
    tex(f, 'wood', wood); tex(f, 'iron', plain((62, 62, 68))); tex(f, 'fuse', plain((230, 220, 180)))
    staves = Mesh('Staves', 0).lathe([(0, 0), (5.2, 0), (6.0, 3), (6.5, 9), (6.0, 15), (5.2, 18), (0, 18)], 12)
    hoops = Mesh('Hoops', 1)
    hoops.torus(6.25, 0.45, 4.0, 14, 6).torus(6.25, 0.45, 14.0, 14, 6)
    fuse = Mesh('Fuse', 2)
    cyl(fuse, 0.45, 18.0, 21.5, 6)
    write_model('%s/%s/keg.txt' % (models, f), [staves, hoops, fuse],
        [('Wood', 'wood.bmp', None, 0.0), ('Iron', 'iron.bmp', None, 0.0), ('Fuse', 'fuse.bmp', None, 0.2)])

def glove():
    f = folder('glove')
    tex(f, 'leather', plain((205, 28, 28), 0.1, 51)); tex(f, 'cuff', cuff); tex(f, 'spring', plain((170, 175, 185)))
    fist = Mesh('Fist', 0)
    fist.ball((0, 6, 0), (5.0, 6.0, 4.5), 12, 8)
    fist.ball((4.6, 4.0, 0.6), (2.0, 3.3, 2.1), 8, 6)
    wrist = Mesh('Cuff', 1).lathe([(0, -6), (3.8, -6), (3.8, -1), (4.5, 0.4), (0, 0.4)], 12)
    spring = Mesh('Spring', 2)
    for i in range(4):
        spring.torus(2.3, 0.4, -7.2 - 1.7 * i, 12, 6)
    write_model('%s/%s/glove.txt' % (models, f), [fist, wrist, spring],
        [('Leather', 'leather.bmp', None, 0.0), ('Cuff', 'cuff.bmp', None, 0.0), ('Spring', 'spring.bmp', None, 0.0)])

def magnet():
    f = folder('magnet')
    tex(f, 'red', plain((215, 28, 28), 0.08, 61)); tex(f, 'steel', plain((210, 214, 220), 0.06, 62))
    red = Mesh('Horseshoe', 0)
    red.add(Mesh('', 0).torus(5.0, 1.7, 0.0, 12, 8, 0.0, math.pi).turn('x', 90))
    for x in (-5.0, 5.0):
        red.add(cyl(Mesh('', 0), 1.7, 0.0, 6.0, 8, False).shift((x, 0, 0)))
    steel = Mesh('Poles', 1)
    for x in (-5.0, 5.0):
        steel.add(Mesh('', 0).lathe([(1.7, 6.0), (1.7, 9.0), (0, 9.0)], 8).shift((x, 0, 0)))
    write_model('%s/%s/magnet.txt' % (models, f), [red, steel],
        [('Red', 'red.bmp', None, 0.0), ('Steel', 'steel.bmp', None, 0.1)])

def swap():
    f = folder('swap')
    tex(f, 'core', swirl); tex(f, 'violet', plain((175, 95, 235), 0.05, 71)); tex(f, 'cyan', plain((70, 215, 240), 0.05, 72))
    core = Mesh('Core', 0).ball((0, 0, 0), (2.8, 2.8, 2.8), 12, 8)
    one = Mesh('RingOne', 1).torus(4.8, 0.6, 0.0, 18, 6)
    two = Mesh('RingTwo', 2).torus(4.8, 0.6, 0.0, 18, 6).turn('x', 90)
    write_model('%s/%s/swap.txt' % (models, f), [core, one, two],
        [('Core', 'core.bmp', None, 0.6), ('Violet', 'violet.bmp', None, 0.4), ('Cyan', 'cyan.bmp', None, 0.4)])

def fins(mesh, outline, count=4, thickness=0.35):
    for i in range(count):
        mesh.add(Mesh('', 0).plate(outline, thickness).turn('y', 360.0 * i / count))
    return mesh

def weather():
    f = folder('weather')
    tex(f, 'body', rocket); tex(f, 'sun', plain((250, 210, 60), 0.05, 81)); tex(f, 'blue', plain((50, 110, 220), 0.05, 82))
    tex(f, 'cloud', plain((250, 250, 255), 0.03, 83))
    body = cyl(Mesh('Body', 0), 1.7, -9.0, 4.0, 10)
    nose = Mesh('Nose', 1).lathe([(1.7, 4.0), (1.2, 6.8), (0, 9.0)], 10)
    tail = fins(Mesh('Fins', 2), [(1.6, -9.0), (4.2, -10.6), (4.2, -8.2), (1.6, -4.0)])
    cloud = Mesh('Cloud', 3)
    for i in range(6):
        a = 2 * math.pi * i / 6
        cloud.ball((2.4 * math.cos(a), 1.0 + 0.3 * (i % 2), 2.4 * math.sin(a)), (1.25, 1.0, 1.25), 6, 4)
    write_model('%s/%s/weather.txt' % (models, f), [body, nose, tail, cloud],
        [('Body', 'body.bmp', None, 0.0), ('Sun', 'sun.bmp', None, 0.3), ('Blue', 'blue.bmp', None, 0.0),
         ('Cloud', 'cloud.bmp', None, 0.3)])

def drill_model():
    f = folder('drill')
    tex(f, 'bit', drill); tex(f, 'shaft', plain((70, 72, 80), 0.08, 91)); tex(f, 'collar', plain((235, 170, 40), 0.06, 92))
    bit = Mesh('Bit', 0).lathe([(3.3, 0.5), (2.2, 5.0), (1.0, 8.5), (0, 10.5)], 12)
    shaft = cyl(Mesh('Shaft', 1), 2.0, -8.0, -1.0, 10)
    collar = Mesh('Collar', 2).lathe([(0, -1.0), (3.3, -1.0), (3.3, 0.5), (0, 0.5)], 12)
    write_model('%s/%s/drill.txt' % (models, f), [bit, shaft, collar],
        [('Bit', 'bit.bmp', None, 0.0), ('Shaft', 'shaft.bmp', None, 0.0), ('Collar', 'collar.bmp', None, 0.0)])

def marker():
    f = folder('marker')
    tex(f, 'can', band((98, 108, 62), (225, 35, 35), 24, 40, 101)); tex(f, 'cap', plain((40, 42, 40), 0.08, 102))
    can = cyl(Mesh('Can', 0), 2.0, -4.0, 4.0, 10)
    cap = cyl(Mesh('Cap', 1), 1.0, 4.0, 5.4, 8)
    write_model('%s/%s/marker.txt' % (models, f), [can, cap],
        [('Can', 'can.bmp', None, 0.0), ('Cap', 'cap.bmp', None, 0.0)])

def bomber():
    f = folder('bomber')
    tex(f, 'camo', camo); tex(f, 'glass', plain((30, 52, 96), 0.05, 111)); tex(f, 'engine', plain((48, 50, 54), 0.08, 112))
    hull = Mesh('Hull', 0).lathe([(0, -14), (1.2, -13), (2.0, -6), (2.2, 4), (1.6, 10), (0, 14)], 10)
    wings = Mesh('Wings', 0)
    wings.plate([(2, -3), (16, -6), (16, -3), (2, 3)], 0.5)
    wings.plate([(-2, 3), (-16, -3), (-16, -6), (-2, -3)], 0.5)
    wings.plate([(1, -13), (6, -14.5), (6, -13), (1, -10)], 0.4)
    wings.plate([(-1, -10), (-6, -13), (-6, -14.5), (-1, -13)], 0.4)
    wings.plate([(-8, 1.5), (-13.5, 6.5), (-14.5, 6.5), (-13.5, 1.5)], 0.4, 'x')
    glass = Mesh('Cockpit', 1).ball((0, 8.0, 1.5), (1.0, 2.3, 0.9), 8, 5)
    engines = Mesh('Engines', 2)
    for x in (-7.0, 7.0):
        engines.add(Mesh('', 0).lathe([(0, -3), (1.0, -3), (1.15, 2), (0.7, 3), (0, 3)], 8).shift((x, -1.5, -1.3)))
    write_model('%s/%s/bomber.txt' % (models, f), [hull, wings, glass, engines],
        [('Camo', 'camo.bmp', None, 0.0), ('Glass', 'glass.bmp', None, 0.1), ('Engine', 'engine.bmp', None, 0.0)])

def airbomb():
    f = folder('airbomb')
    tex(f, 'body', band((72, 80, 52), (240, 200, 40), 50, 58, 121)); tex(f, 'fins', plain((45, 48, 42), 0.08, 122))
    body = Mesh('Body', 0).lathe([(0, -6), (1.2, -5.5), (2.2, -1), (2.3, 2), (1.6, 5), (0, 7)], 10)
    tail = fins(Mesh('Fins', 1), [(1.0, -8.0), (3.0, -9.5), (3.0, -8.5), (1.0, -5.0)])
    tail.torus(3.0, 0.3, -9.0, 12, 5)
    write_model('%s/%s/airbomb.txt' % (models, f), [body, tail],
        [('Body', 'body.bmp', None, 0.0), ('Fins', 'fins.bmp', None, 0.0)])

def orb():
    f = folder('orb')
    tex(f, 'spark', electric); tex(f, 'coil', plain((235, 185, 55), 0.06, 131))
    core = Mesh('Core', 0).ball((0, 0, 0), (3.0, 3.0, 3.0), 12, 8)
    coils = Mesh('Coils', 1)
    coils.add(Mesh('', 0).torus(3.9, 0.35, 0.0, 16, 5))
    coils.add(Mesh('', 0).torus(3.9, 0.35, 0.0, 16, 5).turn('x', 60))
    coils.add(Mesh('', 0).torus(3.9, 0.35, 0.0, 16, 5).turn('x', -60))
    write_model('%s/%s/orb.txt' % (models, f), [core, coils],
        [('Spark', 'spark.bmp', None, 1.0), ('Coil', 'coil.bmp', None, 0.2)])

def drone():
    f = folder('drone')
    tex(f, 'body', plain((52, 54, 60), 0.08, 141)); tex(f, 'rotor', plain((185, 190, 200), 0.04, 142))
    tex(f, 'lens', plain((14, 14, 18), 0.05, 143)); tex(f, 'led', plain((255, 45, 45), 0.02, 144))
    body = Mesh('Body', 0).ball((0, 0, 0), (2.4, 1.0, 2.4), 10, 6)
    for a in (45, -45):
        body.add(Mesh('', 0).box((-6.4, -0.2, -0.35), (6.4, 0.2, 0.35)).turn('y', a))
    rotors = Mesh('Rotors', 1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = 4.5 * sx, 4.5 * sz
            body.add(cyl(Mesh('', 0), 0.6, 0.0, 1.0, 6).shift((x, 0, z)))
            rotors.add(Mesh('', 0).lathe([(0, 1.1), (2.9, 1.1), (2.9, 1.22), (0, 1.22)], 12).shift((x, 0, z)))
    for sx in (-1, 1):
        body.add(Mesh('', 0).box((1.6 * sx - 0.15, -2.2, -2.6), (1.6 * sx + 0.15, -2.0, 2.6)))
        body.add(Mesh('', 0).box((1.6 * sx - 0.12, -2.0, -1.6), (1.6 * sx + 0.12, -0.6, -1.4)))
        body.add(Mesh('', 0).box((1.6 * sx - 0.12, -2.0, 1.4), (1.6 * sx + 0.12, -0.6, 1.6)))
    lens = Mesh('Camera', 2).ball((0, -1.2, 0), (0.8, 0.8, 0.8), 8, 5)
    led = Mesh('Light', 3).ball((0, 0.9, 1.6), (0.35, 0.35, 0.35), 6, 4)
    write_model('%s/%s/drone.txt' % (models, f), [body, rotors, lens, led],
        [('Body', 'body.bmp', None, 0.0), ('Rotor', 'rotor.bmp', None, 0.2), ('Lens', 'lens.bmp', None, 0.0),
         ('Led', 'led.bmp', None, 1.0)])

def gift():
    f = folder('gift')
    tex(f, 'wrap', wrap); tex(f, 'bow', plain((250, 205, 50), 0.06, 151))
    box = Mesh('Box', 0).box((-3.2, -3.2, -3.2), (3.2, 3.2, 3.2))
    bow = Mesh('Bow', 1)
    bow.ball((-1.4, 3.9, 0), (1.5, 0.9, 1.0), 8, 5).ball((1.4, 3.9, 0), (1.5, 0.9, 1.0), 8, 5)
    bow.ball((0, 3.7, 0), (0.6, 0.6, 0.6), 6, 4)
    write_model('%s/%s/gift.txt' % (models, f), [box, bow],
        [('Wrap', 'wrap.bmp', None, 0.0), ('Bow', 'bow.bmp', None, 0.1)])

def stone():
    f = folder('stone')
    tex(f, 'pebble', pebble)
    s = Mesh('Stone', 0).ball((0, 0, 0), (3.4, 4.0, 1.0), 12, 6)
    write_model('%s/%s/stone.txt' % (models, f), [s], [('Pebble', 'pebble.bmp', None, 0.0)])

def bucket():
    f = folder('bucket')
    tex(f, 'stripes', stripes); tex(f, 'corn', plain((250, 240, 190), 0.06, 161))
    tub = Mesh('Tub', 0).lathe([(0, -4), (2.6, -4), (3.6, 4)], 12)
    corn = Mesh('Corn', 1)
    for i, (x, y, z) in enumerate([(0, 4.6, 0), (1.9, 4.2, 0.4), (-1.8, 4.3, 0.6), (0.3, 4.2, 1.9), (-0.2, 4.1, -1.9),
                                   (1.2, 5.3, -0.9), (-1.0, 5.4, 0.9)]):
        corn.ball((x, y, z), (1.3, 1.1, 1.3), 6, 4)
    write_model('%s/%s/bucket.txt' % (models, f), [tub, corn],
        [('Stripes', 'stripes.bmp', None, 0.0), ('Corn', 'corn.bmp', None, 0.1)])
    k = Mesh('Kernel', 0)
    k.ball((0, 0, 0), (1.6, 1.4, 1.5), 7, 5).ball((1.3, 0.8, 0.2), (1.2, 1.1, 1.1), 6, 4)
    k.ball((-1.1, 0.9, -0.4), (1.2, 1.0, 1.2), 6, 4).ball((0.1, -1.0, 1.0), (1.0, 0.9, 1.0), 6, 4)
    write_model('%s/%s/kernel.txt' % (models, f), [k], [('Corn', 'corn.bmp', None, 0.15)])

# ---- the weapons the game always had, where their models were plain black shapes ----

def hazard(x, y):
    # yellow, with a band of black and yellow blocks round the middle
    if 26 <= y < 38:
        return (20, 20, 20) if (x // 8) % 2 == 0 else (250, 205, 30)
    return shade((250, 205, 30), 0.9 + 0.2 * noise(x, y, 171))

def dart():
    f = folder('dart')
    tex(f, 'body', plain((245, 245, 245), 0.05, 181)); tex(f, 'red', plain((220, 30, 30), 0.06, 182))
    body = cyl(Mesh('Body', 0), 1.2, -6.0, 3.0, 8)
    nose = Mesh('Nose', 1).lathe([(1.2, 3.0), (0.8, 5.5), (0, 7.5)], 8)
    tail = fins(Mesh('Fins', 1), [(1.1, -6.0), (3.0, -7.4), (3.0, -5.6), (1.1, -2.5)], 3, 0.3)
    write_model('%s/%s/dart.txt' % (models, f), [body, nose, tail],
        [('Body', 'body.bmp', None, 0.0), ('Red', 'red.bmp', None, 0.0)])

def babynuke():
    f = folder('babynuke')
    tex(f, 'body', band((84, 98, 62), (250, 205, 30), 36, 46, 191)); tex(f, 'nose', plain((250, 205, 30), 0.06, 192))
    tex(f, 'fins', plain((48, 52, 44), 0.08, 193))
    body = Mesh('Body', 0).lathe([(0, -7), (1.8, -6), (3.2, -1), (3.3, 3), (2.6, 6)], 12)
    nose = Mesh('Nose', 1).lathe([(2.6, 6), (1.6, 8), (0, 9.2)], 12)
    tail = fins(Mesh('Fins', 2), [(1.4, -9.5), (3.6, -11.0), (3.6, -9.6), (1.4, -6.0)])
    tail.torus(3.6, 0.35, -10.3, 12, 5)
    write_model('%s/%s/babynuke.txt' % (models, f), [body, nose, tail],
        [('Body', 'body.bmp', None, 0.0), ('Nose', 'nose.bmp', None, 0.1), ('Fins', 'fins.bmp', None, 0.0)])

def nuke():
    f = folder('nuke')
    tex(f, 'hazard', hazard); tex(f, 'fins', plain((40, 40, 40), 0.08, 201))
    body = Mesh('Body', 0).lathe([(0, -6), (3.0, -5), (5.0, 0), (5.0, 3), (3.6, 7), (0, 9.5)], 14)
    tail = Mesh('Fins', 1)
    fins(tail, [(2.2, -9.5), (5.4, -11.5), (5.4, -9.5), (2.6, -5.0)])
    # (the square box of a tail that the big ones had)
    for a in range(4):
        tail.add(Mesh('', 0).box((-5.4, -11.5, 5.1), (5.4, -9.3, 5.4)).turn('y', 90 * a))
    write_model('%s/%s/nuke.txt' % (models, f), [body, tail],
        [('Hazard', 'hazard.bmp', None, 0.1), ('Fins', 'fins.bmp', None, 0.0)])

def skull():
    f = folder('skull')
    tex(f, 'body', band((120, 12, 12), (240, 240, 240), 28, 36, 211)); tex(f, 'tip', plain((16, 16, 16), 0.05, 212))
    body = Mesh('Body', 0).lathe([(0, -5), (2.4, -5), (2.4, -1), (1.7, 4)], 10)
    tip = Mesh('Tip', 1).lathe([(1.7, 4), (1.0, 6.5), (0, 8)], 10)
    fins(tip, [(2.2, -5.0), (4.0, -6.6), (4.0, -4.8), (2.2, -1.5)])
    write_model('%s/%s/skull.txt' % (models, f), [body, tip],
        [('Body', 'body.bmp', None, 0.1), ('Tip', 'tip.bmp', None, 0.0)])

def tiles(x, y):
    # a mirror ball: small bright tiles of every colour
    colours = [(255, 60, 60), (255, 200, 40), (70, 230, 90), (60, 200, 255), (130, 90, 255), (255, 90, 220),
               (245, 245, 245)]
    if x % 8 == 0 or y % 8 == 0: return (30, 30, 40)
    return shade(colours[int(noise(x // 8, y // 8, 221) * 6.999)], 0.85 + 0.3 * noise(x // 8, y // 8, 222))

def disco():
    f = folder('disco')
    tex(f, 'tiles', tiles); tex(f, 'cap', plain((200, 205, 215), 0.05, 223))
    ball = Mesh('Ball', 0).ball((0, 0, 0), (3.6, 3.6, 3.6), 14, 9)
    cap = cyl(Mesh('Cap', 1), 0.8, 3.4, 4.6, 8)
    cap.torus(0.9, 0.25, 5.2, 10, 5).turn('z', 0)
    write_model('%s/%s/disco.txt' % (models, f), [ball, cap],
        [('Tiles', 'tiles.bmp', None, 0.5), ('Cap', 'cap.bmp', None, 0.1)])

def flames(base_colour, flame_a, flame_b, seed):
    def fn(x, y):
        # tongues of flame rising from the bottom third
        h = 20 + 10 * math.sin(x * 0.8) + 5 * math.sin(x * 2.1 + 1.0)
        if y > 64 - h: return flame_a if y > 64 - h * 0.55 else flame_b
        return shade(base_colour, 0.9 + 0.2 * noise(x, y, seed))
    return fn

def firecan(name, base_colour, flame_a, flame_b, seed):
    f = folder(name)
    tex(f, 'can', flames(base_colour, flame_a, flame_b, seed)); tex(f, 'cap', plain((60, 60, 64), 0.08, seed + 1))
    can = cyl(Mesh('Can', 0), 2.1, -5.0, 5.0, 12)
    cap = Mesh('Cap', 1).lathe([(2.1, 5.0), (1.2, 6.2), (1.2, 7.0), (0, 7.0)], 10)
    cap.torus(2.2, 0.3, -4.2, 12, 5)
    write_model('%s/%s/%s.txt' % (models, f, name), [can, cap],
        [('Can', 'can.bmp', None, 0.15), ('Cap', 'cap.bmp', None, 0.0)])

def frog():
    f = folder('frog')
    tex(f, 'skin', lambda x, y: shade((60, 175, 60) if noise(x // 5, y // 5, 231) > 0.25 else (220, 215, 70),
        0.9 + 0.2 * noise(x, y, 232)))
    tex(f, 'eye', plain((250, 250, 250), 0.02, 233)); tex(f, 'pupil', plain((10, 10, 10), 0.02, 234))
    tex(f, 'leg', plain((40, 130, 45), 0.08, 235))
    body = Mesh('Body', 0).ball((0, 0, 0), (3.0, 3.6, 2.5), 12, 8)
    eyes = Mesh('Eyes', 1)
    pupils = Mesh('Pupils', 2)
    for sx in (-1, 1):
        eyes.ball((1.4 * sx, 2.3, 2.0), (1.0, 1.0, 1.0), 8, 6)
        pupils.ball((1.5 * sx, 2.9, 2.5), (0.45, 0.45, 0.45), 6, 4)
    legs = Mesh('Legs', 3)
    for sx in (-1, 1):
        legs.ball((2.7 * sx, -1.8, -0.3), (1.2, 2.4, 1.1), 8, 5)
        legs.ball((2.4 * sx, 2.2, -1.2), (0.7, 1.4, 0.6), 6, 4)
    write_model('%s/%s/frog.txt' % (models, f), [body, eyes, pupils, legs],
        [('Skin', 'skin.bmp', None, 0.1), ('Eye', 'eye.bmp', None, 0.3), ('Pupil', 'pupil.bmp', None, 0.0),
         ('Leg', 'leg.bmp', None, 0.0)])

def hog():
    f = folder('hog')
    tex(f, 'bit', lambda x, y: (20, 20, 20) if ((x + y * 2) % 16) < 6 else (250, 200, 30))
    tex(f, 'body', plain((240, 190, 30), 0.08, 241)); tex(f, 'dark', plain((40, 40, 44), 0.08, 242))
    bit = Mesh('Bit', 0).lathe([(3.0, 2.0), (2.2, 6.0), (1.0, 9.0), (0, 10.5)], 12)
    body = Mesh('Body', 1).lathe([(0, -7.0), (2.6, -7.0), (3.0, -2.0), (3.0, 2.0)], 12)
    tracks = Mesh('Tracks', 2)
    for sx in (-1, 1):
        tracks.add(Mesh('', 0).box((3.0 * sx - 0.6, -6.5, -1.2), (3.0 * sx + 0.6, 1.0, 1.2)))
    write_model('%s/%s/hog.txt' % (models, f), [bit, body, tracks],
        [('Bit', 'bit.bmp', None, 0.1), ('Body', 'body.bmp', None, 0.0), ('Dark', 'dark.bmp', None, 0.0)])

for make in (keg, glove, magnet, swap, weather, drill_model, marker, bomber, airbomb, orb, drone, gift, stone, bucket,
             dart, babynuke, nuke, skull, disco, frog, hog):
    make()
firecan('firecan', (205, 40, 30), (255, 220, 60), (255, 140, 30), 251)
firecan('hotcan', (40, 70, 170), (255, 255, 255), (120, 220, 255), 261)

# ---------------------------------------------------------------------------
# the shop's icons: 16 x 16, pure black is see-through (as in the game's own)

PALETTE = {
    '.': (0, 0, 0), 'k': (8, 8, 8), 'w': (236, 236, 236), 'g': (150, 150, 150), 'd': (80, 80, 86),
    'r': (232, 28, 28), 'y': (255, 214, 64), 'o': (255, 140, 30), 'b': (60, 110, 240), 'c': (90, 220, 245),
    'n': (150, 100, 60), 'm': (104, 70, 40), 'p': (240, 60, 190), 'v': (170, 95, 235), 'G': (60, 190, 70),
    'L': (130, 235, 120), 'e': (98, 108, 62),
}

def icon(name, rows):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    write_bmp(base + '/none/data/textures/wicons/' + name, 16, 16, lambda x, y: PALETTE[rows[y][x]])

icon('airstrike.bmp', [
    "................",
    "......ee........",
    "......eee.......",
    ".e....eeee......",
    ".ee..eeeeeeee...",
    ".eeeeeeeeeeeewe.",
    ".ee..eeeeeeee...",
    ".e....eeee......",
    "......eee.......",
    "......ee........",
    "................",
    "...k....k....k..",
    "...k....k....k..",
    "..kyk..kyk..kyk.",
    "...k....k....k..",
    "................"])
icon('kegs.bmp', [
    "................",
    ".......yy.......",
    "......o.........",
    "....mmmmmmm.....",
    "...mnnnnnnnm....",
    "..dddddddddddd..",
    "..mnnmnnmnnmnm..",
    "..mnnmnnmnnmnm..",
    "..mnnmnnmnnmnm..",
    "..mnnmnnmnnmnm..",
    "..dddddddddddd..",
    "...mnnnnnnnm....",
    "....mmmmmmm.....",
    "................",
    "................",
    "................"])
icon('sinkhole.bmp', [
    "................",
    "................",
    "................",
    "....nnnnnnnn....",
    "..nnnmmmmmmnnn..",
    ".nnmmkkkkkkmmnn.",
    ".nmmkkkkkkkkmmn.",
    ".nmkkkkkkkkkkmn.",
    ".nmkkkkkkkkkkmn.",
    ".nmmkkkkkkkkmmn.",
    ".nnmmkkkkkkmmnn.",
    "..nnnmmmmmmnnn..",
    "....nnnnnnnn....",
    "................",
    "................",
    "................"])
icon('chain.bmp', [
    "................",
    "..........cc....",
    ".........cw.....",
    "........cw......",
    ".......cww......",
    "......cwwwwc....",
    ".........wc.....",
    "........wc......",
    ".......wwc......",
    "......cwwwwc....",
    ".........wc.....",
    "........wc......",
    ".......wc.......",
    "......wc........",
    ".....c..........",
    "................"])
icon('shove.bmp', [
    "................",
    "................",
    "......rrrrr.....",
    ".....rrrrrrr....",
    "....rrrrrrrrr...",
    "....rrrrrrrrr.rr",
    "....rrrrrrrrrrrr",
    "....rrrrrrrrrrrr",
    "....rrrrrrrrrrr.",
    ".....rrrrrrrr...",
    "......wwwwww....",
    "......wrrrrw....",
    "......wwwwww....",
    "................",
    "................",
    "................"])
icon('magnet.bmp', [
    "................",
    "................",
    "..www......www..",
    "..www......www..",
    "..rrr......rrr..",
    "..rrr......rrr..",
    "..rrr......rrr..",
    "..rrr......rrr..",
    "..rrr......rrr..",
    "..rrrr....rrrr..",
    "...rrrrrrrrrr...",
    "....rrrrrrrr....",
    ".....rrrrrr.....",
    "................",
    "................",
    "................"])
icon('swapper.bmp', [
    "................",
    "................",
    ".........v......",
    ".........vv.....",
    "..vvvvvvvvvv....",
    "..vvvvvvvvvvv...",
    "..vvvvvvvvvv....",
    ".........vv.....",
    "......c..v......",
    ".....cc.........",
    "....cccccccccc..",
    "...ccccccccccc..",
    "....cccccccccc..",
    ".....cc.........",
    "......c.........",
    "................"])
icon('weather.bmp', [
    "................",
    "...........y....",
    "........y.yyy.y.",
    ".........yyyyy..",
    "....www.yyyyyyy.",
    "...wwwwwwyyyyy..",
    "..wwwwwwwwwyy.y.",
    ".wwwwwwwwwwww...",
    ".wwwwwwwwwwwww..",
    "..wwwwwwwwwww...",
    "................",
    "...b...b...b....",
    "..b...b...b.....",
    "................",
    "....b...b...b...",
    "...b...b...b...."])
icon('drone.bmp', [
    "................",
    "................",
    ".ggggg....ggggg.",
    "...d........d...",
    "...d........d...",
    "...dddddddddd...",
    ".....dddddd.....",
    ".....dddddd.....",
    "...dddddddddd...",
    "...d...kk...d...",
    "...d..krrk..d...",
    ".ggggg.kk.ggggg.",
    "................",
    "................",
    "................",
    "................"])
icon('charm.bmp', [
    "................",
    "....GG....GG....",
    "...GLLG..GLLG...",
    "..GLLLLGGLLLLG..",
    "..GLLLLLLLLLLG..",
    "...GLLLLLLLLG...",
    "....GLLLLLLG....",
    "...GLLLLLLLLG...",
    "..GLLLLLLLLLLG..",
    "..GLLLLGGLLLLG..",
    "...GLLG.GGLLG...",
    "....GG..G.GG....",
    "........G.......",
    ".......G........",
    "......GG........",
    "................"])
icon('insurance.bmp', [
    "................",
    "..bbbbbbbbbbbb..",
    "..bwwwwwwwwwwb..",
    "..bwwwwyywwwwb..",
    "..bwwwyyyywwwb..",
    "..bwwyywwwwwwb..",
    "..bwwwyyywwwwb..",
    "..bwwwwwyywwwb..",
    "..bwwyyyywwwwb..",
    "..bwwwyywwwwwb..",
    "...bwwwwwwwwb...",
    "...bwwwwwwwwb...",
    "....bwwwwwwb....",
    ".....bbwwbb.....",
    ".......bb.......",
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

def charm(t):
    # four notes up, each ringing on
    v = 0.0
    for k, freq in enumerate((880.0, 1108.7, 1318.5, 1760.0)):
        s = t - 0.09 * k
        if s >= 0:
            v += math.sin(2 * math.pi * freq * s) * math.exp(-5.0 * s) * 0.3
            v += math.sin(2 * math.pi * freq * 2 * s) * math.exp(-8.0 * s) * 0.1
    return v

def coins(t):
    # a till: a ring, a rattle of coins, a ring
    v = 0.0
    for start in (0.0, 0.16, 0.24, 0.31, 0.37, 0.5):
        s = t - start
        if s >= 0:
            for freq, amp in ((2637.0, 0.22), (3520.0, 0.16), (4186.0, 0.12), (5274.0, 0.08)):
                v += math.sin(2 * math.pi * freq * (1.0 + 0.03 * start) * s) * math.exp(-22.0 * s) * amp
    s = t - 0.5
    if s >= 0:
        v += math.sin(2 * math.pi * 1568.0 * s) * math.exp(-6.0 * s) * 0.25
    return v

def shove(t):
    # a thump that drops, and air
    freq = 150.0 * math.exp(-4.0 * t) + 45.0
    v = math.sin(2 * math.pi * freq * t) * math.exp(-5.0 * t) * 0.9
    v += rnd(int(t * RATE)) * math.exp(-14.0 * t) * 0.5
    return v

def magnet(t):
    # a hum that climbs and beats
    freq = 70.0 + 190.0 * t / 0.8
    phase = 2 * math.pi * (70.0 * t + 190.0 * t * t / 1.6)
    env = min(1.0, t * 12.0) * min(1.0, (0.8 - t) * 8.0)
    v = (math.sin(phase) * 0.6 + math.sin(phase * 2.0) * 0.25) * env
    return v * (0.7 + 0.3 * math.sin(2 * math.pi * 22.0 * t))

def drill(t):
    # earth giving way: a rumble that grinds
    env = min(1.0, t * 6.0) * min(1.0, (1.3 - t) * 3.0)
    low = 0.0
    i = int(t * RATE)
    for k in range(6):
        low += rnd(i // 14 + k, 3)
    v = low / 6.0 * 1.6 + math.sin(2 * math.pi * 48.0 * t) * 0.5
    return v * env * (0.6 + 0.4 * math.sin(2 * math.pi * 17.0 * t))

def calm(t):
    # the wind drops: a breath falling away, a soft bell
    i = int(t * RATE)
    breath = 0.0
    for k in range(4):
        breath += rnd(i // 3 + k, 5)
    v = breath / 4.0 * math.exp(-3.0 * t) * 0.6
    v += math.sin(2 * math.pi * 659.3 * t) * math.exp(-3.0 * t) * 0.3
    v += math.sin(2 * math.pi * 987.8 * t) * math.exp(-4.0 * t) * 0.15
    return v

def zap(t):
    # a crack and a buzz
    i = int(t * RATE)
    v = rnd(i, 9) * math.exp(-30.0 * t) * 0.9
    buzz = math.sin(2 * math.pi * (900.0 * math.exp(-6.0 * t) + 110.0) * t)
    v += (1.0 if buzz > 0 else -1.0) * math.exp(-7.0 * t) * 0.35
    v += rnd(i // 2, 10) * math.exp(-9.0 * t) * 0.3
    return v

wav('charm.wav', 1.0, charm)
wav('coins.wav', 1.2, coins)
wav('shove.wav', 0.7, shove)
wav('magnet.wav', 0.8, magnet)
wav('drill.wav', 1.3, drill)
wav('calm.wav', 1.2, calm)
wav('zap.wav', 0.6, zap)
print('models, icons and sounds written under', base + '/none/data')
