#!/usr/bin/env python3
# A small library to make models for Scorched3D out of simple shapes: lathed
# profiles, boxes, plates, each with a texture that is painted here as well.
# Writes "MilkShape 3D ASCII" files, the format most of the game's own
# models are in (common/3dsparse/MSModelFactory.cpp reads them), and 24 bit
# BMP pictures.
#
# Space as MilkShape has it, right-handed: y is the long axis - "up" for a
# thing that stands on the land, "forward" for a thing that flies (and z is
# then its up).  Triangles are counter-clockwise seen from outside.
import math, struct

def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (0.0, 1.0, 0.0) if l < 1e-9 else (a[0] / l, a[1] / l, a[2] / l)

class Mesh:
    """Triangles of one material: (p1, p2, p3), (n1, n2, n3), (uv1, uv2, uv3)."""
    def __init__(self, name, material):
        self.name, self.material, self.tris = name, material, []

    def tri(self, p, n=None, uv=None):
        if n is None:
            f = norm(cross(vsub(p[1], p[0]), vsub(p[2], p[0])))
            n = (f, f, f)
        if uv is None:
            uv = ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0))
        self.tris.append((tuple(p), tuple(n), tuple(uv)))

    def quad(self, a, b, c, d, uv=((0, 0), (1, 0), (1, 1), (0, 1)), n=None):
        if n is None:
            self.tri((a, b, c), uv=(uv[0], uv[1], uv[2]))
            self.tri((a, c, d), uv=(uv[0], uv[2], uv[3]))
        else:
            self.tri((a, b, c), (n[0], n[1], n[2]), (uv[0], uv[1], uv[2]))
            self.tri((a, c, d), (n[0], n[2], n[3]), (uv[0], uv[2], uv[3]))

    # ---- shapes ----
    def lathe(self, profile, segments=12, u0=0.0, u1=1.0, flat=False):
        """profile: (radius, y) points from one end to the other, turned
        round the y axis.  Outward is to the right of the way the profile
        runs when it runs up the y axis."""
        # the outward normal of every profile point, in the (r, y) plane
        pn = []
        for i in range(len(profile)):
            a = profile[max(i - 1, 0)]
            b = profile[min(i + 1, len(profile) - 1)]
            dr, dy = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dr, dy) or 1.0
            pn.append((dy / l, -dr / l))
        total = sum(math.hypot(profile[i + 1][0] - profile[i][0], profile[i + 1][1] - profile[i][1])
                    for i in range(len(profile) - 1)) or 1.0
        along = [0.0]
        for i in range(len(profile) - 1):
            along.append(along[-1] + math.hypot(profile[i + 1][0] - profile[i][0],
                                                profile[i + 1][1] - profile[i][1]) / total)
        def point(i, s):
            ang = 2.0 * math.pi * s / segments
            r, y = profile[i]
            return (r * math.cos(ang), y, r * math.sin(ang))
        def normal(i, s):
            ang = 2.0 * math.pi * s / segments
            return norm((pn[i][0] * math.cos(ang), pn[i][1], pn[i][0] * math.sin(ang)))
        for i in range(len(profile) - 1):
            for s in range(segments):
                a, b = point(i, s), point(i, s + 1)
                c, d = point(i + 1, s + 1), point(i + 1, s)
                ua = u0 + (u1 - u0) * s / segments
                ub = u0 + (u1 - u0) * (s + 1) / segments
                uva, uvb, uvc, uvd = (ua, along[i]), (ub, along[i]), (ub, along[i + 1]), (ua, along[i + 1])
                na, nb, nc, nd = normal(i, s), normal(i, s + 1), normal(i + 1, s + 1), normal(i + 1, s)
                # (counter-clockwise from outside: a, d, c, b)
                if profile[i][0] > 1e-9:
                    if flat: self.tri((a, d, b), uv=(uva, uvd, uvb))
                    else: self.tri((a, d, b), (na, nd, nb), (uva, uvd, uvb))
                if profile[i + 1][0] > 1e-9:
                    if flat: self.tri((b, d, c), uv=(uvb, uvd, uvc))
                    else: self.tri((b, d, c), (nb, nd, nc), (uvb, uvd, uvc))
        return self

    def box(self, lo, hi):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        p = lambda x, y, z: (x, y, z)
        self.quad(p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1))  # +z
        self.quad(p(x1, y0, z0), p(x0, y0, z0), p(x0, y1, z0), p(x1, y1, z0))  # -z
        self.quad(p(x1, y0, z1), p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1))  # +x
        self.quad(p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1), p(x0, y1, z0))  # -x
        self.quad(p(x0, y1, z1), p(x1, y1, z1), p(x1, y1, z0), p(x0, y1, z0))  # +y
        self.quad(p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1))  # -y
        return self

    def plate(self, outline, thickness, axis='z'):
        """A flat plate: outline is a convex polygon in the plane across
        `axis` (counter-clockwise seen from +axis), as thick as asked."""
        h = thickness / 2.0
        def put(pt, w):
            if axis == 'z': return (pt[0], pt[1], w)
            if axis == 'x': return (w, pt[0], pt[1])
            return (pt[1], w, pt[0])
        n = len(outline)
        for i in range(1, n - 1):
            self.tri((put(outline[0], h), put(outline[i], h), put(outline[i + 1], h)))
            self.tri((put(outline[0], -h), put(outline[i + 1], -h), put(outline[i], -h)))
        for i in range(n):
            a, b = outline[i], outline[(i + 1) % n]
            self.quad(put(a, -h), put(b, -h), put(b, h), put(a, h))
        return self

    def ball(self, centre, radii, segments=10, rings=6, u0=0.0, u1=1.0):
        prof = []
        for i in range(rings + 1):
            t = math.pi * i / rings
            prof.append((math.sin(t), -math.cos(t)))
        m = Mesh('', 0).lathe(prof, segments, u0, u1)
        for p, nrm, uv in m.tris:
            q = tuple((p[k][0] * radii[0] + centre[0], p[k][1] * radii[1] + centre[1],
                       p[k][2] * radii[2] + centre[2]) for k in range(3))
            nn = tuple(norm((nrm[k][0] / radii[0], nrm[k][1] / radii[1], nrm[k][2] / radii[2])) for k in range(3))
            self.tris.append((q, nn, uv))
        return self

    def torus(self, big, small, y=0.0, segments=16, around=8, start=0.0, sweep=2.0 * math.pi):
        """A ring lying in the x-z plane at height y (or a part of one)."""
        def point(s, a):
            ang = start + sweep * s / segments
            t = 2.0 * math.pi * a / around
            r = big + small * math.cos(t)
            return (r * math.cos(ang), y + small * math.sin(t), r * math.sin(ang))
        def normal(s, a):
            ang = start + sweep * s / segments
            t = 2.0 * math.pi * a / around
            return norm((math.cos(t) * math.cos(ang), math.sin(t), math.cos(t) * math.sin(ang)))
        for s in range(segments):
            for a in range(around):
                p = [point(s, a), point(s + 1, a), point(s + 1, a + 1), point(s, a + 1)]
                q = [normal(s, a), normal(s + 1, a), normal(s + 1, a + 1), normal(s, a + 1)]
                uv = [(s / segments, a / around), ((s + 1) / segments, a / around),
                      ((s + 1) / segments, (a + 1) / around), (s / segments, (a + 1) / around)]
                # (counter-clockwise from outside)
                self.tri((p[0], p[3], p[2]), (q[0], q[3], q[2]), (uv[0], uv[3], uv[2]))
                self.tri((p[0], p[2], p[1]), (q[0], q[2], q[1]), (uv[0], uv[2], uv[1]))
        return self

    # ---- moving what is there ----
    def move(self, f, fn=None):
        fn = fn or (lambda v: v)
        self.tris = [(tuple(f(p) for p in t[0]), tuple(norm(fn(n)) for n in t[1]), t[2]) for t in self.tris]
        return self

    def shift(self, d):
        return self.move(lambda p: vadd(p, d))

    def scale(self, s):
        if not isinstance(s, tuple): s = (s, s, s)
        return self.move(lambda p: (p[0] * s[0], p[1] * s[1], p[2] * s[2]),
                         lambda n: (n[0] / s[0], n[1] / s[1], n[2] / s[2]))

    def turn(self, axis, degrees):
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        if axis == 'x': f = lambda p: (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)
        elif axis == 'y': f = lambda p: (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)
        else: f = lambda p: (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])
        return self.move(f, f)

    def add(self, other):
        self.tris += other.tris
        return self

