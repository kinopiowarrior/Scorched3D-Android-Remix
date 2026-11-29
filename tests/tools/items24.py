#!/usr/bin/env python3
"""items24.py <kind> <log> [...] -- what version 24's tests have to leave in their logs.
kinds:
  townfire <log>              headless_townfire24.txt: a town on fire, and the turns end
  turncap <log>               the same script with S3D_TEST_OLDFIRE=1 S3D_TEST_TURNCAP=40: a turn that does not
                              end is stopped, and the game goes on
  roundcap <log> [limit]      headless_roundcap24.txt with S3D_TEST_OLDFIRE=1 S3D_TEST_TURNCAP=20: a round that is
                              over while its last shots do not end gets its scores (limit: the seconds it
                              was run with, 20 unless given - 90 is the game's own)
  doomsday <log> added|meteors|lightning
                              headless_doomsday24.txt with S3D_TEST_TWIST=18: both events added (a land that has
                              none), or the land's own meteors / lightning made the ones that hurt
  noskytwist <log>            the same script with S3D_TEST_TWIST=0: the lands' events are the show they were
  reactive <log>              headless_reactive24.txt with S3D_TEST_TWIST=19
  plaindeaths <log>           the same script with S3D_TEST_TWIST=0: a tank goes off as it always did
  pair <host's log> <other log> 18|19
                              headless_friends24_host.txt / _join.txt: two phones, the same game on both
  onegame <log>               any game played by a test of version 24: nothing of the Apocalypse game was read
"""
import re, sys
kind, path = sys.argv[1], sys.argv[2]
log = open(path, encoding='utf-8', errors='replace').read()
bad = 0
def check(what, ok, detail=''):
    global bad
    if not ok: bad += 1
    print('%s %s%s' % ('ok  ' if ok else 'BAD ', what, (' - ' + str(detail)) if detail != '' and not ok else ''))
def count(pat, text=None): return len(re.findall(pat, log if text is None else text))

# (the undefined-behaviour checks find a handful of old things in the game's own code in every run of the
# checking build - one of them only where a phone hosts a game: they were there before the port, and are not
# counted - see items15.py)
OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'HeightMapModifier.cpp:52', 'HeightMapModifier.cpp:53',
       'LUAScriptHook.hpp:32', 'NetServerTCP3.cpp:391')

def common(text, name='', gone=False):
    check('%sthe script ran to its end' % name, 'RESULT: OK' in text, re.findall(r'RESULT[^\n]*', text)[-1:] or 'no result')
    refused = re.findall(r'[^\n]*(?:NOT set|did not appear|did not go away)[^\n]*', text)
    # (gone: the player's tank or the one aimed at may be destroyed on the way - what was to be loaded and laid
    # then is not)
    if gone: refused = [l for l in refused if 'TestWeapon' not in l and 'TestGun' not in l and 'TestAim' not in l and 'TestGive' not in l]
    check('%snothing the script wanted was refused or missing%s' % (name, ' (but what a tank that was gone was to do)' if gone else ''),
          not refused, refused[:3])
    found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', text) if not any(o in l for o in OLD)]
    check('%sno line of the undefined-behaviour checks but the old ones' % name, not found, [f[-150:] for f in found[:3]])
    check('%sno address sanitizer, crash or library check line' % name,
          count(r'AddressSanitizer|Segmentation|terminate called|Assert|Error: attempt|_GLIBCXX_DEBUG', text) == 0)
    missing = [l for l in re.findall(r'[^\n]*(?:[Ff]ailed to (?:load|find|open)|does not exist|Cannot find)[^\n]*', text)
               if 'TankAI - failed to find a shot' not in l]
    check('%snothing that could not be loaded' % name, not missing, missing[:3])
    # (the app has one game: nothing may ask for the other's data, and no round may be an Apocalypse round)
    apoc = re.findall(r'[^\n]*(?:globalmods/apoc|Mod: apoc|mod "apoc")[^\n]*', text)
    check('%snothing of the Apocalypse mod\'s own folder was asked for' % name, not apoc, apoc[:2])

