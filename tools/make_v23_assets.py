#!/usr/bin/env python3
# Makes what version 23 of the phone game adds to look at and to hear, for
# the six weapons that come from three old mods (tools/add_v23_items.py):
#
#   models    data/accessories/phone/<name>/<name>.txt with their textures -
#             a rocket-propelled grenade, a mole, an iron cage with fire in
#             it (made of simple shapes: tools/s3dmesh.py)
#   a figure  data/accessories/phone/infiltrator/ - the Infiltrator of the
#             mod Scavenger Hunt, (c) 2006 Paul Vint ("cbx550f"), GNU General
#             Public License: the mod's model and its two pictures as they
#             are, but for the face.  The picture the figure is skinned with
#             had a photograph of a real person's face on its head; a drawn
#             face - nobody's - is painted over it, as over the faces of the
#             mods' other figures (tools/import_mod_lands.py, paint_faces).
#             Copied only when the mod's data folder is given.
#   icons     the shop's 16x16 pictures of the six
#   a sound   three shots in a row (the Infiltrator's burst)
#
# All of it goes into the classic game's data (globalmods/none), where the
# Apocalypse mod finds it too.
# Usage: make_v23_assets.py <globalmods dir> [<Scavenger Hunt's data dir>]
import math, os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s3dmesh import Mesh, write_model, write_bmp, noise, shade

base = sys.argv[1]
mod_data = sys.argv[2] if len(sys.argv) > 2 else None
models = base + '/none/data/accessories/phone'

def clamp(c): return tuple(max(0, min(255, int(v))) for v in c)

def plain(colour, grain=0.08, seed=1):
    return lambda x, y: shade(colour, 1.0 - grain + 2 * grain * noise(x, y, seed))

def band(colour, band_colour, lo, hi, seed):
    return lambda x, y: shade(band_colour if lo <= y < hi else colour, 0.9 + 0.2 * noise(x, y, seed))

def tex(folder, name, fn):
    write_bmp('%s/%s/%s.bmp' % (models, folder, name), 64, 64, lambda x, y: clamp(fn(x, y)))

def folder(name):
    os.makedirs('%s/%s' % (models, name), exist_ok=True)
    return name

def cyl(mesh, r, y0, y1, segments=10, capped=True):
    profile = [(0, y0), (r, y0), (r, y1), (0, y1)] if capped else [(r, y0), (r, y1)]
    return mesh.lathe(profile, segments)

def fins(mesh, outline, count=4, thickness=0.35):
    for i in range(count):
        mesh.add(Mesh('', 0).plate(outline, thickness).turn('y', 360.0 * i / count))
    return mesh

# ---------------------------------------------------------------------------
# textures

