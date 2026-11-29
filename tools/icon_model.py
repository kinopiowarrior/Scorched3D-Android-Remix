#!/usr/bin/env python3
"""One of the game's own tank models, drawn for the launcher icon.

make_icons.py works its scene out from distance functions - the island, the sea, the sky.  Since version 26 the
tank that stands on the island is no longer one of those but a model out of the game's data
(game/data/globalmods/none/data/tanks.xml names them): its triangles are read here, set down on the island and
drawn with the icon's own camera and lights, so that it sits in the picture as the old tank did - lit by the low
sun behind it and by the sky, and throwing its shadow on the grass.

  load(name)                the model's parts, in the game's space (z up)
  Placed(parts, ...)        the same set down in the icon's world (x right, y up, z toward the viewer)
  draw(placed, camera, n)   the picture: colour, cover, how far each point is from the eye
  shadow_on(placed, points) how much of the sun the model takes from points of the world (0 .. 1)

The two kinds of file the game reads are read as it reads them: MilkShape's text files with their own texture
coordinates and materials (common/3dsparse/MSModelFactory.cpp: y and z change places), and 3ds max's ASCII export
with one skin laid over the model from three sides (ASEModelFactory.cpp: calculateTexCoords).
numpy and PIL only.
"""
import math
import os
import re

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", "game", "data", "globalmods", "none"))


def tank_entry(name):
    """what tanks.xml says of the model with this name: ("MilkShape", file, None) or ("ase", mesh, skin)"""
    text = open(os.path.join(MOD, "data", "tanks.xml"), encoding="latin-1").read()
    for body in re.findall(r"<tank>(.*?)</tank>", text, re.S):
        if re.search(r"<name>([^<]*)</name>", body).group(1).strip() != name:
            continue
        m = re.search(r'<model[^>]*type="([^"]*)"[^>]*>(.*?)</model>', body, re.S)
        kind, inner = m.group(1), m.group(2)
        if kind.lower() == "ase":
            mesh = re.search(r"<mesh>([^<]*)</mesh>", inner).group(1).strip()
            skin = re.search(r"<skin>([^<]*)</skin>", inner).group(1).strip()
            return "ase", os.path.join(MOD, mesh), os.path.join(MOD, skin)
        return "MilkShape", os.path.join(MOD, inner.strip()), None
    raise KeyError("no tank model called %r in tanks.xml" % name)


def picture(path):
    if not path or not os.path.exists(path):
        return None
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def load_milkshape(path):
    lines = [l.strip() for l in open(path, encoding="latin-1").read().split("\n")]
    i = 0
    while not lines[i].startswith("Meshes:"):
        i += 1
    count = int(lines[i].split()[1])
    i += 1
    raw = []
    for _ in range(count):
        m = re.match(r'"([^"]*)" \d+ (-?\d+)', lines[i])
        i += 1
        material = int(m.group(2))
        nv = int(lines[i]); i += 1
        verts = np.array([[float(f) for f in lines[i + k].split()[1:6]] for k in range(nv)], dtype=np.float64).reshape(nv, 5)
        i += nv
        nn = int(lines[i]); i += 1
        norms = np.array([[float(f) for f in lines[i + k].split()[:3]] for k in range(nn)], dtype=np.float64).reshape(nn, 3)
        i += nn
        nt = int(lines[i]); i += 1
        tris = np.array([[int(f) for f in lines[i + k].split()[1:7]] for k in range(nt)], dtype=np.int64).reshape(nt, 6)
        i += nt
        raw.append((m.group(1), material, verts, norms, tris))
    while not lines[i].startswith("Materials:"):
        i += 1
    nm = int(lines[i].split()[1])
    i += 1
    materials = []
    for _ in range(nm):
        diffuse = [float(f) for f in lines[i + 2].split()[:3]]
        tex = lines[i + 7].strip('"').replace(".\\", "").replace("\\", "/")
        i += 9
        materials.append((np.array(diffuse), picture(os.path.join(os.path.dirname(path), tex)) if tex else None))
    parts = []
    for name, material, verts, norms, tris in raw:
        if not len(tris):
            continue
        colour, tex = materials[material] if 0 <= material < len(materials) else (np.array([0.7, 0.7, 0.7]), None)
        # (the game: x stays, MilkShape's y - its up - is the game's z, its z the game's y)
        pos = verts[:, [0, 2, 1]]
        nrm = norms[:, [0, 2, 1]] if len(norms) else None
        parts.append(dict(name=name, pos=pos[tris[:, :3]], uv=verts[:, 3:5][tris[:, :3]],
                          nrm=nrm[tris[:, 3:6]] if nrm is not None else None, tex=tex, colour=colour))
    return parts