def shots_took(text=None):
    return [float(x) for x in re.findall(r'ServerTurns: the shots went on for ([0-9.]+) seconds', log if text is None else text)]

DEATHS = ('Acid Blast', 'Tank Explosion', 'Hvy Riot Bomb', 'Nuke', 'Ton Of Dirt', 'Funky Bomb', 'Fatman', 'EMP Missile',
          'Landscaper', 'Quicksand', 'Gas Grenade', 'Dirt Charge')
OWN_DEATHS = ('Baby Nuke', 'Nuke', 'Ton Of Dirt', 'Hvy Riot Bomb', 'Funky Bomb', 'Dirt Charge')
SIX = ('Landscaper', 'Quicksand', 'EMP Missile', 'Acid Blast', 'Fatman', 'Gas Grenade')
# (what a building's own fire is: the "burnaction" of the things of the town lands)
FIRES = ('LargeBldgBurn', 'SmallBldgBurn', 'FarmBurn', 'Factory Burn', 'Large Bldg', 'Small Bldg')

def burns(text=None):
    """every fire on a thing of the land: (name, id, damage, life before, weapon, has a fire of its own)"""
    out = []
    for m in re.finditer(r'Burn: (.*?) ?(\d{6,}) at (-?\d+),(-?\d+): ([0-9.]+) of ([0-9.]+) by ([^\n(]*?)( \(has no fire of its own\))?\n',
                         log if text is None else text):
        out.append((m.group(1), m.group(2), float(m.group(5)), float(m.group(6)), m.group(7).strip(), m.group(8) is None))
    return out

if kind == 'townfire':
    # (a round that is over before the sixth turn - the last tank but one gone - has no sixth shower)
    common(log, gone=True)
    check('the round is a round of Twisters on Apoc City in its stormy look',
          count(r'twist 14 \(Twisters\)') >= 1 and count(r'landscape Apoc City \(shape [^\n]*texcity1_storm') >= 1)
    fired = count(r'Shot: Player fires Meteor Shower')
    over = count(r'Round finished') >= 1
    check('six Meteor Showers were fired, or five in a round that was over by then (%d)' % fired, fired == 6 or (fired == 5 and over), fired)
    took = shots_took()
    # (the sixth turn's line is missing when that turn ended the round: the round's end is waited for elsewhere)
    check('every turn\'s shots came to rest: %d turns timed, the longest %.1f seconds (a Meteor Shower alone is some 30)'
          % (len(took), max(took) if took else 0), len(took) >= 5 and max(took) < 75.0, took)
    check('no turn had to be stopped', count(r'still going on after') == 0 and count(r'the turn was stopped') == 0)
    all_burns = burns()
    own = [b for b in all_burns if b[5]]
    check('buildings were on fire: %d fires on %d things with a fire of their own' % (len(own), len(set(b[1] for b in own))),
          len(set(b[1] for b in own)) >= 3, len(own))
    # (a thing with a fire of its own is set alight by a fire once: the first time that fire hurts it.  That
    # takes a third of its full life at least, so three such and it is gone.  A fire's later steps take what
    # they always took.)
    thirds = {}
    lives = {}
    for name, ident, damage, life, weapon, has in own:
        lives.setdefault(ident, []).append(life)
    full = dict((i, max(l)) for i, l in lives.items())
    for name, ident, damage, life, weapon, has in own:
        # (a third of what it had when it was whole - or more: 16.68 of a 50, 25.01 of a 75, 33.34 of a 100)
        if damage >= full[ident] / 3.0 - 0.02 and damage >= 8.0: thirds[ident] = thirds.get(ident, 0) + 1
    most = max(thirds.values()) if thirds else 0
    check('no building was set alight more than three times (the most: %d; %d buildings were set alight)' % (most, len(thirds)),
          thirds and most <= 3, sorted(thirds.items(), key=lambda kv: -kv[1])[:3])
    blasts = {}
    for m in re.finditer(r'Explosion: (LargeBldgBurn|SmallBldgBurn|FarmBurn) size [0-9.]+ hurt [0-9.]+ at (-?\d+),(-?\d+)', log):
        key = (m.group(2), m.group(3))
        blasts[key] = blasts.get(key, 0) + 1
    most_b = max(blasts.values()) if blasts else 0
    check('no building\'s own fire went off more than three times at one place (the most: %d, %d in all)' % (most_b, sum(blasts.values())),
          blasts and most_b <= 3, sorted(blasts.items(), key=lambda kv: -kv[1])[:3])

