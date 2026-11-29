#!/usr/bin/env python3
"""items15.py <kind> <log> -- what version 15's tests have to leave in their logs.
kinds: a (headless_items15_a.txt), b (headless_items15_b.txt), apoc6 (headless_classic_apoc6.txt),
gear (headless_gear15.txt), repairbot, frozen, timed, twist<N> (headless_twists15.txt with S3D_TEST_TWIST=N)."""
import re, sys
kind, path = sys.argv[1], sys.argv[2]
log = open(path, encoding='utf-8', errors='replace').read()
bad = 0
def check(what, ok, detail=''):
    global bad
    if not ok: bad += 1
    print('%s %s%s' % ('ok  ' if ok else 'BAD ', what, (' - ' + str(detail)) if detail != '' and not ok else ''))
def count(pat): return len(re.findall(pat, log))
def first(pat):
    m = re.search(pat, log)
    return m.start() if m else -1

check('the script ran to its end', 'RESULT: OK' in log, re.findall(r'RESULT[^\n]*', log)[-1:] or 'no result')
# (the test aim has no flight to work out for what is not one plain shell - the Shotgun: that is not a refusal)
refused = [l for l in re.findall(r'[^\n]*(?:NOT set|did not appear)[^\n]*', log) if not (kind == 'apoc6' and 'TestAim' in l)]
check('nothing the script wanted was refused or missing', not refused, refused[:3])
# (the undefined-behaviour checks find four old things in the game's own code in every run of the checking build - a
# shift by 32 in the random numbers, memcpy of nothing from a null pointer, a signed overflow in the noise of the
# landscape, a bool that is copied before it is set: they were there before the port, and are not counted)
OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'HeightMapModifier.cpp:52', 'HeightMapModifier.cpp:53',
       'LUAScriptHook.hpp:32')
found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', log) if not any(o in l for o in OLD)]
check('no line of the undefined-behaviour checks but the four old ones', not found, [f[-150:] for f in found[:3]])
check('no address sanitizer, crash or library check line', count(r'AddressSanitizer|Segmentation|terminate called|Assert|Error: attempt|_GLIBCXX_DEBUG') == 0)
check('nothing that could not be loaded', count(r'[Ff]ailed to (load|find|open)|does not exist|Cannot find') == 0,
      re.findall(r'[^\n]*(?:[Ff]ailed to (?:load|find|open)|does not exist|Cannot find)[^\n]*', log)[:3])

if kind == 'a':
    check('Wind-up Mouse: it ran to a tank and went off like a Missile',
          count(r'Walker: Wind-up Mouse ends at \d+,\d+ after [\d.]+ \(it got there\)') == 1 and count(r'Explosion: Wind-up Mouse size 6\.0 hurt 1\.00') == 1)
    m = re.search(r'Roller: Snowball has rolled ([\d.]+) and goes off at stage (\d)', log)
    sizes = {0: '3.0', 1: '5.0', 2: '7.0', 3: '9.5', 4: '12.0'}
    check('Snowball: it rolled, grew, and went off as big as it had grown',
          bool(m) and int(m.group(2)) >= 1 and float(m.group(1)) >= 10.0 * int(m.group(2)) and
          count(r'Explosion: Snowball size %s hurt 1\.00' % re.escape(sizes[int(m.group(2))])) == 1, m.group(0) if m else 'no roll')
    check('Bowling Ball: a tank knocked 18 along and 20 off its life, no blast that hurts',
          count(r'Knock: Bowling Ball knocks player \d+') >= 1 and count(r'TankShove: Bowling Ball moves player \d+ by 18\.0') >= 1 and
          count(r'Explosion: Bowling Ball size 1\.5 hurt 0\.00') == 1 and count(r'Explosion: Bowling Ball size [\d.]+ hurt (?!0\.00)') == 0)
    m = re.search(r'Explosion: Fireworks size 5\.0 hurt 0\.00 at \d+,\d+ up (-?\d+)', log)
    check('Fireworks: the burst well over the land, then twelve stars',
          bool(m) and int(m.group(1)) >= 20 and count(r'Explosion: Fireworks size 4\.0 hurt 0\.50') == 12,
          '%s, %d stars' % (m.group(0) if m else 'no burst', count(r'Explosion: Fireworks size 4\.0 hurt 0\.50')))
    f, i, t = first(r'FreezeBlast: player \d+ is frozen for 1'), first(r'Ice: player \d+ is frozen'), first(r'Ice: player \d+ has thawed')
    check('Freeze Bomb: a tank frozen for a turn, then thawed', f >= 0 and i >= 0 and t > max(f, i) and count(r'Explosion: Freeze Bomb size 6\.0 hurt 0\.00') == 1)
    p, k, g, e = (first(r'PlaceThing: Time Bomb of player \d+'), first(r'ThingTurn: Time Bomb \d+ of player \d+ ticks, 1 to go'),
                  first(r'ThingTurn: Time Bomb \d+ of player \d+ goes off'), first(r'Explosion: Time Bomb Blast size 16\.0 hurt 1\.00'))
    check('Time Bomb: set down, ticked for a turn, went off like a Nuke', 0 <= p < k < g < e, (p, k, g, e))