def load_ase(path, skin):
    text = open(path, encoding="latin-1").read()
    tex = picture(skin)
    parts = []
    for block in text.split("*GEOMOBJECT")[1:]:
        name = re.search(r'\*NODE_NAME\s+"([^"]*)"', block).group(1)
        verts = np.array([[float(a), float(b), float(c)] for a, b, c in
                          re.findall(r"\*MESH_VERTEX\s+\d+\s+(\S+)\s+(\S+)\s+(\S+)", block)])
        faces = np.array([[int(a), int(b), int(c)] for a, b, c in
                          re.findall(r"\*MESH_FACE\s+\d+:\s+A:\s+(\d+)\s+B:\s+(\d+)\s+C:\s+(\d+)", block)], dtype=np.int64)
        if not len(faces):
            continue
        vn = np.array([[float(a), float(b), float(c)] for a, b, c in
                       re.findall(r"\*MESH_VERTEXNORMAL\s+\d+\s+(\S+)\s+(\S+)\s+(\S+)", block)])
        nrm = vn.reshape(-1, 3, 3) if len(vn) == 3 * len(faces) else None
        parts.append(dict(name=name, pos=verts[faces], uv=None, nrm=nrm, tex=tex, colour=np.array([0.7, 0.7, 0.7])))
    # the one skin, laid over the model from the three sides (ASEModelFactory::calculateTexCoords): a face takes
    # the side its normal points to most
    allp = np.concatenate([p["pos"].reshape(-1, 3) for p in parts])
    lo, hi = allp.min(0), allp.max(0)
    for p in parts:
        q = (p["pos"] - lo) / np.maximum(hi - lo, 1e-9)
        if p["nrm"] is not None:
            face = p["nrm"].sum(1)
        else:
            face = np.cross(p["pos"][:, 1] - p["pos"][:, 0], p["pos"][:, 2] - p["pos"][:, 0])
        a = np.abs(face)
        side = np.where((a[:, 0] >= a[:, 1]) & (a[:, 0] >= a[:, 2]), 0, np.where((a[:, 1] >= a[:, 0]) & (a[:, 1] >= a[:, 2]), 1, 2))
        uv = np.zeros(q.shape[:2] + (2,))
        sx, sy, sz = (side == 0)[:, None], (side == 1)[:, None], (side == 2)[:, None]
        u = np.where(sx, q[..., 1], np.where(sy, q[..., 0] / 2, q[..., 0] / 2 + 0.5))
        v = np.where(sx, q[..., 2] / 2, np.where(sy, q[..., 2] / 2 + 0.5, q[..., 1] / 2 + 0.5))
        # (the game's v counts from the picture's bottom; a row of the picture here counts from its top)
        uv[..., 0], uv[..., 1] = u, 1.0 - v
        p["uv"] = uv
    return parts


def load(name):
    kind, mesh, skin = tank_entry(name)
    return load_ase(mesh, skin) if kind == "ase" else load_milkshape(mesh)


