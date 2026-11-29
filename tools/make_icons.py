#!/usr/bin/env python3
"""Draw the launcher icon (original artwork) for the Android build.

The icon is a small scene in three dimensions, worked out here and not painted: a tank on an island of its own
in the sea, its gun raised and firing - the flash stands at the muzzle, a burst of flame with a white heart.
The scene is described with distance functions (rounded boxes, ellipsoids, capsules, cones), every picture
point sends a ray into it, and what the ray meets is lit by the low sun that stands on the horizon behind it, by
the sky, by the bright sky behind the viewer and by the flash; the tank throws its shadow on the grass.  The
island with its beach, the surf round it, the tank and the flash are the foreground layer of an adaptive icon;
the background layer is what the same camera sees without them: the sea out to the horizon with the sun's path
on it, the sun, the dusk sky and a few bands of cloud.

Produces, for every density bucket:
  ic_launcher.png             legacy 48dp icon (used on Android 7.x)
  ic_launcher_background.png  adaptive icon background layer (108dp)
  ic_launcher_foreground.png  adaptive icon foreground layer (108dp)
  ic_launcher_monochrome.png  the foreground's outline in one colour (themed icons)

usage: make_icons.py <outdir> [preview.png]     (writes <outdir>/<bucket>/<name>.png; with a second argument a
                                                 sheet of how the icon looks under round and square masks)
       make_icons.py --options <sheet.png> <model>...
                                                (a sheet of the icon with each of these models of the game on
                                                 the island, numbered: to choose from)
numpy and PIL only.  The scene takes about a minute to work out.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BUCKETS = {"mdpi": 1.0, "hdpi": 1.5, "xhdpi": 2.0, "xxhdpi": 3.0, "xxxhdpi": 4.0}
SS = 2            # supersampling of the background
# the scene is worked out once, at twice the biggest layer (108dp * 4 = 432); S3D_ICON_MASTER=432 for a quick look
MASTER = int(os.environ.get("S3D_ICON_MASTER", "864"))
# The tank on the island (version 26): one of the game's own models - a name out of tanks.xml, drawn by
# icon_model.py with this scene's camera and lights.  The LAV-25 was picked from six that were shown ("6 - LAV-25";
# `make_icons.py --options <sheet.png> <name>...` draws such a sheet).  S3D_ICON_MODEL names another; an empty
# name brings back the tank this file used to work out of distance functions itself, with the flash at its muzzle.
MODEL = os.environ.get("S3D_ICON_MODEL", "Lav-25 HighDef")
MODEL_LENGTH = float(os.environ.get("S3D_ICON_LENGTH", "2.05"))    # how long it is on the island (the island's grass: 2.3 across)
MODEL_FRAME = float(os.environ.get("S3D_ICON_FRAME", "1.24"))      # the picture is laid round the model and this much of the island
MODEL_GUN_UP = float(os.environ.get("S3D_ICON_GUN", "30"))         # its gun raised by this many degrees
MODEL_YAW = float(os.environ.get("S3D_ICON_YAW", "21"))            # its nose turned toward the viewer


# ---------------------------------------------------------------------------------------------------------------
# the scene: distance functions.  p is an array of points (N, 3); x to the right, y up, z toward the viewer.

def length(v):
    return np.sqrt((v * v).sum(-1))


def sd_round_box(p, c, b, r):
    q = np.abs(p - np.asarray(c)) - np.asarray(b)
    return length(np.maximum(q, 0.0)) + np.minimum(q.max(-1), 0.0) - r


def sd_ellipsoid(p, c, r):
    q = p - np.asarray(c)
    r = np.asarray(r, dtype=float)
    k0 = length(q / r)
    k1 = length(q / (r * r))
    return np.where(k1 > 1e-9, k0 * (k0 - 1.0) / np.maximum(k1, 1e-9), -r.min())


def sd_capsule(p, a, b, r):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    pa = p - a
    ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0.0, 1.0)
    return length(pa - h[:, None] * ba) - r


def sd_cylinder(p, c, axis, r, h, rr):
    """a cylinder along one axis (0, 1 or 2), radius r, half as long as h, its edges rounded by rr"""
    q = p - np.asarray(c)
    a, b = [i for i in range(3) if i != axis]
    d0 = np.sqrt(q[:, a] ** 2 + q[:, b] ** 2) - (r - rr)
    d1 = np.abs(q[:, axis]) - (h - rr)
    return np.minimum(np.maximum(d0, d1), 0.0) + np.sqrt(np.maximum(d0, 0.0) ** 2 + np.maximum(d1, 0.0) ** 2) - rr


def sd_round_cone(p, a, b, r1, r2):
    """from a ball of radius r1 round a to a ball of radius r2 round b, and all between"""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    x2 = ((pa * l2 - ba[None, :] * y[:, None]) ** 2).sum(-1)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d = (np.sqrt(np.maximum(x2 * a2 * il2, 0.0)) + y * rr) * il2 - r1
    d = np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1, d)
    d = np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2, d)
    return d


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


# what things are made of
GROUND, ROCK, HULL, TURRET, BARREL, TRACK, WHEEL = range(7)

ISLAND = 1.16                                 # the radius of the island's grass
SEA = -0.21                                   # the level of the water; the grass is at 0
SHORE = (1.50, 1.40)                          # how far out the beach meets the water, across and toward the viewer
TANK_AT = np.array([-0.13, 0.055, 0.02])      # where the tank stands on it
TANK_YAW = math.radians(21.0)                 # its nose turned a little toward the viewer
GUN_UP = math.radians(46.0)
GUN_ROOT = np.array([0.24, 0.68, 0.0])        # in the tank's own space: x forward, y up
GUN_LENGTH = 0.92
GUN_DIR = np.array([math.cos(GUN_UP), math.sin(GUN_UP), 0.0])
GUN_TIP = GUN_ROOT + GUN_DIR * GUN_LENGTH
WHEELS_X = (-0.52, -0.175, 0.175, 0.52)


def to_tank(p):
    q = p - TANK_AT
    c, s = math.cos(TANK_YAW), math.sin(TANK_YAW)
    return np.stack([q[:, 0] * c + q[:, 2] * s, q[:, 1], -q[:, 0] * s + q[:, 2] * c], axis=-1)


def from_tank(v):
    """a point of the tank's own space, in the world"""
    c, s = math.cos(TANK_YAW), math.sin(TANK_YAW)
    v = np.asarray(v, dtype=float)
    return np.array([v[0] * c - v[2] * s, v[1], v[0] * s + v[2] * c]) + TANK_AT


