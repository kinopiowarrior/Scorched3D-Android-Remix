#!/usr/bin/env python3
"""items26.py <kind> <log> [...] -- what version 26's tests have to leave in their logs.
kinds:
  aishield <log> [before]   headless_ai_shield26.txt: three hard computer players, every tank behind a Heavy
                            Shield - they call lobs at a shield close and fire what beats a shield.  "before":
                            the same script run by version 25's binary, where they must not (the fault as it was)
  land <log> <name>         headless_land_round26.txt: a round of practice on that land (S3D_TEST_LANDSCAPE)
  toybox <log>              headless_toybox26.txt: a Toy Box land chosen from the list and played
  tourend <log>             headless_tourend26.txt: the campaign's last stop won for the first time
  pacecaps <log>            mock_pacing_caps26.txt: Battery Saver lowers the frame rate, a hot phone does not
  paceidle <log>            mock_pacing_idle26.txt: no idle rate
"""
import re, sys
kind, path = sys.argv[1], sys.argv[2]
log = open(path, encoding='utf-8', errors='replace').read()
bad = 0
def check(what, ok, detail=''):
    global bad
    if not ok: bad += 1
    print('%s %s%s' % ('ok  ' if ok else 'BAD ', what, (' - ' + str(detail)) if detail != '' and not ok else ''))
def count(pat): return len(re.findall(pat, log))
# (old things of the game's own code that the undefined-behaviour checks name in every run of the checking build)
OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'HeightMapModifier.cpp:52', 'HeightMapModifier.cpp:53',
       'LUAScriptHook.hpp:32', 'NetServerTCP3.cpp:391')

def common(until=None):
    """(until: what is refused after this line of the log is not counted - the script's spare turns after a
    round that was over sooner than it allowed for)"""
    check('the script ran to its end', 'RESULT: OK' in log, re.findall(r'RESULT[^\n]*', log)[-1:] or 'no result')
    part = log[:log.index(until)] if until and until in log else log
    refused = re.findall(r'[^\n]*(?:NOT set|did not appear|did not go away)[^\n]*', part)
    check('nothing the script wanted was refused or missing', not refused, refused[:3])
    found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', log) if not any(o in l for o in OLD)]
    check('no line of the undefined-behaviour checks but the old ones', not found, [f[-150:] for f in found[:3]])
    check('no address sanitizer, crash or library check line',
          count(r'AddressSanitizer|Segmentation|terminate called|Assert|Error: attempt|_GLIBCXX_DEBUG') == 0)
    missing = [l for l in re.findall(r'[^\n]*(?:[Ff]ailed to (?:load|find|open)|does not exist|Cannot find)[^\n]*', log)
               if 'TankAI - failed to find a shot' not in l]
    check('nothing that could not be loaded', not missing, missing[:3])

if kind == 'aishield':
    before = len(sys.argv) > 3 and sys.argv[3] == 'before'
    # (the script marks time for fourteen turns; the player's tank does not always last that long)
    common(until='killed [p:Player]')
    SMALL = ('Baby Missile', 'Missile')
    buys = re.findall(r'TankAI - (\w+) buys: ([^\n(]*)', log)
    shielded = sorted(set(who for who, what in buys if 'Heavy Shield' in what))
    check('the computer players bought Heavy Shields (%s)' % (', '.join(shielded) or 'none'), len(shielded) >= 2, buys)
    check('the player bought one too', count(r'option TestBuy Heavy Shield: set') == 1)
    close, far = count(r'TankAI - close distance to target'), count(r'TankAI - far distance to target')
    shots = re.findall(r'Shot: (\w+) fires ([^\n]*?) \(has', log)
    theirs = [w for p, w in shots if p != 'Player']
    big = [w for w in theirs if w not in SMALL]
    print('     lobs called close: %d, far: %d' % (close, far))
    print('     the computer players fired: %s' % (', '.join('%s %d' % (w, theirs.count(w)) for w in sorted(set(theirs))) or 'nothing'))
    print('     %s' % ('; '.join(re.findall(r'\[p:\w+\] killed \[p:\w+\] with an? \[w:[^\]]+\]', log)) or 'nobody destroyed'))
    if before:
        check('BEFORE (version 25): hardly a lob at a shield is called close (%d of %d)' % (close, close + far), close * 5 <= close + far)
        check('BEFORE (version 25): what they fire is nearly all the small weapon (%d of %d shots something else)' % (len(big), len(theirs)),
              len(big) * 4 <= len(theirs))
    else:
        check('lobs at a shield are called close (%d close, %d far)' % (close, far), close >= 5 and close >= far)
        # (as long as they have it: a shop sells one or two of each, and when those are gone the small weapon is
        # what is left)
        check('they fire what beats a shield while they have it, not the small weapon alone (%d of %d shots)' % (len(big), len(theirs)),
              len(big) >= 4, sorted(set(theirs)))

