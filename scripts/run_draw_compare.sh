#!/bin/bash
# Checks that the drawing shortcuts (trees, sky, far water, border markers,
# particles and models drawn in batches) give the same picture as drawing
# everything one by one, and counts the draw calls both ways:
#
#   scripts/run_draw_compare.sh [gpu class 0|1|2] [landscape,texture file,seed]
#
# Runs tests/headless_draw_compare.txt on the headless build.  For every
# shortcut it prints how much the picture drawn the old way differs from
# the new way ("old vs new": the share of pixels that differ at all / that
# differ clearly) next to how much two pictures of the new way differ
# ("new vs new": birds, shore waves and the turning icons move between any
# two pictures).  The shortcut is right when the first is not above the
# second - or when the two ways are the same outside the places that move
# from one picture to the next anyway ("elsewhere", version 21: with a long
# shore in view the waves alone decided the first rule, now this way, now
# that; tests/tools/picture_diff.py).
# With tests/tools/glcount.c built as tests/tools/libglcount.so
#   cc -O2 -shared -fPIC -o tests/tools/libglcount.so tests/tools/glcount.c \
#      -ldl -Wl,--no-as-needed -l:libGLESv2.so.2
# the draw calls of a frame are printed too.
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
CLS=${1:-0}
LAND=${2:-oldstyle,data/landscapes/texdefault.xml,4321}
COUNT="$PORT/tests/tools/libglcount.so"
OUTFILE=$(mktemp)
if [ -f "$COUNT" ]; then export LIBGL_GLES="$COUNT" GLCOUNT_OUT="$OUTFILE"; fi
RES=$(S3D_GPU_CLASS=$CLS S3D_TEST_LANDSCAPE="$LAND" bash "$PORT/scripts/run_headless_test.sh" \
	draw_compare_c$CLS "$PORT/tests/headless_draw_compare.txt" "${SIZE:-1600x720}")
echo "$RES"
DIR=${RES##*out=}
python3 -W ignore - "$DIR" "$OUTFILE" "$PORT/tests/tools" <<'PY'
import glob
import os
import sys
sys.path.insert(0, sys.argv[3])
from picture_diff import diff, elsewhere

d = sys.argv[1]
marks = [int(l.split()[2]) for l in open(sys.argv[2]) if l.startswith('MARK')]
shots = [l.split()[2] for l in open(d + '/script.txt') if ' shot ' in l]
draws = dict(zip(shots, marks))

bad = 0
for f in sorted(glob.glob(d + '/*_old.png'), key=os.path.getmtime):
    base = f[:-8]
    name = os.path.basename(base)
    o = diff(base + '_n1.png', f)
    n = diff(base + '_n1.png', base + '_n2.png')
    e = elsewhere(base + '_n1.png', f, base + '_n2.png')
    # (the "new" pictures are four frames apart, old and new two.  The same within what two pictures of
    # the new way differ by - or, where a long shore's waves make that a matter of luck, the same outside
    # the places that move anyway: tests/tools/picture_diff.py)
    ok = (o[0] <= n[0] * 1.15 + 0.1 and o[1] <= n[1] * 1.3 + 0.05) or e <= 0.05
    bad += 0 if ok else 1
    line = '%-14s old vs new: %5.2f%% / %6.3f%%   new vs new: %5.2f%% / %6.3f%%   elsewhere: %6.4f%%   %s' % (
        name, o[0], o[1], n[0], n[1], e, 'same' if ok else 'DIFFERENT')
    if draws:
        line += '   draw calls a frame: old %5d, new %5d' % (draws.get(name + '_old', 0) / 2, draws.get(name + '_n2', 0) / 2)
    print(line)
print('RESULT: %s' % ('OK' if bad == 0 else '%d DIFFERENT' % bad))
sys.exit(1 if bad else 0)
PY
STATUS=$?
rm -f "$OUTFILE"
exit $STATUS
