#!/usr/bin/env python3
"""items23.py <kind> <log> [<log>] -- what version 23's tests have to leave in their logs.
kinds: apoc6 (headless_classic_apoc23.txt), mods (headless_mods23.txt), amods (headless_apoc_mods23.txt),
pair <host's log> <other log> (headless_friends23_host.txt / _join.txt: two phones), gate <log> <the profile
written> (headless_gate23.txt), ai (headless_ai23.txt), charmsd (headless_charm_selfdestruct23.txt)."""
import re, sys
kind, path = sys.argv[1], sys.argv[2]
log = open(path, encoding='utf-8', errors='replace').read()
bad = 0
def check(what, ok, detail=''):
    global bad
    if not ok: bad += 1
    print('%s %s%s' % ('ok  ' if ok else 'BAD ', what, (' - ' + str(detail)) if detail != '' and not ok else ''))
def count(pat, text=None): return len(re.findall(pat, log if text is None else text))
def first(pat):
    m = re.search(pat, log)
    return m.start() if m else -1

def common(text, name='', gone=False):
    check('%sthe script ran to its end' % name, 'RESULT: OK' in text, re.findall(r'RESULT[^\n]*', text)[-1:] or 'no result')
    refused = re.findall(r'[^\n]*(?:NOT set|did not appear)[^\n]*', text)
    # (gone: the player's tank may be destroyed on the way - what was to be loaded and laid then is not)
    if gone: refused = [l for l in refused if 'TestWeapon' not in l and 'TestGun' not in l and 'TestAim' not in l]
    check('%snothing the script wanted was refused or missing%s' % (name, ' (but what a tank that was gone was to do)' if gone else ''),
          not refused, refused[:3])
    # (the undefined-behaviour checks find a handful of old things in the game's own code in every run of the
    # checking build - one of them only where a phone hosts a game: they were there before the port, and are
    # not counted - see items15.py)
    OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'HeightMapModifier.cpp:52', 'HeightMapModifier.cpp:53',
           'LUAScriptHook.hpp:32', 'NetServerTCP3.cpp:391')
    found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', text) if not any(o in l for o in OLD)]
    check('%sno line of the undefined-behaviour checks but the old ones' % name, not found, [f[-150:] for f in found[:3]])
    check('%sno address sanitizer, crash or library check line' % name,
          count(r'AddressSanitizer|Segmentation|terminate called|Assert|Error: attempt|_GLIBCXX_DEBUG', text) == 0)
    # (a computer player that says "failed to find a shot at 45.00 degrees" is thinking aloud: TestAILog)
    missing = [l for l in re.findall(r'[^\n]*(?:[Ff]ailed to (?:load|find|open)|does not exist|Cannot find)[^\n]*', text)
               if 'TankAI - failed to find a shot' not in l]
    check('%snothing that could not be loaded' % name, not missing, missing[:3])

def blasts(name, size, hurt, text=None):
    return count(r'Explosion: %s size %s hurt %s ' % (re.escape(name), re.escape(size), re.escape(hurt)), text)