def scene(p):
    """distance to the nearest thing, and what it is made of"""
    # the island: a round plateau of earth with a low mound on top, and a beach that slopes into the sea
    slab = sd_cylinder(p, (0.0, -0.30, 0.0), 1, ISLAND, 0.30, 0.11)
    beach = sd_ellipsoid(p, (0.03, -0.50, 0.0), (SHORE[0] / 0.689, 0.40, SHORE[1] / 0.689))
    mound = sd_ellipsoid(p, (-0.08, -0.20, 0.0), (0.92, 0.27, 0.86))
    d = smin(smin(slab, beach, 0.14), mound, 0.18)
    m = np.full(len(p), GROUND)

    def add(dist, what):
        nonlocal d, m
        nearer = dist < d
        d = np.where(nearer, dist, d)
        m = np.where(nearer, what, m)

    add(np.minimum(sd_ellipsoid(p, (0.66, 0.045, 0.74), (0.14, 0.105, 0.12)),
                   np.minimum(sd_ellipsoid(p, (0.86, 0.03, 0.58), (0.085, 0.065, 0.075)),
                              np.minimum(sd_ellipsoid(p, (-0.90, 0.04, -0.46), (0.11, 0.09, 0.10)),
                                         sd_ellipsoid(p, (-0.95, -0.13, 0.98), (0.15, 0.10, 0.12))))), ROCK)

    # the tank
    t = to_tank(p)
    near = length(t - np.array([0.25, 0.75, 0.0])) < 1.75          # (the rest of the picture need not ask)
    if near.any() and not MODEL:
        q = t[near]
        tracks = np.minimum(sd_round_box(q, (0.0, 0.175, 0.375), (0.585, 0.045, 0.045), 0.125),
                            sd_round_box(q, (0.0, 0.175, -0.375), (0.585, 0.045, 0.045), 0.125))
        wheels = np.full(len(q), 1e9)
        for wx in WHEELS_X:
            for side in (0.505, -0.505):
                wheels = np.minimum(wheels, sd_cylinder(q, (wx, 0.165, side), 2, 0.128, 0.04, 0.02))
        hull = smin(sd_round_box(q, (0.0, 0.40, 0.0), (0.64, 0.085, 0.29), 0.06),
                    sd_round_box(q, (-0.05, 0.535, 0.0), (0.47, 0.035, 0.25), 0.05), 0.05)
        # (its nose and its tail are sloped)
        hull = np.maximum(hull, (q[:, 0] - 0.60) * 0.60 + (q[:, 1] - 0.47) * 0.80)
        hull = np.maximum(hull, (-q[:, 0] - 0.66) * 0.80 + (q[:, 1] - 0.50) * 0.60)
        turret = smin(sd_ellipsoid(q, (-0.07, 0.665, 0.0), (0.37, 0.215, 0.30)),
                      sd_ellipsoid(q, (0.22, 0.68, 0.0), (0.14, 0.12, 0.13)), 0.06)
        turret = np.minimum(turret, sd_ellipsoid(q, (-0.17, 0.875, 0.07), (0.105, 0.04, 0.105)))
        barrel = np.minimum(sd_capsule(q, GUN_ROOT, GUN_TIP, 0.056),
                            sd_capsule(q, GUN_TIP - GUN_DIR * 0.18, GUN_TIP - GUN_DIR * 0.02, 0.09))
        dn = d[near]
        mn = m[near]
        for dist, what in ((tracks, TRACK), (wheels, WHEEL), (hull, HULL), (turret, TURRET), (barrel, BARREL)):
            nearer = dist < dn
            dn = np.where(nearer, dist, dn)
            mn = np.where(nearer, what, mn)
        d[near] = dn
        m[near] = mn
    return d, m


FLASH_AT = GUN_TIP + GUN_DIR * 0.04           # where the flash begins, in the tank's own space