if kind == 'b':
    strikes = re.findall(r'ThingStrike: Thunder Cloud Turn takes ([\d.]+) of', log)
    check('Thunder Cloud: three turns, 30 each from what is under it, then gone',
          count(r'PlaceThing: Thunder Cloud of player \d+') == 1 and strikes == ['30.0'] * 3 and count(r'ThingTurn: Thunder Cloud \d+ has rained itself out') == 1, strikes)
    rises = [float(r) for r in re.findall(r'Reseat: player \d+ rises to ([\d.]+)', log)]
    # (the column comes up in four swells: version 15's runs, with tanks of the game's own size, logged three
    # lifts of the tank on it; with the giants of version 18 all four lift it)
    check('Pillar: the tank on it rose in three steps or four', len(rises) in (3, 4) and all(a < b for a, b in zip(rises, rises[1:])), rises)
    up = re.findall(r'Tornado: player (\d+) is picked up', log)
    down = re.findall(r'Tornado: player (\d+) is let go at \d+,\d+, ([\d.]+) up', log)
    check('Tornado: every tank it picked up it let go again, in the air', len(up) >= 1 and sorted(up) == sorted(d[0] for d in down) and all(float(d[1]) > 3 for d in down), (up, down))
    check('Supply Flare: a crate, and a prize for who hit it', count(r'Prize: player \d+ gets \d+ x ') == 1)
    check('Bounty: a price of 10000 on a tank', count(r'Bounty: a price of 10000 on player \d+') == 1 and count(r'BountyTag: a price on player \d+') == 1)
if kind == 'apoc6':
    for name in ('Shotgun', 'EMP Grenade', 'Wall Of Dirt', 'Hornet Nest', 'Volcano', 'Sat. Strike'):
        check('%s: fired in the classic game, its blasts' % name, count(r'option TestWeapon %s: set' % re.escape(name)) == 1 and
              count(r'Explosion: %s size' % re.escape(name)) >= 1, count(r'Explosion: %s size' % re.escape(name)))
if kind == 'apoc15':
    for name in ('Wind-up Mouse', 'Snowball', 'Bowling Ball', 'Fireworks', 'Freeze Bomb', 'Time Bomb', 'Thunder Cloud', 'Pillar',
                 'Tornado', 'Supply Flare', 'Bounty'):
        check('%s: the mod\'s tank has it' % name, count(r'option TestWeapon %s: set' % re.escape(name)) == 1)
    check('Wind-up Mouse ran', count(r'Walker: Wind-up Mouse ends at') == 1)
    check('Snowball rolled', count(r'Roller: Snowball has rolled') == 1)
    check('Bowling Ball rolled (its harmless end)', count(r'Explosion: Bowling Ball size 1\.5 hurt 0\.00') == 1)
    check('Fireworks burst into twelve', count(r'Explosion: Fireworks size 4\.0 hurt 0\.50') == 12, count(r'Explosion: Fireworks size 4\.0'))
    check('Freeze Bomb went off', count(r'Explosion: Freeze Bomb size 6\.0 hurt 0\.00') == 1)
    check('Time Bomb set down, ticked and went off', count(r'PlaceThing: Time Bomb of player') == 1 and count(r'ThingTurn: Time Bomb \d+ of player \d+ goes off') == 1)
    check('Thunder Cloud set up and took its turns', count(r'PlaceThing: Thunder Cloud of player') == 1 and count(r'ThingTurn: Thunder Cloud \d+') >= 2)
    check('Pillar rose', count(r'Explosion: Pillar size') >= 1 or count(r'Reseat: ') >= 1, count(r'Pillar'))
    check('Tornado went', count(r'Tornado: Tornado from') == 1)
    check('Supply Flare called a crate', count(r'PlaceThing: Supply Crate|Supply Crate') >= 1 or count(r'Explosion: Supply Flare') >= 1, count(r'Supply'))
    check('Bounty went off', count(r'Explosion: Bounty size 2\.0 hurt 0\.00') == 1)