def write_model(path, meshes, materials, flip_v=False):
    """materials: (name, texture file, (r, g, b) or None, emissive 0..1) -
    the texture lies next to the model.
    flip_v: the game shows a picture's top row where v is 0 - at the foot
    of a box's side, at the start of a lathe's profile.  With flip_v a
    picture stands the way it was painted (its bottom row where v is 0).
    The models of version 14 were written without it and stay as they are."""
    out = ['// MilkShape 3D ASCII', '', 'Frames: 30', 'Frame: 1', '', 'Meshes: %d' % len(meshes)]
    for m in meshes:
        assert ' ' not in m.name and m.tris, m.name
        out.append('"%s" 0 %d' % (m.name, m.material))
        out.append('%d' % (len(m.tris) * 3))
        for p, n, uv in m.tris:
            for k in range(3):
                out.append('0 %.4f %.4f %.4f %.4f %.4f -1' % (p[k][0], p[k][1], p[k][2], uv[k][0],
                           1.0 - uv[k][1] if flip_v else uv[k][1]))
        out.append('%d' % (len(m.tris) * 3))
        for p, n, uv in m.tris:
            for k in range(3):
                out.append('%.4f %.4f %.4f' % n[k])
        out.append('%d' % len(m.tris))
        for i in range(len(m.tris)):
            out.append('0 %d %d %d %d %d %d 1' % (3 * i, 3 * i + 1, 3 * i + 2, 3 * i, 3 * i + 1, 3 * i + 2))
    out.append('')
    out.append('Materials: %d' % len(materials))
    for name, texture, colour, glow in materials:
        r, g, b = colour or (0.8, 0.8, 0.8)
        out += ['"%s"' % name,
                '%.2f %.2f %.2f 1.0' % (r, g, b),
                '%.2f %.2f %.2f 1.0' % (r, g, b),
                '0.300000 0.300000 0.300000 1.000000',
                '%.6f %.6f %.6f 1.000000' % (glow, glow, glow),
                '8.000000', '1.000000',
                '".\\%s"' % texture if texture else '""', '""']
    out += ['', 'Bones: 0', '']
    open(path, 'w', newline='\n').write('\n'.join(out))

# ---- pictures ----

def write_bmp(path, width, height, pixel):
    """pixel(x, y) -> (r, g, b), y from the top."""
    row = (width * 3 + 3) & ~3
    data = bytearray()
    for y in range(height - 1, -1, -1):
        line = bytearray()
        for x in range(width):
            r, g, b = pixel(x, y)
            line += bytes((max(0, min(255, int(b))), max(0, min(255, int(g))), max(0, min(255, int(r)))))
        line += b'\0' * (row - width * 3)
        data += line
    header = b'BM' + struct.pack('<IHHI', 54 + len(data), 0, 0, 54)
    info = struct.pack('<IiiHHIIiiII', 40, width, height, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    open(path, 'wb').write(header + info + bytes(data))

def noise(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0

def shade(c, f):
    return (c[0] * f, c[1] * f, c[2] * f)