def tongues():
    """the flash at the muzzle: tongues of flame, each from a root to a point, as (root, point, thickness) in the
    world - a long one ahead along the gun, six short ones spread round it"""
    up = np.array([-GUN_DIR[1], GUN_DIR[0], 0.0])                # across the gun, in its upright plane
    out = np.array([0.0, 0.0, 1.0])                              # across the gun, sideways
    rows = [(from_tank(FLASH_AT), from_tank(FLASH_AT + GUN_DIR * 0.66), 0.125)]
    spread = math.radians(64.0)
    for turn, reach in ((12, 0.43), (62, 0.31), (112, 0.40), (165, 0.30), (215, 0.41), (268, 0.31), (318, 0.39)):
        a = math.radians(turn)
        d = GUN_DIR * math.cos(spread) + (up * math.cos(a) + out * math.sin(a)) * math.sin(spread)
        rows.append((from_tank(FLASH_AT + d * 0.02), from_tank(FLASH_AT + d * reach), 0.082))
    return rows


def flash(p):
    """distance to the flash, and how hot it is there (1 at its heart .. 0 at the points of its tongues)"""
    centre = from_tank(FLASH_AT + GUN_DIR * 0.22)
    heart = from_tank(FLASH_AT + GUN_DIR * 0.05)
    away = length(p - centre)
    d = away - 0.80                                              # (far from it: this much nearer at least)
    heat = np.zeros(len(p))
    near = away < 1.0
    if near.any():
        q = p[near]
        from_heart = length(q - heart)
        dn = from_heart - 0.12
        for a, b, thick in tongues():
            dn = smin(dn, sd_round_cone(q, a, b, thick, 0.004), 0.045)
        d[near] = dn
        heat[near] = 1.0 - np.clip((from_heart - 0.06) / 0.50, 0.0, 1.0)
    return d, heat


# ---------------------------------------------------------------------------------------------------------------
# the picture of the scene

def normalize(v):
    return v / np.maximum(length(v), 1e-12)[..., None]


def march(ro, rd, fn, t0, t1, steps, eps):
    """along every ray from t0: where it meets the scene (t), and whether it does"""
    t = t0.copy()
    hit = np.zeros(len(t), dtype=bool)
    alive = np.arange(len(t))
    for _ in range(steps):
        if not len(alive):
            break
        d = fn(ro[alive] + rd[alive] * t[alive, None])[0]
        t[alive] += d * 0.92
        met = d < eps
        hit[alive[met]] = True
        alive = alive[(~met) & (t[alive] < t1[alive])]
    return t, hit


_camera = {}
_model = {}


def model():
    """the game's model, set down on the island where the worked-out tank stood (None without one)"""
    if not MODEL:
        return None
    if "placed" not in _model:
        import icon_model
        _model["placed"] = icon_model.Placed(icon_model.load(MODEL), (TANK_AT[0] + 0.05, 0.035, TANK_AT[2]),
                                             MODEL_LENGTH, MODEL_YAW, MODEL_GUN_UP)
    return _model["placed"]


def camera():
    """where the picture is taken from: the eye, the three directions of the picture (ahead, right, up), half the
    layer's width at a distance of one - and where the sun stands"""
    if _camera:
        return _camera
    around, above, away = math.radians(-17.0), math.radians(8.0), 5.8
    back = np.array([math.sin(around) * math.cos(above), math.sin(above), math.cos(around) * math.cos(above)])
    forward = -back
    right = normalize(np.cross(forward, np.array([0.0, 1.0, 0.0])))
    up = np.cross(right, forward)
    # The frame: the scene's outermost points - where the beach meets the water, the tank, the flash with its
    # shine - are looked at from the camera, and the picture is laid so that the circle round them is the
    # adaptive icon's safe zone (66 of the layer's 108 dp: what every launcher's mask leaves) with a little air.
    rim = [(0.03 + SHORE[0] * math.cos(a), SEA, SHORE[1] * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)]
    fire = [tuple(b) for a, b, thick in tongues()]
    ahead = np.array(fire[0])
    if MODEL:
        # (the game's model: every corner of it, and the island's grass - its beach and the surf may run out of
        # the safe zone, where a launcher's mask cuts them or not: the model is what the icon shows)
        grass = [(0.03 + MODEL_FRAME * math.cos(a), 0.0, MODEL_FRAME * 0.93 * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)]
        marks = np.concatenate([np.array(grass), model().points])
    else:
        marks = np.array(rim + [tuple(from_tank(GUN_TIP)), tuple(from_tank((-0.17, 0.93, 0.07))),
                                tuple(from_tank((-0.74, 0.2, 0.5))), tuple(from_tank((-0.74, 0.2, -0.5))),
                                tuple(from_tank((0.74, 0.2, 0.5))), tuple(from_tank((0.74, 0.2, -0.5)))]
                         + fire + [tuple(ahead + 0.10 * (right * math.cos(a) + up * math.sin(a))) for a in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)])
    look_at = np.array([0.0, 0.4, 0.0])
    half = 0.3
    for _ in range(4):
        eye = look_at + away * back
        rel = marks - eye
        along = rel @ forward
        sx, sy = (rel @ right) / along, (rel @ up) / along      # (where they are in the picture)
        cx, cy = 0.5 * (sx.min() + sx.max()), 0.5 * (sy.min() + sy.max())
        for _ in range(60):                                       # (the smallest circle round them, near enough)
            far = np.argmax((sx - cx) ** 2 + (sy - cy) ** 2)
            cx += (sx[far] - cx) * 0.06
            cy += (sy[far] - cy) * 0.06
        half = math.sqrt(((sx - cx) ** 2 + (sy - cy) ** 2).max()) / (33.0 / 54.0) * 1.04
        look_at = look_at + (right * cx + up * cy) * away
    eye = look_at + away * back
    # the horizon is where a ray runs level; the sun is going down on it, to the left of the tank - away from the
    # flash, which has the darker sky behind it - and inside what every mask shows
    horizon = -forward[1] / up[1]
    sun = normalize(forward + right * (-0.36 * half) + up * (horizon + 0.045 * half))
    _camera.update(eye=eye, forward=forward, right=right, up=up, half=half, horizon=horizon / half, sun=sun)
    return _camera