def six_mods(text, far_shot):
    """The six weapons after the mods: what each leaves in a log when it is fired once (the RPG twice)."""
    stands = re.findall(r'Sentry: Infiltrator of player (\d+) stands at (\d+),(\d+)', text)
    bursts = re.findall(r'Sentry: burst (\d) at player (\d+), ([\d.]+) away', text)
    check('Infiltrator: a figure where it landed, six bursts at one tank within 80, eighteen bullets, then gone',
          len(stands) == 1 and [b[0] for b in bursts] == list('123456') and len(set(b[1] for b in bursts)) == 1 and
          all(float(b[2]) <= 80.0 for b in bursts) and blasts('Infiltrator', '2.0', '0.12', text) == 18 and
          count(r'Sentry: Infiltrator is gone after 18 shots', text) == 1,
          (stands, bursts, blasts('Infiltrator', '2.0', '0.12', text)))
    rockets = re.findall(r'Explosion: RPG size 8\.0 hurt 1\.00 at \d+,\d+ up (-?\d+)', text)
    check('RPG: three rockets, a blast of 8 and six pieces of 4 each; the one fired steeply up went off high in the air',
          len(rockets) == 3 and blasts('RPG', '4.0', '0.25', text) == 18 and int(rockets[2]) >= 40,
          (rockets, blasts('RPG', '4.0', '0.25', text)))
    aims = re.findall(r'test aim at ([^,\n]+), expected to land ([\d.]+) away', text)
    # (the test's aim at the tank in plain sight and at the one out of reach: the 2nd and 3rd of the run)
    if far_shot and len(aims) >= 3:
        check('RPG: laid straight at a tank 86 away it comes down within 6 of it; at one 196 away it falls 25 to 40 short',
              float(aims[1][1]) <= 6.0 and 25.0 <= float(aims[2][1]) <= 40.0, aims[1:3])
    said = re.findall(r'MobileGame: spotter: ([^\n]*)', text)
    if far_shot and len(aims) >= 3:
        # (the tank out of reach has a name of its own in every Apocalypse game: the test's third aim says it)
        gun = [c for c in said if 'short' in c and aims[2][0] in c]
        check('RPG: of the rocket that fell short the spotter does not say "more power"',
              len(gun) == 1 and 'more power' not in gun[0] and 'Power does not count' in gun[0], gun or said)
        # (the one fired steeply up meets the wall at the edge, 29 from the gun: "less power" is no help there)
        wall = [c for c in said if 'Off the map' in c]
        check('RPG: of the rocket that met the wall the spotter does not say "less power"',
              len(wall) == 1 and 'ess power' not in wall[0] and 'Power does not count' in wall[0], wall or said)
    check('Roller MIRV: fifteen rollers of 5', blasts('Roller MIRV', '5.0', '1.00', text) == 15, blasts('Roller MIRV', '5.0', '1.00', text))
    check('Roller Pit: a pit of 16 that hurts nobody, eighteen rollers of 7',
          blasts('Roller Pit', '16.0', '0.00', text) == 1 and blasts('Roller Pit', '7.0', '1.00', text) == 18,
          (blasts('Roller Pit', '16.0', '0.00', text), blasts('Roller Pit', '7.0', '1.00', text)))
    # (the mole's part of the log: from its first mound to the cage's first blast)
    a = text.find('Explosion: Angry Mole')
    b = text.find('Explosion: Inferno Cage')
    part = text[a:b if b > a else len(text)] if a >= 0 else ''
    rises = re.findall(r'Reseat: player (\d+) rises to ([\d.]+)', part)
    falls = re.findall(r'Fall: player (\d+) fell ([\d.]+) - (no parachute|a parachute)', part)
    who = rises[0][0] if rises else ''
    mine = [float(f[1]) for f in falls if f[0] == who]
    check('Angry Mole: three mounds and three holes of 6 that hurt nobody; one tank heaved up three times and dropped 5 to 8 each time',
          blasts('Angry Mole', '6.0', '0.00', text) == 6 and len(rises) == 3 and len(set(r[0] for r in rises)) == 1 and
          len(mine) == 3 and all(5.0 <= f <= 8.0 for f in mine), (blasts('Angry Mole', '6.0', '0.00', text), rises, falls))
    check('Inferno Cage: a blast of 12 where it stops, six fire bombs of 4',
          blasts('Inferno Cage', '12.0', '1.00', text) == 1 and blasts('Inferno Cage', '4.0', '0.80', text) == 6,
          (blasts('Inferno Cage', '12.0', '1.00', text), blasts('Inferno Cage', '4.0', '0.80', text)))

if kind == 'apoc6':
    common(log)
    for name in ('Lightning Strike', 'Lightning Storm', 'Meteor Shower', 'Earthquake', 'Self Destruct'):
        check('%s: the classic game has it and it was fired' % name, count(r'option TestWeapon %s: set' % re.escape(name)) == 1)
    check('Mirror Shield: the classic game has it', count(r'option TestGive Mirror Shield: set') == 1)
    strike, storm = blasts('Lightning Strike', '10.0', '1.00'), blasts('Lightning Storm', '10.0', '1.00')
    check('Lightning Strike: its bolts strike; Lightning Storm: more of them', strike >= 2 and storm > strike, (strike, storm))
    big = blasts('Meteor Shower', '18.0', '1.20')
    check('Meteor Shower: eight meteors', big == 8, big)
    check('Earthquake: six pulses that reach 128', blasts('Earthquake', '128.0', '0.25') == 6, blasts('Earthquake', '128.0', '0.25'))
    check('Self Destruct: the blast of 48 round the tank that set it off', blasts('Self Destruct', '48.0', '1.20') == 1)
    # (what is not aimed leaves the spotter with nothing to say - up to the Self Destruct, which is the end of
    # the tank that would be told)
    end = log.find('option TestWeapon Self Destruct')
    calls = re.findall(r'MobileGame: spotter: [^\n]*', log[:end if end >= 0 else len(log)])
    check('nothing said by the spotter about what was not aimed', not calls, calls[:2])
