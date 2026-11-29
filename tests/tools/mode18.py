#!/usr/bin/env python3
"""mode18.py <standard|easy> <log> [<other phone's log>] [--all] -- what a game played in one of the two modes has to
leave in its log (tests/headless_mode.txt, headless_mode_easy.txt, headless_friends_mode_host/join.txt; run with
S3D_TEST_BLASTLOG=1).

  Standard: tanks three times the game's models (TankSize 300), AimGuide 0 - nothing shown of a shot's flight
            but a short line where the barrel points;
  Easy:     tanks one and a half times (TankSize 150), AimGuide 1 - a line to just past the top of the flight.
  A Spotter Drone gives the tank that has one a step more (0 -> 1, 1 -> 2: the whole flight and its end).

Checked here:
 * every "MobileGame: rules of this round: ... tank size N ... aim guide G" has the mode's N and G;
 * "AimAssist: aim help H (...)": the first is G; after "option TestGive Spotter Drone" there is one with
   G + 1, and none that is anything else;
 * with a second log (the phone that joined): the same N and G in its rules, and its aim help G only - the
   host's drone is the host's;
 * everything tests/tools/size16.py checks for tanks of N per cent (the sizes a shot meets, the blasts).
"""
import os, re, subprocess, sys

mode = sys.argv[1]
if mode not in ('standard', 'easy'): sys.exit('standard or easy, not "%s"' % mode)
percent, guide = (300, 0) if mode == 'standard' else (150, 1)
showAll = '--all' in sys.argv
paths = [a for a in sys.argv[2:] if a != '--all'][:2]
logs = [open(p, encoding='utf-8', errors='replace').read() for p in paths]
bad = 0


def check(what, ok, detail=''):
    global bad
    if not ok: bad += 1
    print('%s  %s%s' % ('ok ' if ok else 'BAD', what, (' - ' + str(detail)) if detail != '' and (not ok or detail) else ''))


for n, log in enumerate(logs):
    who = 'the phone that joined: ' if n else ''
    rules = re.findall(r'MobileGame: rules of this round: [^\n]*?tank size (\d+),[^\n]*?aim guide (\d+)', log)
    wrong = [r for r in rules if int(r[0]) != percent or int(r[1]) != guide]
    check('%sthe round\'s rules: tank size %d, aim guide %d' % (who, percent, guide), rules and not wrong, wrong[:2] or len(rules))
    helps = [(m.start(), int(m.group(1))) for m in re.finditer(r'AimAssist: aim help (\d)', log)]
    check('%sthe first thing shown of a shot\'s way is the mode\'s (%d)' % (who, guide), helps and helps[0][1] == guide,
          [h[1] for h in helps][:4])
    given = re.search(r'option TestGive Spotter Drone: set', log)
    if given:
        after = [h[1] for h in helps if h[0] > given.start()]
        check('%swith the Spotter Drone: a step more (%d)' % (who, guide + 1), after and after[0] == guide + 1, after[:3])
    odd = [h[1] for h in helps if h[1] not in ((guide, guide + 1) if given else (guide,))]
    check('%snothing else was ever shown' % who, not odd, odd[:3])

# (the sizes: the old check, for this mode's tanks)
here = os.path.dirname(os.path.abspath(__file__))
done = subprocess.run([sys.executable, os.path.join(here, 'size16.py'), str(percent)] + paths, stdout=subprocess.PIPE,
                      stderr=subprocess.STDOUT, universal_newlines=True)
lines = [l for l in done.stdout.splitlines() if l.strip()]
for l in lines:
    if l.startswith('BAD') or showAll: print('     size16: ' + l)
check('size16.py %d: %s' % (percent, lines[-1] if lines else 'said nothing'), done.returncode == 0)

print('%s (%s): %d bad' % (paths[0], mode, bad))
sys.exit(1 if bad else 0)