def rays(n):
    c = camera()
    ys, xs = np.mgrid[0:n, 0:n]
    u = ((xs + 0.5) / n * 2.0 - 1.0) * c["half"]
    v = (1.0 - (ys + 0.5) / n * 2.0) * c["half"]
    rd = normalize(c["forward"][None, :] + u.reshape(-1, 1) * c["right"][None, :] + v.reshape(-1, 1) * c["up"][None, :])
    return np.repeat(c["eye"][None, :], n * n, axis=0), rd


def render_scene(n):
    """the foreground layer, n by n: (rgb, alpha, glow, plain) as float arrays - the island, the surf round it,
    the tank and its flash, everything that matters inside the round safe zone (66 of the layer's 108 dp)"""
    c = camera()
    eye, forward, right, up, half = c["eye"], c["forward"], c["right"], c["up"], c["half"]
    ro, rd = rays(n)

    # only the rays that pass near the scene are followed
    centre, radius = np.array([0.15, 0.45, 0.0]), 2.75
    oc = ro - centre
    b = (oc * rd).sum(-1)
    disc = b * b - ((oc * oc).sum(-1) - radius * radius)
    near = np.nonzero(disc > 0.0)[0]
    root = np.sqrt(disc[near])
    t0, t1 = -b[near] - root, -b[near] + root
    t, hit = march(ro[near], rd[near], scene, t0, t1, 96, 0.0015)

    # (the sea lies over what is below its level: a ray that meets the water first sees water)
    down = rd[near][:, 1] < -1e-6
    t_sea = np.where(down, (SEA - ro[near][:, 1]) / np.where(down, rd[near][:, 1], -1.0), 1e9)
    wet = hit & (t_sea < t)
    hit = hit & ~wet

    rgb = np.zeros((n * n, 3))
    alpha = np.zeros(n * n)
    plain = np.zeros(n * n)                                     # (the tank and its flash alone: the one-colour layer)
    depth = np.full(n * n, 1e9)
    idx = near[hit]
    p = ro[idx] + rd[idx] * t[hit][:, None]
    depth[idx] = t[hit]

    # the surface's direction, from the distances round the point
    e = 0.0016
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], dtype=float)
    nrm = np.zeros_like(p)
    for i in range(4):
        nrm += k[i] * scene(p + k[i] * e)[0][:, None]
    nrm = normalize(nrm)
    mat = scene(p)[1]

    # what it is made of
    col = np.zeros_like(p)
    wob = np.sin(p[:, 0] * 9.0 + np.sin(p[:, 2] * 7.0) * 1.7) * np.sin(p[:, 2] * 11.0 + p[:, 0] * 3.0)
    ground = mat == GROUND
    grass = np.clip((nrm[:, 1] - 0.50) / 0.22, 0.0, 1.0) * np.clip((p[:, 1] + 0.075) / 0.05, 0.0, 1.0)
    green = np.array([0.27, 0.47, 0.085])[None, :] * (1.0 + 0.15 * wob[:, None])
    # (the beach: sand, darker where the sea has wetted it; the plateau's edge is earth)
    dry = np.clip((p[:, 1] - SEA - 0.015) / 0.05, 0.0, 1.0)
    sand = (np.array([0.62, 0.50, 0.30])[None, :] * (0.55 + 0.45 * dry)[:, None]) * (1.0 + 0.06 * wob[:, None])
    steep = np.clip((0.62 - nrm[:, 1]) / 0.25, 0.0, 1.0) * np.clip((p[:, 1] + 0.17) / 0.05, 0.0, 1.0)
    strata = 0.5 + 0.5 * np.sin(p[:, 1] * 30.0 + np.sin(p[:, 0] * 4.0 + p[:, 2] * 3.0) * 1.4)
    earth = np.array([0.36, 0.215, 0.115])[None, :] * (0.72 + 0.36 * strata[:, None])
    soil = sand * (1.0 - steep[:, None]) + earth * steep[:, None]
    col[ground] = (soil * (1.0 - grass[:, None]) + green * grass[:, None])[ground]
    col[mat == ROCK] = (0.42, 0.40, 0.38)
    col[mat == HULL] = (0.26, 0.375, 0.12)
    col[mat == TURRET] = (0.29, 0.415, 0.135)
    col[mat == BARREL] = (0.15, 0.215, 0.075)
    col[mat == TRACK] = (0.075, 0.075, 0.085)
    wheel = mat == WHEEL
    if wheel.any():
        q = to_tank(p[wheel])
        from_axle = np.min([np.sqrt((q[:, 0] - wx) ** 2 + (q[:, 1] - 0.165) ** 2) for wx in WHEELS_X], axis=0)
        col[wheel] = np.where((from_axle < 0.045)[:, None], (0.10, 0.10, 0.11), (0.37, 0.38, 0.35))

    # light: the low sun that stands on the horizon in the background, behind the scene on the right - it throws
    # the shadows, toward the viewer -, the sky all round, and the bright sky behind the viewer's left shoulder
    key = c["sun"]
    fill = normalize(np.array([-0.52, 0.62, 0.59]))
    shade = np.ones(len(p))
    start = p + nrm * 0.006
    s = np.full(len(p), 0.02)
    alive = np.arange(len(p))
    for _ in range(44):                                           # (the shadow: soft at its edge)
        if not len(alive):
            break
        d = scene(start[alive] + key[None, :] * s[alive, None])[0]
        shade[alive] = np.minimum(shade[alive], np.clip(9.0 * d / s[alive], 0.0, 1.0))
        s[alive] += np.clip(d, 0.012, 0.20)
        alive = alive[(d > 0.0008) & (s[alive] < 4.5)]
    hollow = np.ones(len(p))                                      # (corners and the foot of things are darker)
    for i, step in enumerate((0.03, 0.07, 0.13, 0.21, 0.32)):
        hollow -= np.clip(step - scene(p + nrm * step)[0], 0.0, 1.0) * (0.95 / (1.6 ** i)) / step * 0.22
    if MODEL:
        # (the game's model takes the sun from the grass behind it, and the sky from the grass under it)
        shade *= 1.0 - model().shadow_on(key, p)
        hollow -= 0.55 * model().shadow_on(np.array([0.0, 1.0, 0.0]), p, bias=0.0, spread=3.0)
    hollow = np.clip(hollow, 0.25, 1.0)
    lit = np.clip((nrm * key).sum(-1), 0.0, 1.0) * shade
    front = np.clip(0.25 + 0.75 * (nrm * fill).sum(-1), 0.0, 1.0)
    sky = 0.5 + 0.5 * nrm[:, 1]
    view = -rd[idx]
    gloss = np.clip((nrm * normalize(key[None, :] + view)).sum(-1), 0.0, 1.0) ** 28.0 * shade
    metal = (mat >= HULL)[:, None]
    light = (np.array([1.00, 0.74, 0.42])[None, :] * (2.3 * lit)[:, None]
             + np.array([0.88, 0.86, 0.98])[None, :] * (1.30 * front * hollow)[:, None]
             + (np.array([0.34, 0.28, 0.52])[None, :] * sky[:, None]
                + np.array([0.34, 0.20, 0.11])[None, :] * (1.0 - sky)[:, None]) * (0.66 * hollow)[:, None])
    if not MODEL:
        heart = from_tank(FLASH_AT + GUN_DIR * 0.12)                # (the flash gives light as well)
        to_fire = heart[None, :] - p
        far = length(to_fire)
        fired = np.clip((nrm * to_fire).sum(-1) / np.maximum(far, 1e-6), 0.0, 1.0) / (1.0 + (far / 0.42) ** 2)
        light += np.array([1.0, 0.70, 0.30])[None, :] * (3.2 * fired)[:, None]
    out = col * light + np.array([1.0, 0.80, 0.55])[None, :] * (np.where(metal, 0.55, 0.05) * gloss[:, None])
    rim = (1.0 - np.clip((nrm * view).sum(-1), 0.0, 1.0)) ** 2.5 * np.clip(0.3 + (nrm * key).sum(-1), 0.0, 1.0) * shade
    out += np.array([1.0, 0.62, 0.28])[None, :] * (0.75 * rim)[:, None] * np.where(metal, 1.0, 0.5)   # (the sun on the edges)
    rgb[idx] = 1.0 - np.exp(-1.55 * out)
    alpha[idx] = 1.0
    plain[idx] = np.where((mat >= HULL) & (mat != WHEEL), 1.0, 0.0)

    glow = np.zeros(n * n)
    if MODEL:
        # the game's model: drawn twice as fine as the layer, hidden where the island is nearer to the eye, and
        # laid over what is there
        import icon_model
        fine = 2
        m_rgb, m_cover, m_depth = icon_model.draw(model(), c, n * fine, fill)
        behind = m_depth > np.repeat(np.repeat(depth.reshape(n, n), fine, axis=0), fine, axis=1) + 0.004
        m_cover = np.where(behind, 0.0, m_cover)
        m_depth = np.where(m_cover > 0.0, m_depth, 1e9)
        cover = m_cover.reshape(n, fine, n, fine).mean(axis=(1, 3)).reshape(-1)
        colour = (m_rgb * m_cover[..., None]).reshape(n, fine, n, fine, 3).sum(axis=(1, 3)).reshape(-1, 3) / np.maximum(cover * fine * fine, 1e-6)[:, None]
        nearest = m_depth.reshape(n, fine, n, fine).min(axis=(1, 3)).reshape(-1)
        on = cover > 0.0
        a0 = alpha[on]
        a1 = cover[on]
        rgb[on] = (rgb[on] * (a0 * (1.0 - a1))[:, None] + colour[on] * a1[:, None]) / np.maximum(a0 * (1.0 - a1) + a1, 1e-6)[:, None]
        alpha[on] = a0 * (1.0 - a1) + a1
        plain[:] = 0.0
        plain[on] = cover[on]
        depth = np.minimum(depth, nearest)
    else:
        # the flash: it gives light, it takes none
        t2, hit2 = march(ro[near], rd[near], flash, t0, t1, 64, 0.0012)
        seen = hit2 & (t2 < depth[near])
        jdx = near[seen]
        heat = flash(ro[jdx] + rd[jdx] * t2[seen][:, None])[1]
        white = np.clip((heat - 0.66) / 0.24, 0.0, 1.0)[:, None]
        warm = np.clip(heat / 0.62, 0.0, 1.0)[:, None]
        fire = (np.array([0.96, 0.30, 0.06])[None, :] * (1.0 - warm) + np.array([1.0, 0.70, 0.16])[None, :] * warm)
        fire = fire * (1.0 - white) + np.array([1.0, 0.97, 0.82])[None, :] * white
        rgb[jdx] = fire
        alpha[jdx] = 1.0
        glow[jdx] = np.clip(0.30 + 0.70 * heat, 0.0, 1.0)
        plain[jdx] = 1.0

    # the water round the island: surf where it meets the beach, the sand showing through the shallows - part of
    # this layer, so that it stays with the island; further out it thins away into the background's sea
    nd = near[down]
    q = ro[nd] + rd[nd] * t_sea[down][:, None]
    out = np.sqrt(((q[:, 0] - 0.03) / SHORE[0]) ** 2 + (q[:, 2] / SHORE[1]) ** 2)      # (1 at the water's edge)
    wave = 0.035 * np.sin(np.arctan2(q[:, 2], q[:, 0]) * 9.0) + 0.02 * np.sin(np.arctan2(q[:, 2], q[:, 0]) * 23.0 + 1.3)
    ring = out - 1.0 + wave
    foam = np.clip(1.0 - np.abs(ring - 0.035) / 0.05, 0.0, 1.0) ** 0.8
    foam = np.maximum(foam, 0.55 * np.clip(1.0 - np.abs(ring - 0.17) / 0.035, 0.0, 1.0))
    shallow = np.clip(1.0 - ring / 0.42, 0.0, 1.0) ** 1.6 * (ring > -0.2)
    free = (t_sea[down] < depth[nd]) & (out > 0.55)              # (not behind the tank or the land)
    cover = np.where(free, np.maximum(0.94 * foam, 0.62 * shallow), 0.0)
    tint = (np.array([0.34, 0.66, 0.62])[None, :] * (1.0 - foam[:, None]) + np.array([0.97, 0.97, 0.94])[None, :] * foam[:, None])
    show = cover > 0.003
    kdx = nd[show]
    a0 = alpha[kdx]
    a1 = cover[show]
    rgb[kdx] = (rgb[kdx] * a0[:, None] * (1.0 - a1[:, None]) + tint[show] * a1[:, None]) / np.maximum(a0 * (1.0 - a1) + a1, 1e-6)[:, None]
    alpha[kdx] = a0 * (1.0 - a1) + a1
    return rgb.reshape(n, n, 3), alpha.reshape(n, n), glow.reshape(n, n), plain.reshape(n, n)