elif kind in ('mods', 'amods'):
    common(log)
    for name in ('Infiltrator', 'RPG', 'Roller MIRV', 'Roller Pit', 'Angry Mole', 'Inferno Cage'):
        check('%s: the %s game has it' % (name, 'Apocalypse' if kind == 'amods' else 'classic'),
              count(r'option TestWeapon %s: set' % re.escape(name)) == 1)
    six_mods(log, True)
elif kind == 'pair':
    other = open(sys.argv[3], encoding='utf-8', errors='replace').read()
    # (a target that is gone is not aimed at, and what a tank that is gone was to load is not loaded: the two
    # phones' scripts go on.  Anything else that was refused counts.)
    def ran(text, name):
        check('%s: the script ran to its end' % name, 'RESULT: OK' in text, re.findall(r'RESULT[^\n]*', text)[-1:] or 'no result')
        refused = [l for l in re.findall(r'[^\n]*(?:NOT set|did not appear)[^\n]*', text)
                   if 'TestAim' not in l and 'TestWeapon' not in l]
        check('%s: nothing the script wanted was refused or missing but an aim at a tank that was gone' % name, not refused, refused[:3])
        OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'HeightMapModifier.cpp:52', 'HeightMapModifier.cpp:53',
               'LUAScriptHook.hpp:32', 'NetServerTCP3.cpp:391')
        found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', text) if not any(o in l for o in OLD)]
        check('%s: no line of the undefined-behaviour checks but the old ones' % name, not found, [f[-150:] for f in found[:3]])
        check('%s: no address sanitizer, crash or library check line' % name,
              count(r'AddressSanitizer|Segmentation|terminate called|Assert|Error: attempt|_GLIBCXX_DEBUG', text) == 0)
        check('%s: nothing that could not be loaded' % name, count(r'[Ff]ailed to (load|find|open)|does not exist|Cannot find', text) == 0)
    ran(log, 'host')
    ran(other, 'other phone')
    check('nothing either phone asked for was refused by the game',
          count(r'which its shop does not sell this round: refused') == 0 and count(r'refused', other) == 0,
          re.findall(r'[^\n]*refused[^\n]*', log + other)[:3])
    # the same game on both phones: what the game's things did, line for line
    def sim(text):
        return re.findall(r'\[game\] ((?:Explosion: (?!WeaponMuzzle)|Laser: |Sentry: |Reseat: |Fall: |MobileGame: [^\n]* takes )[^\n]*)', text)
    h, j = sim(log), sim(other)
    where = ''
    if h != j:
        for i in range(max(len(h), len(j))):
            a = h[i] if i < len(h) else '(nothing)'
            b = j[i] if i < len(j) else '(nothing)'
            if a != b:
                where = 'line %d - host: %s / other: %s' % (i + 1, a, b)
                break
    check('the two phones saw the same game: %d lines on the host, %d on the other, the same line for line' % (len(h), len(j)),
          h == j and len(h) > 100, where or len(h))
    kinds = {}
    for l in h: kinds[l.split(':')[0].split(' ')[0]] = kinds.get(l.split(':')[0].split(' ')[0], 0) + 1
    print('     of these: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(kinds.items())))
    # what was fired, by whom (the game's own side says it: the host's log)
    shots = re.findall(r'Shot: ([^\n]*?) fires ([^\n]*?) \(has', log)
    for who, names in (('Player', ('Laser', 'Infiltrator', 'Angry Mole', 'RPG', 'Inferno Cage', 'Earthquake')),
                       ('Player(1)', ('Laser', 'Roller Pit', 'Roller MIRV', 'Lightning Strike', 'Meteor Shower', 'Lightning Storm', 'Self Destruct'))):
        fired = [w for p, w in shots if p == who]
        missing = [n for n in names if n not in fired]
        check('%s fired %s' % ('the host' if who == 'Player' else 'the other phone', ', '.join(names)), not missing,
              'not fired: %s (fired: %s)' % (', '.join(missing), ', '.join(fired)))
    # The Mirror Shield.  Both phones fire a Laser at each other in the first turn, raise a Mirror Shield in the
    # second and fire a Laser again in the third.  A gun cannot point below level, so a beam only reaches a tank
    # that does not stand much lower: at least one of the two first beams has to go through the other phone's
    # tank - and of every phone whose first beam did, the second has to stop at the other's shield and go
    # through nobody.  (The beams say so themselves, in both logs; the tanks' lives say the rest.)
    ids = {}
    m = re.search(r'MobileGame: player (\d+) joins as', log)
    if m: ids['Player'] = m.group(1)
    m = re.search(r'MobileGame: player (\d+) joins as', other)
    if m: ids['Player(1)'] = m.group(1)
    check('both phones raised a Mirror Shield', 'MobileSettings: test: Mirror Shield goes up' in log and
          'MobileSettings: test: Mirror Shield goes up' in other)
    beams = re.findall(r'Laser: Laser of player (\d+) from [^:]*: ([\d.]+) long of ([\d.]+), ([^;]*); through:([^\n]*)', log)
    went = 0
    for me, you in (('Player', 'Player(1)'), ('Player(1)', 'Player')):
        mine = [b for b in beams if b[0] == ids.get(me)][:2]
        took = sum(float(t) for t in re.findall(r'MobileGame: %s takes ([\d.]+), [\d.]+ left \(turn 1\)' % re.escape(you), log))
        if len(mine) < 2:
            check('%s: two beams at %s' % (me, you), False, mine)
            continue
        through = ids.get(you, '?') in mine[0][4].split()
        if not through:
            print('     %s\'s first beam did not reach %s (%s; through:%s) - nothing to learn from its second' % (me, you, mine[0][3], mine[0][4]))
            continue
        went += 1
        check('%s\'s Laser at %s without a Mirror Shield: the beam goes through the tank, which takes 20 or more' % (me, you),
              mine[0][3] == 'not stopped' and took >= 20.0, (mine[0], took))
        check('%s\'s Laser at %s behind a Mirror Shield: the beam stops at the shield and goes through nobody' % (me, you),
              mine[1][3] == 'stopped at the shield of player %s' % ids.get(you) and mine[1][4].strip() == 'nobody', mine[1])
        later = re.findall(r'MobileGame: %s takes ([\d.]+), [\d.]+ left \(turn 3\)' % re.escape(you), log)
        print('     %s in the third turn takes: %s' % (you, ', '.join(later) or 'nothing'))
    check('at least one of the two phones could reach the other with its first beam', went >= 1, beams)
    stands = re.findall(r'Sentry: Infiltrator of player (\d+) stands at (\d+),(\d+)', log)
    bursts = re.findall(r'Sentry: burst (\d) at (player \d+|nobody)', log)
    check('Infiltrator: a figure, six bursts, gone - on both phones', len(stands) == 1 and [b[0] for b in bursts] == list('123456') and
          count(r'Sentry: Infiltrator is gone after 18 shots') == 1 and count(r'Sentry: Infiltrator is gone after 18 shots', other) == 1,
          (stands, bursts))
    rises = re.findall(r'Reseat: player (\d+) rises to ([\d.]+)', log)
    falls = re.findall(r'Fall: player (\d+) fell ([\d.]+) - ([^\n]*)', log)
    check('Angry Mole: three mounds and three holes', blasts('Angry Mole', '6.0', '0.00', log) == 6, blasts('Angry Mole', '6.0', '0.00', log))
    print('     tanks set on top of a mound: %s; falls: %s' % (rises or 'none', [(f[0], f[1], f[2]) for f in falls] or 'none'))
    check('RPG: a blast of 8 and six pieces', blasts('RPG', '8.0', '1.00', log) == 1 and blasts('RPG', '4.0', '0.25', log) == 6,
          (blasts('RPG', '8.0', '1.00', log), blasts('RPG', '4.0', '0.25', log)))
    check('Inferno Cage: a blast of 12, six fire bombs', blasts('Inferno Cage', '12.0', '1.00', log) == 1 and blasts('Inferno Cage', '4.0', '0.80', log) == 6)
    check('Roller MIRV: fifteen rollers; Roller Pit: a pit and eighteen', blasts('Roller MIRV', '5.0', '1.00', log) == 15 and
          blasts('Roller Pit', '16.0', '0.00', log) == 1 and blasts('Roller Pit', '7.0', '1.00', log) == 18,
          (blasts('Roller MIRV', '5.0', '1.00', log), blasts('Roller Pit', '16.0', '0.00', log), blasts('Roller Pit', '7.0', '1.00', log)))
    check('Earthquake: six pulses; Meteor Shower: eight meteors; Self Destruct: its blast of 48',
          blasts('Earthquake', '128.0', '0.25', log) == 6 and blasts('Meteor Shower', '18.0', '1.20', log) == 8 and
          blasts('Self Destruct', '48.0', '1.20', log) == 1,
          (blasts('Earthquake', '128.0', '0.25', log), blasts('Meteor Shower', '18.0', '1.20', log), blasts('Self Destruct', '48.0', '1.20', log)))
    strike, storm = blasts('Lightning Strike', '10.0', '1.00', log), blasts('Lightning Storm', '10.0', '1.00', log)
    check('Lightning Strike: its bolts strike; Lightning Storm: more of them', strike >= 2 and storm > strike, (strike, storm))
elif kind == 'ai':
    common(log, gone=True)
    LOBBED = ('Roller MIRV', 'Roller Pit', 'Inferno Cage', 'Infiltrator')
    LEFT = ('RPG', 'Angry Mole', 'Self Destruct', 'Mirror Shield', 'Earthquake', 'Meteor Shower', 'Lightning Strike', 'Lightning Storm')
    buys = re.findall(r'TankAI - (\w+) buys: ([^\n(]*)', log)
    bought = set()
    for who, what in buys:
        for item in what.split(','):
            m = re.match(r'\s*\d+ x (.+?)\s*$', item)
            if m: bought.add(m.group(1))
    check('three computer players went shopping', len(set(b[0] for b in buys)) == 3, buys)
    check('they bought of the twelve what is lobbed - at least three of Roller MIRV, Roller Pit, Inferno Cage, Infiltrator',
          len([n for n in LOBBED if n in bought]) >= 3, sorted(bought))
    check('they bought none of what they cannot use: %s' % ', '.join(LEFT), not [n for n in LEFT if n in bought], sorted(bought))
    shots = re.findall(r'Shot: (\w+) fires ([^\n]*?) \(has', log)
    theirs = [w for p, w in shots if p != 'Player']
    used = sorted(set(w for w in theirs if w in LOBBED))
    check('they fired at least two of them', len(used) >= 2, sorted(set(theirs)))
    check('they fired none of the others', not [w for w in theirs if w in LEFT], sorted(set(theirs)))
    print('     bought: %s' % ', '.join(sorted(bought)))
    print('     fired: %s' % ', '.join('%s %d' % (w, theirs.count(w)) for w in sorted(set(theirs))))
    print('     "close" %d times, "far" %d times; %s' % (count(r'TankAI - close distance to target'), count(r'TankAI - far distance to target'),
          '; '.join(re.findall(r'\[p:\w+\] killed \[p:\w+\] with an? \[w:[^\]]+\]', log)) or 'nobody destroyed'))
elif kind == 'charmsd':
    common(log)
    me = re.search(r'MobileGame: player (\d+) joins as "Player"', log)
    mine = me.group(1) if me else '?'
    check('the player bought a Self Destruct and a Lucky Charm and fired the Self Destruct',
          count(r'option TestBuy Self Destruct: set') == 1 and count(r'option TestBuy Lucky Charm: set') == 1 and
          count(r'Shot: Player fires Self Destruct') == 1)
    check('the tank that set it off is destroyed by it', count(r'\[p:Player\] killed self with a \[w:Self Destruct\]') == 1)
    check('no Lucky Charm saved it', count(r'Gear: a Lucky Charm saved player %s\b' % mine) == 0 and mine != '?',
          re.findall(r'Gear: a Lucky Charm saved player \d+', log))
    print('     charms that saved other tanks in this game: %d' % count(r'Gear: a Lucky Charm saved player'))
elif kind == 'gate':
    common(log)
    profile = open(sys.argv[3], encoding='utf-8', errors='replace').read()
    check('the mark of the round is the gate', count(r'AimAssist: aim mark: the gate \(one hoop 6 along the flight\)') >= 1)
    check('no other mark is named in the log', count(r'AimAssist: aim mark \d+') == 0, re.findall(r'AimAssist: aim mark \d+[^\n]*', log)[:2])
    check('the round\'s menu has no "Aim marks" and Settings no row for a mark',
          count(r"'Aim marks' gone") == 1 and count(r"'AimMarkNext' gone") == 1 and count(r"'AimMark:Gate' gone") == 1)
    check('the profile written afterwards has no aimMark and no marksOf line',
          'aimMark=' not in profile and 'marksOf=' not in profile and 'name=' in profile,
          [l for l in profile.split('\n') if 'ark' in l])
else:
    print('unknown kind', kind)
    bad += 1
print('%s: %d bad' % (kind, bad))
sys.exit(1 if bad else 0)
