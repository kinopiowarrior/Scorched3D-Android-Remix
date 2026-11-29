#!/usr/bin/env python3
"""size16.py <percent> <log> [<other phone's log>] -- what a game with the option "Tank size" has to leave in
its log (since version 18, where the size comes with the game's mode: tests/headless_mode*.txt and
tests/headless_friends_mode_*.txt, through tests/tools/mode18.py; run with S3D_TEST_BLASTLOG=1).

A tank of the game's own size is 2 across: a ball of radius 1 with its middle 1 over the place the tank stands
on.  With Tank size at N per cent it is N/100 times that - the ball a shot has to hit, the height of its
turret, the length of its gun, its shield.  Checked here:

 * "HouseRules: tank size N%: ... the widest W across" from the server and from the phone, W = 2 x N/100
   (not said at 100);
 * "MobileSettings: size of ...": how far from a tank a flying shot still meets it, asked of the target space -
   N/100 from its middle and twice that upwards for a tank without a shield, the shield's radius x N/100 for
   one with;
 * every "Blast: <tank> is D from a blast ... (G along the ground, U up from its foot)": D is the distance
   from the blast to that ball, worked out again here from G and U;
 * nothing refused, no sanitizer finding that is not one of the old ones, no line of the array check.
With a second log (the other phone of a game with friends): it has the same tank size and the same sizes.
"""
import math, re, sys

percent = int(sys.argv[1])
log = open(sys.argv[2], encoding='utf-8', errors='replace').read()
other = open(sys.argv[3], encoding='utf-8', errors='replace').read() if len(sys.argv) > 3 else None
scale = percent / 100.0
bad = 0


def check(what, ok, detail=''):
    global bad
    if not ok: bad += 1
    print('%s  %s%s' % ('ok ' if ok else 'BAD', what, (' - ' + str(detail)) if detail != '' and (not ok or detail) else ''))


check('the script ran to its end', 'RESULT: OK' in log, re.findall(r'RESULT[^\n]*', log)[-1:] or 'no result')
refused = re.findall(r'[^\n]*(?:NOT set|did not appear)[^\n]*', log)
check('nothing refused, nothing missing', not refused, refused[:3])
# (the old places of the game's own code; the fifth only shows with two phones: an empty message copied)
OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'LUAScriptHook.hpp:32', 'HeightMapModifier.cpp:5', 'NetServerTCP3.cpp:391')
found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', log) if not any(o in l for o in OLD)]
check('no new sanitizer finding', not found and 'AddressSanitizer' not in log, found[:3])
check('no array read past its end', 'ERROR: arraycheck' not in log)

said = re.findall(r'HouseRules: tank size (\d+)%: (\d+) tanks, the widest ([\d.]+) across \((server|client)\)', log)
if percent == 100:
    check('tanks of the game\'s own size: nothing said about it', not said, said[:2])
else:
    sides = set(s[3] for s in said)
    check('the size is told by the game and by the phone', ('client' in sides) and ('server' in sides or other is not None), sorted(sides))
    wrong = [s for s in said if int(s[0]) != percent or abs(float(s[2]) - 2 * scale) > 0.01]
    check('every tank is %.1f across' % (2 * scale), said and not wrong, wrong[:2] or said[:1])

sizes = re.findall(r'MobileSettings: size of (the tank whose turn it is|the nearest other tank): scale ([\d.]+), ([\d.]+) across; '
                   r'a shot meets it up to ([\d.]+) from its middle, ([\d.]+) along the ground, ([\d.]+) up( \(with its shield\))?', log)
check('the sizes were measured', len(sizes) >= 2, len(sizes))
for who, sc, across, mid, ground, up, shield in sizes:
    sc, across, mid, ground, up = float(sc), float(across), float(mid), float(ground), float(up)
    ok = abs(sc - scale) < 0.01 and abs(across - 2 * scale) < 0.01
    if shield:
        # a ball round the place the tank stands on, of the shield's radius times the scale: the same along the
        # ground as upwards, a little less at the height of the tank's middle; the game's shields are 3 to 8
        radius = up / scale
        ok = ok and abs(ground - up) <= 0.11 and 2.9 <= radius <= 8.1 and \
            abs(mid - math.sqrt(max(0.0, up * up - scale * scale))) <= 0.25
    else:
        ok = ok and abs(mid - scale) <= 0.11 and abs(up - 2 * scale) <= 0.11 and ground < scale
    check('%s: %s' % (who, 'its shield reaches %.1f (%.1f x %.1f)' % (up, up / scale, scale) if shield else
          'a ball of radius %.2f, %.2f high' % (mid, up)), ok, (sc, across, mid, ground, up))

blasts = re.findall(r'Blast: (.*?) is ([\d.]+) from a blast of ([\d.]+) \(([\d.]+) along the ground, (-?[\d.]+) up from its foot\): ([\d.]+) in 100', log)
worst = 0.0
for name, dist, radius, ground, up, hurt in blasts:
    dist, ground, up = float(dist), float(ground), float(up)
    want = max(0.0, math.sqrt(ground * ground + (up - scale) ** 2) - scale)
    worst = max(worst, abs(want - dist))
check('%d blasts near tanks: each as far from the tank as from a ball of radius %.1f' % (len(blasts), scale),
      worst <= 0.06 and (blasts or percent == 100), 'worst difference %.3f' % worst)
if percent != 100:
    check('a blast was near enough to a tank to be told of', len(blasts) >= 1)

if other is not None:
    said2 = re.findall(r'HouseRules: tank size (\d+)%: (\d+) tanks, the widest ([\d.]+) across \(client\)', other)
    check('the other phone plays with the same size', said2 and all(int(s[0]) == percent and abs(float(s[2]) - 2 * scale) < 0.01 for s in said2), said2[:1])
    sizes2 = re.findall(r'MobileSettings: size of [^:]*: scale ([\d.]+), ([\d.]+) across', other)
    check('the other phone measures the same tanks', sizes2 and all(abs(float(a) - scale) < 0.01 and abs(float(b) - 2 * scale) < 0.01 for a, b in sizes2), sizes2[:2])
    refused2 = re.findall(r'[^\n]*(?:NOT set|did not appear)[^\n]*', other)
    check('the other phone: its script ran to its end, nothing refused', 'RESULT: OK' in other and not refused2, refused2[:2])

print('%s: %d bad' % (sys.argv[2], bad))
sys.exit(1 if bad else 0)