elif kind == 'turncap':
    common(log, gone=True)
    stopped = re.findall(r'ServerTurns: the shots of this turn are still going on after (\d+) seconds: stopped', log)
    check('a turn\'s shots were still going on after 40 seconds and were stopped (%d times)' % len(stopped),
          len(stopped) >= 1 and all(40 <= int(s) <= 42 for s in stopped), stopped)
    server = count(r'AdminSimAction: the turn was stopped after \d+ seconds[^\n]*\(server\)')
    client = count(r'AdminSimAction: the turn was stopped after \d+ seconds[^\n]*\(client\)')
    check('what was going on was taken away on the game\'s side and on the phone\'s, as often', server == len(stopped) and client == len(stopped),
          (server, client))
    fired = count(r'Shot: Player fires Meteor Shower')
    over = count(r'Round finished') >= 1
    check('the game went on: six Meteor Showers were fired, or five in a round that was over by then (%d)' % fired,
          fired == 6 or (fired == 5 and over), fired)
    after = log[log.find('the turn was stopped'):]
    check('turns were played after the stop (%d shots by the player after it)' % count(r'Shot: Player fires', after),
          count(r'Shot: Player fires', after) >= 2)
    own = [b for b in burns() if b[5]]
    small = [b for b in own if b[4] in FIRES and b[2] < 1.0]
    check('the fires were the ones that feed themselves (%d fires of a building on itself or its neighbour that took less than 1)' % len(small),
          len(small) > 100, len(small))

elif kind == 'roundcap':
    common(log)
    check('a Meteor Shower was fired and every tank taken off the land while it came down',
          count(r'Shot: Player fires Meteor Shower') == 1 and count(r'Killing all players') >= 1)
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    stopped = re.findall(r'ServerStateFinishWait: the round\'s last shots are still going on after (\d+) seconds: stopped', log)
    check('the round\'s last shots were still going on after %d seconds and were stopped, once' % limit, len(stopped) == 1 and
          limit <= int(stopped[0]) <= limit + 2, stopped)
    server = count(r'AdminSimAction: the turn was stopped after \d+ seconds[^\n]*\(server\)')
    client = count(r'AdminSimAction: the turn was stopped after \d+ seconds[^\n]*\(client\)')
    check('what was going on was taken away on the game\'s side and on the phone\'s', server == 1 and client == 1, (server, client))
    check('the turn itself was not what was stopped', count(r'ServerTurns: [^\n]* still going on') == 0)
    check('the scores came', "'Next round'" in log and 'scores.png' in log)

