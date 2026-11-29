#!/bin/bash
# The land drawn in a few draw calls (Scorched3D for Android 21: the patches of a pass put together into one list
# of triangles) against the land drawn patch by patch - the same picture? - and what it saves:
#
#   scripts/run_land_merge.sh [gpu class 0|1|2] [landscape,texture file,seed]
#
# Runs tests/headless_land_merge.txt on the headless build: five views of a round, each drawn the new way, the old
# way ("option TestSwitch10 1") and the new way again.  For every view it prints how much the picture drawn patch
# by patch differs from the picture drawn together ("old vs new": the share of pixels that differ at all / that
# differ clearly) next to how much two pictures of the new way differ ("new vs new": birds, shore waves, rain move
# between any two pictures).  The merge is right when the first is not above the second, or when the two ways are
# the same outside the places that move anyway ("elsewhere": tests/tools/picture_diff.py).  The run also has
# S3D_TEST_LAND_MERGE=1 set, which makes the test build compare every list it puts together with the patches' own
# lists, triangle for triangle: the number of lists checked is printed, and any that differed.
# With tests/tools/glcount.c built as tests/tools/libglcount.so (see scripts/run_draw_compare.sh) the draw calls
# of the two frames between the pictures are printed too.
# Lands of other sizes: "USA,data/landscapes/texusa_summer.xml,4321" (320 wide),
# "Big,data/modlands/scavenger/landscapes/texplage.xml,4321" (512 wide).
# SCRIPT=tests/headless_posts_compare.txt compares the posts round the arena drawn together and one by one
# ("option TestSwitch5 1") the same way.
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
CLS=${1:-2}
LAND=${2:-oldstyle,data/landscapes/texdefault.xml,4321}
COUNT=${GLCOUNT:-$PORT/tests/tools/libglcount.so}
# (the counts of this run; emptied here, never deleted)
OUTFILE=${TMPDIR:-/tmp}/s3d_land_merge_glcount.txt
: > "$OUTFILE"
if [ -f "$COUNT" ]; then export LIBGL_GLES="$COUNT" GLCOUNT_OUT="$OUTFILE"; fi
RES=$(S3D_TEST_LAND_MERGE=1 S3D_GPU_CLASS=$CLS S3D_TEST_LANDSCAPE="$LAND" S3D_TEST_WIND=0 bash "$PORT/scripts/run_headless_test.sh" \
	"${NAME:-land_merge_c$CLS}" "${SCRIPT:-$PORT/tests/headless_land_merge.txt}" "${SIZE:-1600x720}")
echo "$RES"
DIR=${RES##*out=}
grep -E "RESULT" "$DIR/log.txt" | tail -1
echo "lists checked triangle for triangle: $(grep -c 'land merge:.*the same triangles' "$DIR/log.txt") lines said so (the last: $(grep 'land merge:.*the same' "$DIR/log.txt" | tail -1 | sed 's/.*(check \([0-9]*\)).*/check \1/')), $(grep -c 'ERROR: land merge' "$DIR/log.txt") differed"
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
    # (the same within what two pictures of the new way differ by, or the same outside the places that
    # move anyway: tests/tools/picture_diff.py)
    wrong = not ((o[0] <= n[0] * 1.15 + 0.1 and o[1] <= n[1] * 1.3 + 0.05) or e <= 0.05)
    bad += wrong
    count = ''
    if name + '_old' in draws:
        count = '   draw calls in two frames: one by one %d, together %d' % (draws[name + '_old'], draws[name + '_n2'])
    print('%-8s old vs new: %6.3f%% / %6.3f%%   new vs new: %6.3f%% / %6.3f%%   elsewhere: %6.4f%%%s%s' % (
        name, o[0], o[1], n[0], n[1], e, count, '   <-- DIFFERENT' if wrong else ''))
print('RESULT: %s' % ('the same pictures' if not bad else '%d views differ' % bad))
PY
