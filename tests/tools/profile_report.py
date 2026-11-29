#!/usr/bin/env python3
"""Turns a profile written by the headless backend (S3D_TEST_PROFILE=file)
into tables: where the samples were taken (self), and which functions were
on the stack (inclusive), by function and by module.

  profile_report.py profile.txt [--top N] [--module scorched3d] [--frames A-B] [--ways N [--depth D]]

--ways N: also the N commonest ways down to where the samples were taken - the last D (4) game functions of the
stack, innermost first.  With the stacks tests/tools/glcount.c writes: who issues the draw calls.
"""
import collections
import subprocess
import sys


def main():
    path = sys.argv[1]
    top = 45
    only = None
    frames = None
    paths = 0
    depth = 4
    args = sys.argv[2:]
    while args:
        a = args.pop(0)
        if a == '--top':
            top = int(args.pop(0))
        elif a == '--module':
            only = args.pop(0)
        elif a == '--frames':
            frames = tuple(int(x) for x in args.pop(0).split('-'))
        elif a == '--ways':
            paths = int(args.pop(0))
        elif a == '--depth':
            depth = int(args.pop(0))
    maps = []      # (start, end, offset, file)
    samples = []
    for line in open(path):
        if line.startswith('M '):
            f = line[2:].split()
            lo, hi = (int(x, 16) for x in f[0].split('-'))
            maps.append((lo, hi, int(f[2], 16), f[5] if len(f) > 5 else '?'))
        elif line.startswith('S'):
            samples.append([int(x, 16) for x in line.split()[1:]])

    def locate(addr):
        for lo, hi, off, name in maps:
            if lo <= addr < hi:
                return name, addr - lo + off
        return '?', addr

    # [0] is the number of the frame the sample was taken in (+ 1), [1]
    # the signal trampoline
    if frames:
        samples = [st for st in samples if frames[0] <= st[0] - 1 <= frames[1]]
    stacks = [st[2:] for st in samples if len(st) > 2]
    if frames:
        print('frames %d-%d: %.2f ms of CPU a frame' % (frames[0], frames[1],
                                                         len(stacks) / float(frames[1] - frames[0] + 1)))
    need = collections.defaultdict(set)
    for st in stacks:
        for i, a in enumerate(st):
            name, off = locate(a if i == 0 else a - 1)  # (return addresses: the call before)
            need[name].add(off)
    names = {}
    for mod, offs in need.items():
        offs = sorted(offs)
        if mod.startswith('/'):
            try:
                out = subprocess.run(['addr2line', '-f', '-C', '-e', mod] + ['%#x' % o for o in offs],
                                     capture_output=True, text=True).stdout.split('\n')
            except OSError:
                out = []
            for i, o in enumerate(offs):
                fn = out[2 * i] if 2 * i < len(out) else '??'
                names[(mod, o)] = fn if fn and fn != '??' else '%s+%#x' % (mod.split('/')[-1], o & ~0xfff)
        else:
            for o in offs:
                names[(mod, o)] = mod

    def short(mod):
        return mod.split('/')[-1]

    self_fn = collections.Counter()
    incl_fn = collections.Counter()
    self_mod = collections.Counter()
    for st in stacks:
        seen = set()
        for i, a in enumerate(st):
            mod, off = locate(a if i == 0 else a - 1)
            fn = (short(mod), names[(mod, off)])
            if i == 0:
                self_fn[fn] += 1
                self_mod[short(mod)] += 1
            if fn not in seen:
                seen.add(fn)
                incl_fn[fn] += 1
    total = len(stacks)
    print('%d samples' % total)
    if paths:
        # who asked for it: the last game functions of every stack before it
        # went into OpenGL (the functions of gl4es and the drivers left out),
        # outermost first - the commonest ways down
        ways = collections.Counter()
        for st in stacks:
            way = []
            for i, a in enumerate(st):
                mod, off = locate(a if i == 0 else a - 1)
                fn = names[(mod, off)]
                if fn.startswith(('gl4es_', 'fpe_', 'gl', 'draw_renderlist', 'proxy_', 'realize_', 'flush')) or '.so' in short(mod):
                    continue
                fn = fn.split('(')[0]
                if not way or way[-1] != fn:
                    way.append(fn)
                if len(way) >= depth:
                    break
            ways[' < '.join(way)] += 1
        print('\n== the commonest ways down (innermost first)')
        for way, n in ways.most_common(paths):
            print('%6.1f%%  %s' % (100.0 * n / total, way[:230]))
    print('\n== by module (self)')
    for mod, n in self_mod.most_common(12):
        print('%6.1f%%  %s' % (100.0 * n / total, mod))
    for title, table in (('self', self_fn), ('inclusive', incl_fn)):
        print('\n== by function (%s)' % title)
        shown = 0
        for (mod, fn), n in table.most_common():
            if only and only not in mod:
                continue
            print('%6.1f%%  %-22s %s' % (100.0 * n / total, mod[:22], fn[:110]))
            shown += 1
            if shown >= top:
                break


if __name__ == '__main__':
    main()