elif kind in ('doomsday', 'noskytwist'):
    common(log, gone=True)
    if kind == 'doomsday':
        want = sys.argv[3]
        check('the round is a round of Doomsday', count(r'twist 18 \(Doomsday\)') >= 1)
        said = {'added': r'meteors added, lightning added', 'meteors': r'meteors the land\'s own, now hurting, lightning added',
                'lightning': r'meteors added, lightning the land\'s own, now hurting'}[want]
        check('the game says what the round has (%s), on its own side and on the phone\'s' % want,
              count(r'doomsday over this round: %s \(server\)' % said) >= 1 and count(r'doomsday over this round: %s \(client\)' % said) >= 1,
              re.findall(r'doomsday over this round[^\n]*', log)[:2])
        meteors = count(r'Event: Twist Sky Meteor')
        bolts = count(r'Event: Twist Sky Bolt')
        check('meteors and lightning came: %d showers, %d bolts' % (meteors, bolts), meteors >= 2 and bolts >= 4, (meteors, bolts))
        if want == 'meteors':
            check('the land\'s own meteors were the ones that hurt', count(r'Event: Twist Sky Meteor in place of the land\'s Meteor') == meteors)
        if want == 'lightning':
            check('the land\'s own lightning was the one that hurts', count(r'Event: Twist Sky Bolt in place of the land\'s Lightning') == bolts)
        check('nothing fell that is a show', count(r'Event: (Meteor|Lightning)\n') == 0, count(r'Event: (Meteor|Lightning)\n'))
        blasts = re.findall(r'Explosion: Twist Sky Meteor size ([0-9.]+) hurt ([0-9.]+)', log)
        check('a meteor\'s blast is 4 across and hurts by half (%d blasts)' % len(blasts),
              len(blasts) >= meteors and all(b == ('4.0', '0.50') for b in blasts), sorted(set(blasts))[:3])
        passes = re.findall(r'Lightning: Twist Sky Bolt passes (.*?) ?(\d+): ([0-9.]+), which takes ([0-9.]+)', log)
        tanks = [p for p in passes if p[1].startswith('9')]
        okay = all(float(p[2]) % 25.0 == 0 and abs(float(p[3]) - float(p[2]) * 0.4) < 0.01 for p in tanks)
        check('a bolt takes 10 from a tank for every piece of it that passes (%d tanks were passed: %s)' %
              (len(tanks), ', '.join(sorted(set('%s %s' % (p[0], p[3]) for p in tanks))[:6]) or 'none this time'), okay, tanks[:3])
        hits = []
        lines = log.split('\n')
        for i, l in enumerate(lines):
            if 'Explosion: Twist Sky Meteor' in l:
                for k in range(i + 1, min(i + 7, len(lines))):
                    m = re.search(r'Blast: (.*?) is [0-9.]+ from a blast of 4\.0 [^\n]*: ([0-9.]+) in 100', lines[k])
                    if m and float(m.group(2)) > 0: hits.append((m.group(1), float(m.group(2))))
                    if 'Explosion:' in lines[k]: break
        print('     meteors that reached a tank: %d%s' % (len(hits), (' (' + ', '.join('%s %.0f in 100' % h for h in hits[:5]) + ')') if hits else ''))
        print('     (a blast of 4 that is a direct hit takes 25 of a tank: half of the 50 the mod\'s meteor did)')
    else:
        check('the round has no twist', count(r'twist 0 \(none\)') >= 1 and count(r'doomsday over this round') == 0)
        check('the land\'s events are the ones it has: nothing of the twist\'s fell',
              count(r'Event: Twist Sky') == 0 and count(r'Explosion: Twist Sky') == 0 and count(r'Lightning: Twist Sky') == 0)
        own = count(r'Event: (Meteor|Lightning)\n')
        check('the land\'s own events came (%d), and hurt nobody' % own, own >= 2 and
              all(h == '0.00' for h in re.findall(r'Explosion: Meteor size [0-9.]+ hurt ([0-9.]+)', log)) and
              count(r'Lightning: Lightning passes') == 0, own)

elif kind in ('reactive', 'plaindeaths'):
    common(log, gone=True)
    for name in SIX:
        n = count(r'AdminSimAction: %s set off at [^\n]*\(server\)' % re.escape(name))
        c = count(r'AdminSimAction: %s set off at [^\n]*\(client\)' % re.escape(name))
        check('%s was set off, on the game\'s side and on the phone\'s' % name, n == 1 and c == 1, (n, c))
    kills = re.findall(r'\[p:[^\]]*\] killed \[p:([^\]]*)\]', log)
    went = re.findall(r'Invoke: (Twist Death|WeaponDeathAnimation) sets off ([^\n]*?) at ', log)
    if kind == 'reactive':
        check('the round is a round of Reactive deaths', count(r'twist 19 \(Reactive deaths\)') >= 1)
        check('tanks were destroyed (%d), and those that went off as a weapon went off as one of the mod\'s list: %s' %
              (len(kills), ', '.join(w for _, w in went) or 'none'),
              len(kills) >= 3 and len(went) >= 1 and all(l == 'Twist Death' and w in DEATHS for l, w in went), went)
        check('none went off as in a round without the twist', all(l != 'WeaponDeathAnimation' for l, w in went))
        check('as many as were destroyed went off, or one fewer for each that went as the show without a weapon (%d destroyed, %d weapons)' %
              (len(kills), len(went)), len(kills) - 3 <= len(went) <= len(kills), (len(kills), len(went)))
    else:
        check('the round has no twist', count(r'twist 0 \(none\)') >= 1)
        check('tanks were destroyed (%d), and those that went off as a weapon went off as the game\'s own list has it: %s' %
              (len(kills), ', '.join(w for _, w in went) or 'none'),
              len(kills) >= 3 and len(went) >= 1 and all(l == 'WeaponDeathAnimation' and w in OWN_DEATHS for l, w in went), went)