def raise_gun(parts, degrees):
    """the model with its gun raised, as the game raises it (client/tankgraph/ModelRendererTank.cpp): the parts
    whose names begin with "Gun" are turned about the game's x axis through the middle of the part called a gun
    pivot - or, without one, through the middle of the parts whose names begin with "Turret"."""
    def begins(p, word):
        return p["name"].lower().startswith(word)
    def middle(p):
        q = p["pos"].reshape(-1, 3)
        return (q.max(0) + q.min(0)) / 2
    guns = [p for p in parts if begins(p, "gun")]
    if not guns:
        return parts
    pivots = [p for p in guns if "pivot" in p["name"].lower()]
    turrets = [p for p in parts if begins(p, "turret")]
    tpivots = [p for p in turrets if "pivot" in p["name"].lower()]
    if pivots:
        centre = middle(pivots[-1])
    elif tpivots:
        centre = middle(tpivots[-1])
    elif [p for p in turrets if "pivot" not in p["name"].lower()]:
        centre = np.mean([middle(p) for p in turrets if "pivot" not in p["name"].lower()], axis=0)
    else:
        centre = np.zeros(3)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    out = []
    for p in parts:
        if not begins(p, "gun"):
            out.append(p)
            continue
        def turn(v, about):
            g = v.reshape(-1, 3) - about
            g = np.stack([g[:, 0], g[:, 1] * c - g[:, 2] * s, g[:, 1] * s + g[:, 2] * c], axis=-1) + about
            return g.reshape(v.shape)
        q = dict(p)
        q["pos"] = turn(p["pos"], centre)
        if p["nrm"] is not None:
            q["nrm"] = turn(p["nrm"], np.zeros(3))
        out.append(q)
    return out


