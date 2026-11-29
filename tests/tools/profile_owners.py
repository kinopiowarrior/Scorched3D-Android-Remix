#!/usr/bin/env python3
"""Who asks for the work: attributes every sample of a headless profile
(S3D_TEST_PROFILE) to the first function of the game itself on its stack -
the GL calls it makes (gl4es, the GL driver, memcpy below them) count for
it.  Also shows who calls a given function.

  profile_owners.py profile.txt [--frames A-B] [--top N] [--callers NAME]
"""
import collections
import subprocess
import sys

GL = ('gl4es_', 'rl', 'fpe_', 'draw_renderlist', 'realize_', 'GoUniform', 'kh_', 'NewDrawStage',
      'resize_renderlist', 'glPackedCall', 'noerrorShim', 'listActiveVBO', 'listInactiveVBO', '_hash_fpe',
      'renderlist_', 'proxy_gl', 'alloc_renderlist', 'free_renderlist', 'recycle_renderlist', 'gles_',
      'bindBuffer', 'unboundBuffers', 'glshim', 'append_', 'adjust_', 'copy_gl', 'extend_renderlist',
      'end_renderlist', 'ToBuffer', 'APPLY_', 'tex_', 'vector_', 'matrix_', 'set_', 'get_', 'is_', 'pointer_')


def main():
    path = sys.argv[1]
    frames = None
    top = 30
    callers = None
    args = sys.argv[2:]
    while args:
        a = args.pop(0)
        if a == '--frames':
            frames = tuple(int(x) for x in args.pop(0).split('-'))
        elif a == '--top':
            top = int(args.pop(0))
        elif a == '--callers':
            callers = args.pop(0)
    maps = []
    samples = []
    for line in open(path):
        if line.startswith('M '):
            f = line[2:].split()
            lo, hi = (int(x, 16) for x in f[0].split('-'))
            maps.append((lo, hi, int(f[2], 16), f[5] if len(f) > 5 else '?'))
        elif line.startswith('S'):
            st = [int(x, 16) for x in line.split()[1:]]
            if len(st) > 2 and (not frames or frames[0] <= st[0] - 1 <= frames[1]):
                samples.append(st[2:])

    def locate(a):
        for lo, hi, off, name in maps:
            if lo <= a < hi:
                return name, a - lo + off
        return '?', a

    exe = [m[3] for m in maps if 'scorched3d' in m[3]][0]
    offs = set()
    for st in samples:
        for i, a in enumerate(st):
            mod, off = locate(a if i == 0 else a - 1)
            if mod == exe:
                offs.add(off)
    offs = sorted(offs)
    out = subprocess.run(['addr2line', '-f', '-C', '-e', exe] + ['%#x' % o for o in offs],
                         capture_output=True, text=True).stdout.split('\n')
    name = {o: out[2 * i] for i, o in enumerate(offs)}

    def fn(a, i):
        mod, off = locate(a if i == 0 else a - 1)
        return name.get(off, '?') if mod == exe else 'lib:' + mod.split('/')[-1][:18]

    named = [[fn(a, i) for i, a in enumerate(st)] for st in samples]
    total = len(named)
    if frames:
        print('frames %d-%d: %d samples, %.2f ms of CPU a frame' % (
            frames[0], frames[1], total, total / float(frames[1] - frames[0] + 1)))

    def is_gl(f):
        return f.startswith(GL) or f.startswith('lib:') or f == '?'

    if callers:
        c = collections.Counter()
        for st in named:
            for i, f in enumerate(st):
                if callers in f:
                    c[' <- '.join(x[:60] for x in st[i + 1:i + 4])] += 1
                    break
        print('== callers of %s: %.1f%% of the samples' % (callers, 100.0 * sum(c.values()) / total))
        for k, n in c.most_common(top):
            print('%6.1f%%  %s' % (100.0 * n / total, k))
        return
    owner = collections.Counter()
    for st in named:
        owner[next((f for f in st if not is_gl(f)), '(none)')] += 1
    print('== CPU by the game function doing or asking for the work')
    for f, n in owner.most_common(top):
        print('%6.1f%%  %s' % (100.0 * n / total, f[:120]))


if __name__ == '__main__':
    main()
