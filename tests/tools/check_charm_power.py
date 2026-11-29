#!/usr/bin/env python3
"""check_charm_power.py <log.txt of a run of tests/headless_charm_power.txt> ...

Did the run show what it is for (Scorched3D for Android 22: a tank that is hurt fires as far as a whole one)?
  - the round's rules say "power by health off";
  - the player's Lucky Charm saved the player's tank ("Gear: a Lucky Charm saved player <the player>");
  - the gun took all the power it was asked for with every life the tank had, the one life after the charm
    included ("MobileGame: test: the gun at ... power 1000.0 of 1000.0 asked - the tank has 1.0 of 150.0 life").
Prints a line for each log and ends with 1 if one of them did not."""
import re
import sys

bad = 0
for path in sys.argv[1:]:
    log = open(path, errors='replace').read()
    said = []
    if 'power by health off' not in log: said.append('the rules do not say "power by health off"')
    me = re.search(r"HouseRules: player (\d+)'s shop", log)
    saved = re.findall(r'Gear: a Lucky Charm saved player (\d+)', log)
    if not me or me.group(1) not in saved: said.append("the player's charm did not save the player's tank")
    asked = re.findall(r'test: the gun at turn [0-9.]+, barrel 45\.0, power ([0-9.]+) of ([0-9.]+) asked - the tank has ([0-9.]+) of ([0-9.]+) life', log)
    short = [a for a in asked if float(a[0]) + 0.05 < float(a[1])]
    if short: said.append('the gun took less than it was asked for: %s' % ', '.join('%s of %s with %s life' % a[:3] for a in short))
    lives = [float(a[2]) for a in asked]
    if not any(l <= 1.0 for l in lives): said.append('the gun was never asked with one life')
    if said:
        bad += 1
        print('%s: FAILED - %s' % (path, '; '.join(said)))
    else:
        print('%s: OK - all its power with %s life' % (path, ', '.join('%g' % l for l in lives)))
sys.exit(1 if bad else 0)