class Placed:
    """a model set down in the icon's world: `length` long (its longer side on the ground), its lowest point at
    `at`'s height, turned `yaw` degrees round the upright (0: its nose - the game's +y - to the picture's right)"""

    def __init__(self, parts, at, length, yaw=0.0, gun_up=0.0):
        parts = raise_gun(parts, gun_up) if gun_up else parts
        allp = np.concatenate([p["pos"].reshape(-1, 3) for p in parts])
        lo, hi = allp.min(0), allp.max(0)
        mid = (lo + hi) / 2
        scale = length / max(hi[0] - lo[0], hi[1] - lo[1])
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.parts = []
        for p in parts:
            def turn(v, move):
                g = v.reshape(-1, 3)
                if move:
                    g = (g - np.array([mid[0], mid[1], lo[2]])) * scale
                # the game's y (the nose) is the tank's forward, its x the tank's right, its z up; in the world of
                # the icon forward is +x at yaw 0, up is y, and z comes toward the viewer
                f, r, u = g[:, 1], g[:, 0], g[:, 2]
                x, z = f * c - r * s, f * s + r * c
                out = np.stack([x, u, z], axis=-1)
                if move:
                    out = out + np.asarray(at, dtype=float)
                return out.reshape(v.shape)
            q = dict(p)
            q["pos"] = turn(p["pos"], True)
            if p["nrm"] is not None:
                n = turn(p["nrm"], False)
                q["nrm"] = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
            else:
                n = np.cross(q["pos"][:, 1] - q["pos"][:, 0], q["pos"][:, 2] - q["pos"][:, 0])
                n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
                q["nrm"] = np.repeat(n[:, None, :], 3, axis=1)
            self.parts.append(q)
        self.points = np.concatenate([p["pos"].reshape(-1, 3) for p in self.parts])
        self.height = (hi[2] - lo[2]) * scale
        self._shadow = {}

    # -- the shadow: the model as the sun sees it ----------------------------------------------------------------
    def shadow_map(self, key, n=1024):
        key = key / np.linalg.norm(key)
        name = tuple(np.round(key, 5))
        if name in self._shadow:
            return self._shadow[name]
        aside = np.array([0.0, 1.0, 0.0]) if abs(key[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        a = np.cross(key, aside); a /= np.linalg.norm(a)
        b = np.cross(a, key)
        pa, pb = self.points @ a, self.points @ b
        lo = np.array([pa.min(), pb.min()]); hi = np.array([pa.max(), pb.max()])
        pad = 0.03 * (hi - lo).max()
        lo, hi = lo - pad, hi + pad
        size = (hi - lo).max()
        depth = np.full((n, n), -1e9)
        for p in self.parts:
            tri = p["pos"]
            xs = ((tri @ a) - lo[0]) / size * n
            ys = ((tri @ b) - lo[1]) / size * n
            zs = tri @ key
            for t in range(len(tri)):
                _fill(depth, xs[t], ys[t], zs[t])
        self._shadow[name] = (key, a, b, lo, size, depth)
        return self._shadow[name]

    def shadow_on(self, key, points, bias=0.012, spread=1.0):
        """how much of the light from `key` the model takes from these points of the world: 0 (none) .. 1 (all),
        soft at the edge (spread: how soft)"""
        key, a, b, lo, size, depth = self.shadow_map(key)
        n = depth.shape[0]
        x = ((points @ a) - lo[0]) / size * n
        y = ((points @ b) - lo[1]) / size * n
        z = points @ key
        out = np.zeros(len(points))
        taps = [(-1.2, -1.2), (1.2, -1.2), (-1.2, 1.2), (1.2, 1.2), (0.0, 0.0), (0.0, -2.0), (0.0, 2.0), (-2.0, 0.0), (2.0, 0.0)]
        for dx, dy in taps:
            xi, yi = np.floor(x + dx * spread).astype(int), np.floor(y + dy * spread).astype(int)
            ok = (xi >= 0) & (xi < n) & (yi >= 0) & (yi < n)
            d = np.full(len(points), -1e9)
            d[ok] = depth[yi[ok], xi[ok]]
            out += (d > z + bias)
        return out / len(taps)


def _fill(depth, sx, sy, sz):
    """one triangle into a depth picture that keeps the greatest value"""
    n = depth.shape[0]
    x0, x1 = max(int(math.floor(sx.min())), 0), min(int(math.ceil(sx.max())), n - 1)
    y0, y1 = max(int(math.floor(sy.min())), 0), min(int(math.ceil(sy.max())), n - 1)
    if x1 < x0 or y1 < y0:
        return
    d = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
    if abs(d) < 1e-12:
        return
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    w0 = ((sy[1] - sy[2]) * (xs - sx[2]) + (sx[2] - sx[1]) * (ys - sy[2])) / d
    w1 = ((sy[2] - sy[0]) * (xs - sx[2]) + (sx[0] - sx[2]) * (ys - sy[2])) / d
    w2 = 1.0 - w0 - w1
    inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    z = w0 * sz[0] + w1 * sz[1] + w2 * sz[2]
    sub = depth[y0:y1 + 1, x0:x1 + 1]
    hit = inside & (z > sub)
    sub[hit] = z[hit]


def draw(placed, camera, n, fill, tone=1.0):
    """the model as the icon's camera sees it, n by n: (rgb, cover, depth) - depth is how far along its ray each
    point is, as make_icons.py counts it, 1e9 where the model is not.  Lit as that scene is lit: the low sun behind
    (camera["sun"]), the sky all round, the bright sky behind the viewer's shoulder (fill)."""
    eye, forward, right, up, half, key = (camera[k] for k in ("eye", "forward", "right", "up", "half", "sun"))
    rgb = np.zeros((n, n, 3))
    depth = np.full((n, n), 1e9)
    for part in placed.parts:
        pos, nrm, uv, tex = part["pos"], part["nrm"], part["uv"], part["tex"]
        rel = pos - eye
        along = rel @ forward
        px = ((rel @ right) / along / half + 1.0) * 0.5 * n
        py = (1.0 - (rel @ up) / along / half) * 0.5 * n
        far = np.linalg.norm(rel, axis=-1)
        for t in range(len(pos)):
            sx, sy = px[t], py[t]
            x0, x1 = max(int(math.floor(sx.min())), 0), min(int(math.ceil(sx.max())), n - 1)
            y0, y1 = max(int(math.floor(sy.min())), 0), min(int(math.ceil(sy.max())), n - 1)
            if x1 < x0 or y1 < y0:
                continue
            d = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
            if abs(d) < 1e-12:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((sy[1] - sy[2]) * (xs - sx[2]) + (sx[2] - sx[1]) * (ys - sy[2])) / d
            w1 = ((sy[2] - sy[0]) * (xs - sx[2]) + (sx[0] - sx[2]) * (ys - sy[2])) / d
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            # (what lies between the corners is shared out as the eye sees it: by one over the distance)
            iw = np.stack([w0 / along[t][0], w1 / along[t][1], w2 / along[t][2]], axis=-1)
            iw = iw / np.maximum(iw.sum(-1, keepdims=True), 1e-12)
            z = iw @ far[t]
            sub = depth[y0:y1 + 1, x0:x1 + 1]
            hit = inside & (z < sub)
            if not hit.any():
                continue
            w = iw[hit]
            point = w @ pos[t]
            normal = w @ nrm[t]
            normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
            view = eye[None, :] - point
            view /= np.linalg.norm(view, axis=-1, keepdims=True)
            # (a model's sides are seen from both sides: the normal is turned to the eye)
            normal = np.where(((normal * view).sum(-1) < 0.0)[:, None], -normal, normal)
            if tex is not None and uv is not None:
                tu = (w @ uv[t][:, 0]) % 1.0
                tv = (w @ uv[t][:, 1]) % 1.0
                col = _sample(tex, tu, tv)
            else:
                col = np.repeat(part["colour"][None, :], len(point), axis=0)
            col = col * tone
            shade = 1.0 - placed.shadow_on(key, point)
            lit = np.clip((normal * key).sum(-1), 0.0, 1.0) * shade
            front = np.clip(0.25 + 0.75 * (normal * fill).sum(-1), 0.0, 1.0)
            sky = 0.5 + 0.5 * normal[:, 1]
            hk = key[None, :] + view
            hk /= np.linalg.norm(hk, axis=-1, keepdims=True)
            gloss = np.clip((normal * hk).sum(-1), 0.0, 1.0) ** 28.0 * shade
            # (low down, between its tracks and under its hull, less of the sky gets in)
            low = np.clip((point[:, 1] - placed.parts[0]["pos"][..., 1].min()) / max(placed.height * 0.30, 1e-6), 0.0, 1.0)
            hollow = 0.62 + 0.38 * low
            light = (np.array([1.00, 0.74, 0.42])[None, :] * (2.3 * lit)[:, None]
                     + np.array([0.88, 0.86, 0.98])[None, :] * (1.30 * front * hollow)[:, None]
                     + (np.array([0.34, 0.28, 0.52])[None, :] * sky[:, None]
                        + np.array([0.34, 0.20, 0.11])[None, :] * (1.0 - sky)[:, None]) * (0.66 * hollow)[:, None])
            out = col * light + np.array([1.0, 0.80, 0.55])[None, :] * (0.32 * gloss[:, None])
            rim = (1.0 - np.clip((normal * view).sum(-1), 0.0, 1.0)) ** 2.5 * np.clip(0.3 + (normal * key).sum(-1), 0.0, 1.0) * shade
            out += np.array([1.0, 0.62, 0.28])[None, :] * (0.75 * rim)[:, None]
            sub[hit] = z[hit]
            rgb[y0:y1 + 1, x0:x1 + 1][hit] = 1.0 - np.exp(-1.55 * out)
    return rgb, (depth < 1e8).astype(float), depth


def _sample(tex, u, v):
    """the picture's colour at (u, v), each 0 .. 1, between its points"""
    h, w = tex.shape[:2]
    x, y = u * w - 0.5, v * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    x1, y1 = (x0 + 1) % w, (y0 + 1) % h
    x0, y0 = x0 % w, y0 % h
    return (tex[y0, x0] * (1 - fx) * (1 - fy) + tex[y0, x1] * fx * (1 - fy)
            + tex[y1, x0] * (1 - fx) * fy + tex[y1, x1] * fx * fy)
