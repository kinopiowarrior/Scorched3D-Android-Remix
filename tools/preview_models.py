#!/usr/bin/env python3
# Draws the port's own models (the MilkShape text files tools/s3dmesh.py writes) into one picture, each seen
# from the front-left and a little from above, textured and lit from one side - to look at them without
# starting the game.  A small software renderer: numpy and PIL only.
# Usage: preview_models.py <out.png> <model.txt>...
import math, os, re, sys
import numpy as np
from PIL import Image

def load(path):
    lines = [l.strip() for l in open(path, encoding='latin-1').read().split('\n')]
    i = 0
    while not lines[i].startswith('Meshes:'): i += 1
    count = int(lines[i].split()[1]); i += 1
    meshes = []
    for _ in range(count):
        m = re.match(r'"([^"]*)" \d+ (-?\d+)', lines[i]); i += 1
        material = int(m.group(2))
        nv = int(lines[i]); i += 1
        verts = []
        for _ in range(nv):
            f = lines[i].split(); i += 1
            verts.append((float(f[1]), float(f[2]), float(f[3]), float(f[4]), float(f[5])))
        nn = int(lines[i]); i += 1 + nn
        nt = int(lines[i]); i += 1
        tris = []
        for _ in range(nt):
            f = lines[i].split(); i += 1
            tris.append((int(f[1]), int(f[2]), int(f[3])))
        meshes.append((material, verts, tris))
    while not lines[i].startswith('Materials:'): i += 1
    nm = int(lines[i].split()[1]); i += 1
    textures = []
    for _ in range(nm):
        tex = lines[i + 7].strip('"').replace('.\\', '')
        i += 9
        full = os.path.join(os.path.dirname(path), tex)
        textures.append(np.asarray(Image.open(full).convert('RGB'), dtype=np.float32) if tex and os.path.exists(full) else None)
    return meshes, textures

def render(path, size, up_axis):
    meshes, textures = load(path)
    pts = np.array([v[:3] for _, verts, _ in meshes for v in verts], dtype=np.float32)
    centre = (pts.max(0) + pts.min(0)) / 2
    radius = float(np.abs(pts - centre).max()) * 1.5 or 1.0
    # the view: turned 35 degrees round the up axis, tipped 25 down
    a, b = math.radians(35), math.radians(25)
    def view(p):
        x, y, z = p[0] - centre[0], p[1] - centre[1], p[2] - centre[2]
        if up_axis == 'z': x, y, z = x, z, -y          # (a thing that flies: y forward, z up)
        x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
        y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
        return x, y, z
    img = np.zeros((size, size, 3), dtype=np.float32)
    img[:] = (58, 78, 104)
    depth = np.full((size, size), -1e9, dtype=np.float32)
    light = np.array((0.4, 0.8, 0.45)); light /= np.linalg.norm(light)
    for material, verts, tris in meshes:
        tex = textures[material] if 0 <= material < len(textures) else None
        for tri in tris:
            p = [view(verts[k]) for k in tri]
            uv = [(verts[k][3], verts[k][4]) for k in tri]
            sx = [size / 2 + q[0] / radius * size / 2 for q in p]
            sy = [size / 2 - q[1] / radius * size / 2 for q in p]
            n = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))
            ln = np.linalg.norm(n)
            if ln < 1e-9: continue
            n /= ln
            shade = 0.45 + 0.55 * abs(float(np.dot(n, light)))
            x0, x1 = max(int(min(sx)), 0), min(int(max(sx)) + 1, size - 1)
            y0, y1 = max(int(min(sy)), 0), min(int(max(sy)) + 1, size - 1)
            if x1 < x0 or y1 < y0: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
            if abs(d) < 1e-9: continue
            w0 = ((sy[1] - sy[2]) * (xs - sx[2]) + (sx[2] - sx[1]) * (ys - sy[2])) / d
            w1 = ((sy[2] - sy[0]) * (xs - sx[2]) + (sx[0] - sx[2]) * (ys - sy[2])) / d
            w2 = 1 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            z = w0 * p[0][2] + w1 * p[1][2] + w2 * p[2][2]
            sub = depth[y0:y1 + 1, x0:x1 + 1]
            hit = inside & (z > sub)
            if not hit.any(): continue
            if tex is not None:
                u = np.clip(w0 * uv[0][0] + w1 * uv[1][0] + w2 * uv[2][0], 0, 0.999)
                v = np.clip(w0 * uv[0][1] + w1 * uv[1][1] + w2 * uv[2][1], 0, 0.999)
                colour = tex[(v * tex.shape[0]).astype(int), (u * tex.shape[1]).astype(int)]
            else:
                colour = np.full(xs.shape + (3,), 200.0)
            sub[hit] = z[hit]
            img[y0:y1 + 1, x0:x1 + 1][hit] = colour[hit] * shade
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

out, paths = sys.argv[1], sys.argv[2:]
size = 220
cols = min(6, len(paths))
rows = (len(paths) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (size + 6) + 6, rows * (size + 6) + 6), 'black')
for i, spec in enumerate(paths):
    # "path" or "path:z" (a thing that flies: y forward, z up)
    path, _, up = spec.partition(':')
    sheet.paste(render(path, size, up or 'y'), (6 + (i % cols) * (size + 6), 6 + (i // cols) * (size + 6)))
sheet.save(out)
print(out)