def lava(x, y):
    # molten: bright veins in dark crust
    n = 0.55 * noise(x // 7, y // 7, 301) + 0.3 * noise(x // 3, y // 3, 302) + 0.15 * noise(x, y, 303)
    m = 0.6 * noise(x // 5, y // 9, 304) + 0.4 * noise(x // 2, y // 2, 305)
    if abs(n - m) < 0.07: return (255, 236, 120)
    if abs(n - m) < 0.16: return (255, 140, 30)
    return shade((150, 34, 12), 0.75 + 0.5 * noise(x, y, 306))

def fur(x, y):
    return shade((92, 66, 48), 0.8 + 0.3 * noise(x, y // 3, 311) + 0.08 * noise(x, y, 312))

# ---------------------------------------------------------------------------
# the models (a thing that flies: its nose is at +y)

def rpg():
    # a rocket-propelled grenade: a fat head on a thin tube, four small fins
    f = folder('rpg')
    tex(f, 'head', band((70, 84, 54), (225, 190, 40), 30, 36, 321))
    tex(f, 'tube', plain((58, 62, 56), 0.08, 322))
    tex(f, 'fin', plain((34, 36, 34), 0.08, 323))
    head = Mesh('Head', 0).lathe([(0.75, -1.0), (1.9, 1.2), (2.05, 3.6), (1.5, 6.0), (0.6, 7.6), (0, 8.6)], 10)
    tube = cyl(Mesh('Tube', 1), 0.75, -9.0, -1.0, 8)
    tail = fins(Mesh('Fins', 2), [(0.7, -9.0), (2.3, -10.2), (2.3, -8.8), (0.7, -6.4)], 4, 0.25)
    write_model('%s/%s/rpg.txt' % (models, f), [head, tube, tail],
        [('Head', 'head.bmp', None, 0.0), ('Tube', 'tube.bmp', None, 0.0), ('Fin', 'fin.bmp', None, 0.0)])

def cage():
    # an iron cage, round, with fire in it
    f = folder('cage')
    tex(f, 'lava', lava); tex(f, 'iron', plain((46, 44, 48), 0.12, 331))
    core = Mesh('Core', 0).ball((0, 0, 0), (3.7, 3.7, 3.7), 12, 8)
    bars = Mesh('Bars', 1)
    bars.torus(4.5, 0.42, 0.0, 16, 6)
    bars.add(Mesh('', 1).torus(4.5, 0.42, 0.0, 16, 6).turn('x', 90))
    bars.add(Mesh('', 1).torus(4.5, 0.42, 0.0, 16, 6).turn('z', 90))
    bars.add(Mesh('', 1).torus(3.2, 0.36, 3.2, 14, 6))
    bars.add(Mesh('', 1).torus(3.2, 0.36, -3.2, 14, 6))
    write_model('%s/%s/cage.txt' % (models, f), [core, bars],
        [('Lava', 'lava.bmp', None, 0.7), ('Iron', 'iron.bmp', None, 0.0)])

def mole():
    # a mole, nose first: a dark body, a pink snout, two big paws
    f = folder('mole')
    tex(f, 'fur', fur); tex(f, 'pink', plain((238, 150, 160), 0.06, 341)); tex(f, 'claw', plain((235, 225, 200), 0.06, 342))
    body = Mesh('Body', 0).ball((0, 0, 0), (2.7, 4.4, 2.7), 12, 8)
    snout = Mesh('Snout', 1).lathe([(1.5, 3.3), (0.9, 5.2), (0.45, 6.1), (0, 6.5)], 10)
    paws = Mesh('Paws', 2)
    for side in (-1, 1):
        paws.ball((side * 2.6, 2.2, -0.6), (1.5, 1.0, 0.5), 8, 5)
        for k in (-1, 0, 1):
            paws.add(Mesh('', 2).lathe([(0.26, 0.0), (0, 1.3)], 5).shift((side * (2.6 + 0.6 * k), 3.0, -0.6)))
    tail = Mesh('Tail', 1).lathe([(0, -6.2), (0.3, -5.6), (0.45, -4.2)], 6)
    snout.add(tail)
    write_model('%s/%s/mole.txt' % (models, f), [body, snout, paws],
        [('Fur', 'fur.bmp', None, 0.0), ('Pink', 'pink.bmp', None, 0.1), ('Claw', 'claw.bmp', None, 0.0)])

rpg(); cage(); mole()

# ---------------------------------------------------------------------------
# the Infiltrator's figure, from the mod Scavenger Hunt

def infiltrator():
    f = folder('infiltrator')
    dest = '%s/%s' % (models, f)
    if not mod_data:
        there = all(os.path.exists(dest + '/' + n) for n in ('infiltrator.txt', 'infiltrator.bmp', 'guns.bmp'))
        print('the Infiltrator\'s figure: %s (no mod folder given)' % ('left as it is' if there else 'NOT THERE'))
        return
    src = mod_data + '/accessories/people'
    for n in ('infiltrator.txt', 'infiltrator.bmp', 'guns.bmp'):
        shutil.copyfile(src + '/' + n, dest + '/' + n)
    from import_mod_lands import paint_faces
    done = paint_faces(models, {'people/infiltrator.bmp': f + '/infiltrator.bmp'})
    assert done == [f + '/infiltrator.bmp'], done
    open(dest + '/README.txt', 'w', newline='\n').write(
        'The Infiltrator\'s figure\n'
        '========================\n\n'
        'infiltrator.txt, infiltrator.bmp and guns.bmp come from the Scorched3D mod "Scavenger Hunt",\n'
        '(c) 2006 Paul Vint ("cbx550f"), GNU General Public License (the mod\'s own COPYING is kept at\n'
        'data/modlands/scavenger/COPYING).  The model and guns.bmp are the mod\'s files as they were.\n'
        'infiltrator.bmp had a photograph of a real person\'s face where the figure\'s head is; a drawn face -\n'
        'nobody\'s - is painted over it (tools/make_v23_assets.py of the port\'s source, with the brush of\n'
        'tools/import_mod_lands.py).  The rest of the picture is the mod\'s.\n')
    print('the Infiltrator\'s figure copied from', src, '- a drawn face over the photograph')

infiltrator()

# ---------------------------------------------------------------------------
# the shop's icons: 16 x 16, pure black is see-through (as in the game's own)

PALETTE = {
    '.': (0, 0, 0), 'k': (8, 8, 8), 'w': (236, 236, 236), 'g': (150, 150, 150), 'd': (80, 80, 86),
    'r': (232, 28, 28), 'y': (255, 214, 64), 'o': (255, 140, 30), 'b': (60, 110, 240), 'c': (90, 220, 245),
    'n': (150, 100, 60), 'm': (104, 70, 40), 'p': (240, 60, 190), 'v': (170, 95, 235), 'G': (60, 190, 70),
    'L': (130, 235, 120), 'e': (98, 108, 62), 's': (222, 196, 140), 'i': (170, 230, 255), 'P': (245, 160, 175),
    'E': (64, 76, 46),
}

def icon(name, rows):
    assert len(rows) == 16, (name, len(rows))
    for i, r in enumerate(rows):
        assert len(r) == 16, (name, i, len(r))
    write_bmp(base + '/none/data/textures/wicons/' + name, 16, 16, lambda x, y: PALETTE[rows[y][x]])

# a rocket-propelled grenade, flying up to the right, fire behind it
icon('rpg.bmp', [
    "................",
    "............ee..",
    "...........eeEe.",
    "..........eeyEe.",
    ".........eeeEe..",
    "........eeEEe...",
    ".......ddEe.....",
    "......dd........",
    ".....dd.........",
    "..k.dd..........",
    "..kdd...........",
    ".okkk...........",
    "oyok............",
    ".oy.............",
    "o.o.............",
    "................"])
# the arc of a MIRV, and three rollers under it
icon('rmirv.bmp', [
    "................",
    ".......kk.......",
    "......kwwk......",
    ".....k.kk.k.....",
    "....k..kk..k....",
    "...k...kk...k...",
    "...k...kk...k...",
    "..k....kk....k..",
    "..k....kk....k..",
    "................",
    ".gg....gg....gg.",
    "gddg..gddg..gddg",
    "gdwg..gdwg..gdwg",
    ".gg....gg....gg.",
    "................",
    "................"])
# a pit, rollers going into it
icon('rpit.bmp', [
    "................",
    "....gg..........",
    "...gddg...gg....",
    "...gdwg..gddg...",
    "....gg...gdwg...",
    "..........gg....",
    "nnnn........nnnn",
    "mmmnn......nnmmm",
    "mmmmn..gg..nmmmm",
    "mmmmn.gddg.nmmmm",
    "mmmmn.gdwg.nmmmm",
    "mmmmnn.gg.nnmmmm",
    "mmmmmnnnnnnmmmmm",
    "mmmmmmmmmmmmmmmm",
    "................",
    "................"])
# a mole looking out of its hill
icon('mole.bmp', [
    "................",
    "................",
    "......mmmm......",
    ".....mmmmmm.....",
    "....mmwmmwmm....",
    "....mmkmmkmm....",
    "....mmmPPmmm....",
    "..s.mmmPPmmm.s..",
    ".sssmmmmmmmmsss.",
    ".sssnnnnnnnnsss.",
    "..nnnnnnnnnnnn..",
    ".nnnnnnnnnnnnnn.",
    "nnnnnnnnnnnnnnnn",
    "mnnnnnnnnnnnnnnm",
    "................",
    "................"])
# a round cage, fire in it
icon('inferno.bmp', [
    "................",
    ".....dddddd.....",
    "...dd.y.d.ydd...",
    "..d..yoyd.o..d..",
    ".d..yoood.oy..d.",
    ".d.yooyodooy..d.",
    "d..ooyyodoyoy..d",
    "dddddddddddddddd",
    "d.yoyyrodoyyoy.d",
    "d.oyyrrodryyoo.d",
    ".d.oyrrodrroo.d.",
    ".d..orrrdrro..d.",
    "..d..rrrdrr..d..",
    "...dd..rdr.dd...",
    ".....dddddd.....",
    "................"])
# a dark figure with a rifle
icon('infil.bmp', [
    "................",
    "......ss........",
    ".....ssss.......",
    ".....ssss.......",
    "......ss........",
    "....dddddd......",
    "...dddddddkkkkkk",
    "...dd.ddddk.....",
    "...dd.dddd......",
    "...s..dddd......",
    "......dddd......",
    "......dd.dd.....",
    "......dd.dd.....",
    "......dd.dd.....",
    ".....kkk.kkk....",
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

def burst(t):
    # three shots, a little apart: a crack, a thump under it, a short tail
    v = 0.0
    for k in range(3):
        s = t - 0.12 * k
        if s >= 0:
            v += rnd(int(s * RATE), 91 + k) * math.exp(-70.0 * s) * 0.8
            v += math.sin(2 * math.pi * (150.0 * math.exp(-25.0 * s) + 60.0) * s) * math.exp(-30.0 * s) * 0.6
            v += rnd(int(s * RATE) // 3, 95 + k) * math.exp(-14.0 * s) * 0.12
    return v

wav('burst.wav', 0.6, burst)
print('models, icons and a sound written under', base + '/none/data')