elif kind == 'land':
    name = sys.argv[3]
    common()
    seen = re.findall(r'Landscape: ([^\n(]*?) \(([^)\n]*)', log)
    check('the round is on %s (%s)' % (name, seen[-1][1] if seen else 'no land'), bool(seen) and seen[-1][0].strip() == name, seen[-1:])
    merges = count(r'land merge: ')
    check('the land was drawn from its lists and every one checked (%d checks, none different)' % merges,
          merges > 0 and count(r'ERROR: land merge') == 0)
    check('a Missile was fired and came down', count(r'Explosion: Missile ') >= 1)

elif kind == 'toybox':
    common()
    check('the game is one round on the land that was picked from the list',
          count(r'MobileGame: starting Classic: 1 round, land maya pyramid') == 1, re.findall(r'MobileGame: starting[^\n]*', log))
    check('the round is on it', count(r'Landscape: maya pyramid \(') >= 1, re.findall(r'Landscape: [^\n]*', log)[-1:])
    check('the list was rolled to three of the mod\'s lands', all(count(r"'land:%s' at " % n) >= 1 for n in ('sunken', 'maya pyramid', 'swamp')))

elif kind == 'tourend':
    common(until='MobileCampaign: stop 18 won')
    won = re.findall(r'MobileCampaign: stop (\d+) won[^\n]*', log)
    check('the last stop was won (%s)' % (won[-1] if won else 'none'), bool(won) and won[-1] == '18', re.findall(r'MobileCampaign: [^\n]*', log)[-3:])
    check('the card that says so came up', count(r"'CampaignWon' at ") >= 1)

elif kind == 'pacecaps':
    check('the script ran to its end without an error', 'RESULT: OK (0 error' in log, re.findall(r'RESULT[^\n]*', log)[-1:])
    lim = re.findall(r'frame rate limited to (\d+): ([^\n]*)', log)
    check('Battery Saver holds the rate to 30', ('30', 'Battery Saver') in lim, lim)
    check('Android\'s battery mode for the game holds it to 30', ('30', 'battery game mode') in lim, lim)
    check('nothing else does: no word of a warm or a hot device', not [l for l in lim if 'warm' in l[1] or 'hot' in l[1]], lim)
    check('the limit goes when its reason does (%d times)' % count(r'frame rate no longer limited'), count(r'frame rate no longer limited') == 2)

elif kind == 'paceidle':
    check('the script ran to its end without an error', 'RESULT: OK (0 error' in log, re.findall(r'RESULT[^\n]*', log)[-1:])
    quiet = re.findall(r'\[pacing\] quiet: [^\n]*the rate stays (\d+)', log)
    print('     "quiet" lines: %s' % (', '.join(quiet) or 'none (S3D_PACING_DEBUG not set)'))

else:
    print('unknown kind', kind); sys.exit(2)

print('RESULT: %s' % ('OK' if not bad else '%d BAD' % bad))
sys.exit(1 if bad else 0)