if kind == 'gear':
    check('Anchor: a Big Shove on the tank left it where it stood', count(r'TankShove: player \d+ has an Anchor and stays') >= 1)
    check('Anchor: a Tornado on the tank left it where it stood', count(r'Tornado: player \d+ has an Anchor and stays') >= 1 and count(r'Tornado: player \d+ is picked up') == 0)
    t, c = first(r'Bounty: a price of 10000 on player \d+'), first(r'Bounty: player \d+ collects 10000 for player \d+')
    check('Bounty: put on a tank, and collected by who destroyed it', 0 <= t < c)
if kind == 'repairbot':
    h, m = first(r'MobileGame: Player takes [\d.]+'), first(r'Gear: a Repair Bot mends player \d+ by 10')
    check('Repair Bot: bought, and 10 mended at the next turn after a hit', 0 <= h < m and count(r"shop \(round 1\): [^\n]*Repair Bot") >= 1)
if kind == 'frozen':
    f, t = first(r'FreezeBlast: player \d+ is frozen for 1'), first(r'Ice: player \d+ has thawed')
    check("Frozen: the player's own tank, for a turn", 0 <= f < t and count(r'\[combat\] : \[p:Player\] is frozen') == 1)
if kind == 'timed':
    check('a clock on the turn, and the tank fired as aimed when it ran out',
          count(r"'TurnTime' at") >= 1 and count(r"TouchControls: the turn's time is up \([\d.]+ s left\): fired as aimed") >= 1)
    check('the twist explained by its chip', count(r"TouchControls: the round's twist explained: ") == 1)
if kind.startswith('twist'):
    n = int(kind[5:])
    names = {10: 'Powder kegs', 11: 'Musical chairs', 12: 'Thunderstorm', 13: 'Heavy shells', 14: 'Twisters', 15: 'Supply drop', 16: 'Most wanted', 17: 'Sudden death'}
    check('the round has the twist and its chip says what it is', count(r'HouseRules: round 1 twist %d \(%s\)' % (n, names[n])) >= 1 and
          count(r"TouchControls: the round's twist explained: %s - " % names[n]) == 1)
    if n == 10: check('kegs stand about the land, as many on the game\'s side as on the phone\'s',
                      re.findall(r'HouseRules: (\d+) powder kegs on the land \(server\)', log) == re.findall(r'HouseRules: (\d+) powder kegs on the land \(client\)', log) != [])
    if n == 11: check('everybody changed places, on an odd turn', count(r'Musical chairs: everybody changes places') >= 1)
    if n == 12: check('a bolt a turn, 20 each', len(re.findall(r'ThingStrike: Twist Bolt takes 20\.0 of', log)) >= 2, re.findall(r'ThingStrike: Twist Bolt takes ([\d.]+)', log))
    if n == 13: check('gravity is -16', count(r'Level option Gravity has been changed from -10 to -16') >= 1)
    if n == 14:
        ups = [float(u) for u in re.findall(r'Tornado: player \d+ is let go at \d+,\d+, ([\d.]+) up', log)]
        check('a whirlwind a turn; what it carries is let go low', count(r'Tornado: Twist Tornado from') >= 2 and all(u < 8.0 for u in ups), ups)
    if n == 15: check('a crate a turn (two to begin with), the same on the game\'s side and the phone\'s',
                      count(r'a crate lands at \d+,\d+ \(client\)') >= 4 and count(r'a crate lands at \d+,\d+ \(client\)') == count(r'a crate lands at \d+,\d+ \(server\)'))
    if n == 16: check('a price on the leader\'s head', count(r'WANTED: \[p:[^\]]+\] - \$10,000') == 1 and count(r'Bounty: a price of 10000 on player') == 1)
    if n == 17: check('sudden death from the first turn', count(r'Level option SuddenDeathTurn has been changed from 10 to 1') >= 1 and count(r'TouchControls: sudden death \(round 1, turn 1\)') == 1)
sys.exit(1 if bad else 0)