elif kind == 'pair':
    other = open(sys.argv[3], encoding='utf-8', errors='replace').read()
    twist = int(sys.argv[4])
    common(log, 'host: ', gone=True)
    common(other, 'other phone: ', gone=True)
    name = {18: 'Doomsday', 19: 'Reactive deaths'}[twist]
    # (the phone that runs the game draws the twist and says so; the other one has it with the round's options)
    check('the round is a round of %s' % name, count(r'twist %d \(%s\)' % (twist, re.escape(name))) >= 1)
    if twist == 18:
        check('the other phone has the same sky', count(r'doomsday over this round: [^\n]*\(client\)', other) >= 1)
    # the same game on both phones: what the game's things did, line for line
    def sim(text):
        return re.findall(r'\[game\] ((?:Explosion: (?!WeaponMuzzle)|Event: |Lightning: |Invoke: |Burn: |Fall: |MobileGame: [^\n]* takes )[^\n]*)', text)
    h, j = sim(log), sim(other)
    # (the phone that leaves first stops writing first: the other may have a few lines more at the very end -
    # an event of the land after the scores, say.  Every line both have has to be the same.)
    both = min(len(h), len(j))
    tail = (h if len(h) > len(j) else j)[both:]
    where = ''
    if h[:both] != j[:both]:
        for i in range(both):
            if h[i] != j[i]:
                where = 'line %d - host: %s / other: %s' % (i + 1, h[i], j[i])
                break
    check('the two phones saw the same game: %d lines on the host, %d on the other, the same line for line%s' %
          (len(h), len(j), (' (the %d more at the end of the longer: %s)' % (len(tail), '; '.join(tail))) if tail else ''),
          h[:both] == j[:both] and both > 20 and len(tail) <= 5, where or (len(h), len(j)))
    kinds = {}
    for l in h: kinds[l.split(':')[0].split(' ')[0]] = kinds.get(l.split(':')[0].split(' ')[0], 0) + 1
    print('     of these: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(kinds.items())))
    kills = re.findall(r'\[p:[^\]]*\] killed \[p:([^\]]*)\]', log)
    check('the computer\'s two tanks were destroyed', 'Fred' in kills and 'Ted' in kills, kills)
    went = re.findall(r'Invoke: (Twist Death|WeaponDeathAnimation) sets off ([^\n]*?) at ', log)
    if twist == 19:
        check('what went off as a weapon went off as one of the mod\'s list, on both phones: %s' % (', '.join(w for _, w in went) or 'none (the show without a weapon, both times)'),
              all(l == 'Twist Death' and w in DEATHS for l, w in went) and
              went == re.findall(r'Invoke: (Twist Death|WeaponDeathAnimation) sets off ([^\n]*?) at ', other), went)
    else:
        ev = count(r'Event: Twist Sky (Meteor|Bolt)'), count(r'Event: Twist Sky (Meteor|Bolt)', other)
        check('meteors and lightning came on both phones: %d events on the host, %d on the other' % ev, ev[0] >= 6 and ev[0] == ev[1], ev)
    check('the round was played to its end on both: the host is offered another game, the other phone can leave',
          'Play again' in log and "'Leave'" in other)

elif kind == 'onegame':
    common(log, gone=True)

else:
    sys.exit('unknown kind ' + kind)
print('%d bad' % bad)
sys.exit(1 if bad else 0)