_scene = {}


def foreground_master():
    """the foreground layer at MASTER size, as an RGBA picture (the shot's glow laid over it)"""
    if "rgba" not in _scene:
        rgb, alpha, glow, plain = render_scene(MASTER)
        g = Image.fromarray((np.clip(glow, 0.0, 1.0) * 255).astype(np.uint8), "L")
        wide = np.asarray(g.filter(ImageFilter.GaussianBlur(MASTER / 34.0)), dtype=float) / 255.0
        tight = np.asarray(g.filter(ImageFilter.GaussianBlur(MASTER / 120.0)), dtype=float) / 255.0
        halo = np.clip(1.5 * wide + 0.9 * tight, 0.0, 1.0) * 0.80
        tint = np.array([1.0, 0.80, 0.42])
        # (the glow lies over what is there: light added to the scene, a soft shine on the empty sky)
        a = alpha + (1.0 - alpha) * halo
        colour = (rgb * alpha[..., None] + tint[None, None, :] * (halo * (1.0 - alpha))[..., None]) / np.maximum(a, 1e-6)[..., None]
        colour = np.clip(colour + tint[None, None, :] * (0.55 * halo * alpha)[..., None], 0.0, 1.0)
        rgba = np.dstack([colour, a])
        _scene["rgba"] = Image.fromarray((np.clip(rgba, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGBA")
        # the one-colour layer (themed icons): the tank with its wheels cut out and its flash, without the island,
        # moved to the middle of the layer and as big as the safe zone lets it be
        ys, xs = np.nonzero(plain > 0.5)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        glyph = Image.fromarray((plain[y0:y1, x0:x1] * 255).astype(np.uint8), "L")
        fit = 0.46 * MASTER / max(x1 - x0, y1 - y0)
        glyph = glyph.resize((max(1, int((x1 - x0) * fit)), max(1, int((y1 - y0) * fit))), Image.LANCZOS)
        mask = Image.new("L", (MASTER, MASTER), 0)
        mask.paste(glyph, ((MASTER - glyph.width) // 2, (MASTER - glyph.height) // 2))
        mono = Image.new("RGBA", (MASTER, MASTER), (255, 255, 255, 0))
        mono.putalpha(mask)
        _scene["mono"] = mono
    return _scene["rgba"], _scene["mono"]


def scaled(im, size):
    """a picture with see-through parts made smaller without dark seams at its edges"""
    return im.convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")


# ---------------------------------------------------------------------------------------------------------------
# the sky behind it

def sky_colour(t):
    """the dusk sky from the horizon (0) up to the top of the layer (1) and above"""
    stops = [(0.0, (252, 196, 104)), (0.16, (240, 134, 70)), (0.42, (158, 56, 92)), (0.72, (64, 28, 88)), (1.0, (16, 14, 52))]
    t = np.clip(t, 0.0, 1.0)
    out = np.zeros(t.shape + (3,))
    for i in range(len(stops) - 1):
        (t0, c0), (t1, c1) = stops[i], stops[i + 1]
        w = np.clip((t - t0) / (t1 - t0), 0.0, 1.0)[..., None]
        inside = ((t >= t0) & (t <= t1))[..., None]
        out = np.where(inside, np.asarray(c0) * (1.0 - w) + np.asarray(c1) * w, out)
    return out / 255.0


def draw_background(px):
    """108dp background: what the scene's camera sees without the island - the sea out to the horizon, the sun
    on it with its path on the water, the dusk sky, bands of cloud.  px = pixels per dp (already supersampled)."""
    n = int(108 * px)
    c = camera()
    ro, rd = rays(n)
    ys, xs = np.mgrid[0:n, 0:n]
    v = (1.0 - (ys.reshape(-1) + 0.5) / n * 2.0)                     # (the picture's height, -1 .. 1)
    hy = c["horizon"]
    sun = c["sun"]
    to_sun = np.clip((rd * sun).sum(-1), -1.0, 1.0)
    # the sky
    col = sky_colour((v - hy) / (1.0 - hy))
    col += np.array([1.0, 0.80, 0.46])[None, :] * (0.60 * np.clip((to_sun - 0.90) / 0.10, 0.0, 1.0) ** 3)[:, None]
    disc = np.clip((to_sun - math.cos(math.radians(3.3))) / 0.0005, 0.0, 1.0)
    col = col * (1.0 - disc[:, None]) + np.array([1.0, 0.97, 0.80])[None, :] * disc[:, None]
    # the sea: a mirror of that sky at these low angles, darker toward the viewer, ruffled; the sun's path on it
    sea = rd[:, 1] < -1e-5
    t = np.where(sea, (SEA - ro[:, 1]) / np.where(sea, rd[:, 1], -1.0), 0.0)
    q = ro + rd * t[:, None]
    far = np.clip(t / 60.0, 0.0, 1.0)
    w1 = np.sin(q[:, 2] * 5.3 + np.sin(q[:, 0] * 1.9) * 1.4) * np.sin(q[:, 0] * 0.8 + q[:, 2] * 1.7)
    w2 = np.sin(q[:, 2] * 12.7 + q[:, 0] * 2.3 + np.sin(q[:, 0] * 4.1))
    ripple = (0.6 * w1 + 0.4 * w2) / (1.0 + 0.5 * t)                 # (fainter with distance)
    mirror = sky_colour((hy - v) / (1.0 - hy) * 1.25 + 0.03 * ripple)
    deep = np.array([0.05, 0.10, 0.26])
    glance = np.clip(1.0 + rd[:, 1], 0.0, 1.0) ** 6
    water = mirror * (0.52 + 0.38 * glance)[:, None] + deep[None, :] * (1.0 - glance)[:, None] * 0.85
    water *= (1.0 + 0.16 * ripple)[:, None]
    back = np.stack([rd[:, 0] + 0.05 * w1 / (1.0 + 0.2 * t), -rd[:, 1] + 0.012 * w2, rd[:, 2]], axis=-1)
    back = back / np.sqrt((back * back).sum(-1))[:, None]
    shine = np.clip((back * sun).sum(-1), 0.0, 1.0)
    path = np.clip((shine - 0.975) / 0.025, 0.0, 1.0) ** 2 * (0.55 + 0.45 * np.clip(w2 * 1.6, 0.0, 1.0))
    water += np.array([1.0, 0.80, 0.48])[None, :] * (0.95 * path)[:, None]
    haze = np.clip(1.0 - (hy - v) / 0.05, 0.0, 1.0)[:, None] * 0.55   # (the horizon is soft)
    water = water * (1.0 - haze) + sky_colour(np.zeros_like(v)) * haze
    col = np.where(sea[:, None], water, col)
    im = Image.fromarray((np.clip(col, 0.0, 1.0).reshape(n, n, 3) * 255.0 + 0.5).astype(np.uint8), "RGB").convert("RGBA")
    # bands of cloud above the horizon, lit from below
    clouds = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(clouds)
    top = (1.0 - hy) * 0.5 * 108.0                                  # (the horizon, in dp from the top)
    for x, up_, w, h, colour in ((22, 0.80, 30, 2.4, (255, 150, 120, 66)), (66, 0.92, 26, 2.0, (255, 140, 130, 54)),
                                 (90, 0.62, 22, 2.2, (255, 170, 120, 70)), (12, 0.45, 24, 2.0, (255, 180, 130, 64)),
                                 (44, 0.30, 30, 2.0, (255, 208, 150, 72)), (84, 0.22, 26, 1.8, (255, 214, 156, 70))):
        y = top * (1.0 - up_)
        d.ellipse([(x - w) * px, (y - h) * px, (x + w) * px, (y + h) * px], fill=colour)
    return Image.alpha_composite(im, clouds.filter(ImageFilter.GaussianBlur(1.5 * px)))


def render(size_dp, scale, fn, **kw):
    px = scale * SS
    big = fn(px, **kw)
    out = int(round(size_dp * scale))
    return big.resize((out, out), Image.LANCZOS)


def legacy_icon(scale, foreground):
    """48dp icon: the adaptive layers flattened into a rounded square."""
    px = scale * SS
    bg = draw_background(px)
    full = Image.alpha_composite(bg, scaled(foreground, bg.width))
    n = full.width
    # the adaptive viewport shows the middle 72dp of the 108dp layers
    m = int(18 * px)
    crop = full.crop((m, m, n - m, n - m))
    size = int(round(48 * scale))
    big = crop.resize((size * SS, size * SS), Image.LANCZOS)
    mask = Image.new("L", big.size, 0)
    inset = int(2 * scale * SS)
    ImageDraw.Draw(mask).rounded_rectangle([inset, inset, big.width - inset, big.height - inset],
                                           radius=int(9 * scale * SS), fill=255)
    big.putalpha(mask)
    return big.resize((size, size), Image.LANCZOS)


def preview(path, foreground):
    """how it will look: under a round mask, a rounded square, the whole layers, and small"""
    n = 432
    full = Image.alpha_composite(render(108, 4.0, draw_background), scaled(foreground, n))
    m = n // 6
    seen = full.crop((m, m, n - m, n - m))
    sheet = Image.new("RGB", (n * 3 + 40, n + 20), (38, 38, 46))
    sheet.paste(full.convert("RGB"), (10, 10))
    d = ImageDraw.Draw(sheet)
    d.ellipse([10 + n * 21 / 108, 10 + n * 21 / 108, 10 + n * 87 / 108, 10 + n * 87 / 108], outline=(255, 255, 255))
    for i, radius in enumerate((seen.width // 2, seen.width // 5)):
        mask = Image.new("L", seen.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, seen.width - 1, seen.height - 1], radius=radius, fill=255)
        shown = seen.copy()
        shown.putalpha(mask)
        big = shown.resize((n - 72, n - 72), Image.LANCZOS) if i == 0 else shown.resize((300, 300), Image.LANCZOS)
        sheet.paste(big, (n + 20 + 36, 10 + 36) if i == 0 else (2 * n + 30, 10), big)
    x = 2 * n + 30
    for size in (96, 72, 48, 36):
        small = legacy_icon(size / 48.0, foreground)
        sheet.paste(small, (x, n - 100), small)
        x += size + 14
    sheet.save(path)


def options(path, names):
    """a sheet to choose from: the icon as a launcher shows it, with each of these models of the game on the
    island in turn, numbered - big, and small beside it"""
    global MODEL
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    tile, gap, label = 288, 28, 44
    cols = 2
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tile + 96 + gap) + gap, rows * (tile + label + gap) + gap), (30, 31, 38))
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        MODEL = name
        _camera.clear()
        _model.clear()
        _scene.clear()
        foreground, mono = foreground_master()
        n = 432
        full = Image.alpha_composite(render(108, 4.0, draw_background), scaled(foreground, n))
        m = n // 6
        seen = full.crop((m, m, n - m, n - m))
        mask = Image.new("L", seen.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, seen.width - 1, seen.height - 1], radius=seen.width // 5, fill=255)
        seen.putalpha(mask)
        x, y = gap + (i % cols) * (tile + 96 + gap), gap + (i // cols) * (tile + label + gap)
        sheet.paste(seen, (x, y), seen)
        small = legacy_icon(72 / 48.0, foreground)
        sheet.paste(small, (x + tile + 14, y + tile - 72), small)
        d.text((x + 4, y + tile + 8), "%d  %s" % (i + 1, name), fill=(240, 240, 240), font=font)
        print("%d %s" % (i + 1, name), flush=True)
    sheet.save(path)


def main():
    if sys.argv[1] == "--options":
        options(sys.argv[2], sys.argv[3:])
        return
    out = sys.argv[1]
    foreground, mono = foreground_master()
    for bucket, scale in BUCKETS.items():
        d = os.path.join(out, bucket)
        os.makedirs(d, exist_ok=True)
        size = int(round(108 * scale))
        render(108, scale, draw_background).convert("RGB").save(
            os.path.join(d, "ic_launcher_background.png"), optimize=True)
        scaled(foreground, size).save(os.path.join(d, "ic_launcher_foreground.png"), optimize=True)
        scaled(mono, size).save(os.path.join(d, "ic_launcher_monochrome.png"), optimize=True)
        legacy_icon(scale, foreground).save(os.path.join(d, "ic_launcher.png"), optimize=True)
    if len(sys.argv) > 2:
        preview(sys.argv[2], foreground)


if __name__ == "__main__":
    main()
