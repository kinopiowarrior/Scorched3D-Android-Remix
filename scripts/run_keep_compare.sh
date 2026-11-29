#!/bin/bash
# Checks that what version 20 keeps from one frame to the next gives the picture that drawing it anew gives:
# the trees' batches (kept in vertex buffers) and the world behind a card (kept as a picture).
#
#   scripts/run_keep_compare.sh [gpu class 0|1|2] [landscape,texture file,seed]
#
# Runs tests/headless_keep_compare.txt on the headless build.  For the trees the rule is that of
# scripts/run_draw_compare.sh: the picture drawn the plain way may differ from the new way no more than two
# pictures of the new way do - or, since a long shore's waves alone can break that rule in one run and not in the
# next (version 21), no more than a twentieth of a percent of the pixels outside the places that move from one
# picture to the next anyway ("elsewhere": tests/tools/picture_diff.py).  For the world behind a card the picture kept is compared with the world drawn
# behind the same card a moment later - birds and ships have moved on by then, so a little of it may differ
# (less than 1.5% of the pixels clearly).
# The log has to show that both were in use: tree passes that drew kept batches, frames that showed a picture.
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
CLS=${1:-2}
LAND=${2:-oldstyle,data/landscapes/texdefault.xml,4321}
RES=$(S3D_GPU_CLASS=$CLS S3D_TEST_LANDSCAPE="$LAND" S3D_TEST_WIND=0 S3D_TEST_TREE_STATS=1 S3D_TIMING=1 \
	bash "$PORT/scripts/run_headless_test.sh" "${NAME:-keep_compare_c$CLS}" "$PORT/tests/headless_keep_compare.txt" "${SIZE:-1600x720}")
echo "$RES"
DIR=${RES##*out=}
python3 -W ignore - "$DIR" "$PORT/tests/tools" <<'PY'
import re
import sys
sys.path.insert(0, sys.argv[2])
from picture_diff import diff, elsewhere

d = sys.argv[1]

bad = 0
for name in ('c_trees', 'e_trees', 'd_still'):
    base = d + '/' + name
    o = diff(base + '_n1.png', base + '_old.png')
    n = diff(base + '_n1.png', base + '_n2.png')
    e = elsewhere(base + '_n1.png', base + '_old.png', base + '_n2.png')
    if name == 'd_still':
        ok = o[1] < 1.5
    else:
        # (the same within what two pictures of the new way differ by - or, where a long shore's waves
        # make that a matter of luck, the same outside the places that move anyway: tools/picture_diff.py)
        ok = (o[0] <= n[0] * 1.15 + 0.1 and o[1] <= n[1] * 1.3 + 0.05) or e <= 0.05
    bad += 0 if ok else 1
    print('%-10s plain vs kept: %5.2f%% / %6.3f%%   kept vs kept: %5.2f%% / %6.3f%%   elsewhere: %6.4f%%   %s' % (
        name, o[0], o[1], n[0], n[1], e, 'same' if ok else 'DIFFERENT'))
log = open(d + '/log.txt', errors='replace').read()
again = sum(int(x) for x in re.findall(r'kept batches drawn again in (\d+) passes', log))
worked = sum(int(x) for x in re.findall(r'corners worked out in (\d+)', log))
shown = [int(x) for x in re.findall(r'frames that showed one (\d+)', log)]
print('tree passes that drew kept batches: %d, that worked their corners out: %d' % (again, worked))
print('frames that showed a picture of the world: %d' % (shown[-1] if shown else 0))
if again == 0:
    print('NO tree pass drew kept batches')
    bad += 1
if not shown or shown[-1] == 0:
    print('NO frame showed a picture of the world')
    bad += 1
if 'RESULT: OK' not in log:
    print('the script did not get through')
    bad += 1
print('RESULT: %s' % ('OK' if bad == 0 else '%d DIFFERENT' % bad))
sys.exit(1 if bad else 0)
PY
