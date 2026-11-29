#!/usr/bin/env python3
"""about25.py <kind> <log> [...] -- what version 25's tests have to leave in their logs.
kinds:
  lines <log> wide|narrow [nogame]
                              headless_about25.txt: the small print under "Mode" and under "Twists", on the Play
                              screen and on the host's page - how each was set (wide: a screen on its side, one
                              line each; narrow: an upright one, "Mode" may take two, a sentence to a line) - and
                              the game the script then starts is the one the rows said (Easy, twists).
                              nogame: headless_about25_low.txt, which starts none
  continue <log>              this version on a home left by version 24 with a game saved in it
                              (headless_continue_b.txt after version 24's binary ran headless_continue_a.txt, or
                              mock_continue25.txt): the game is offered ("Continue"), taken up and played on
  mixed <host's log> <other log>
                              a game between a phone with version 24 and one with version 25, either way round:
                              neither is turned away (that both have the same game line for line is
                              items24.py pair's to say)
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

MODE = 'Standard: giant tanks, an aim hoop. Easy: smaller tanks, an aim line.'
TWISTS = 'A random event changes the rules each round.'
# (the undefined-behaviour checks find a handful of old things in the game's own code in every run of the
# checking build: they were there before the port, and are not counted - see items15.py)
OLD = ('RandomGenerator.cpp:87', 'NetBuffer.cpp:199', 'HeightMapModifier.cpp:52', 'HeightMapModifier.cpp:53',
       'LUAScriptHook.hpp:32', 'NetServerTCP3.cpp:391')

def common(text, name=''):
    check('%sthe script ran to its end' % name, 'RESULT: OK' in text, re.findall(r'RESULT[^\n]*', text)[-1:] or 'no result')
    refused = re.findall(r'[^\n]*(?:NOT set|did not appear|did not go away)[^\n]*', text)
    check('%snothing the script wanted was refused or missing' % name, not refused, refused[:3])
    found = [l for l in re.findall(r'[^\n]*runtime error:[^\n]*', text) if not any(o in l for o in OLD)]
    check('%sno line of the undefined-behaviour checks but the old ones' % name, not found, [f[-150:] for f in found[:3]])
    check('%sno address sanitizer, crash or library check line' % name,
          count(r'AddressSanitizer|Segmentation|terminate called|Assert|Error: attempt|_GLIBCXX_DEBUG', text) == 0)
    missing = [l for l in re.findall(r'[^\n]*(?:[Ff]ailed to (?:load|find|open)|does not exist|Cannot find)[^\n]*', text)
               if 'TankAI - failed to find a shot' not in l]
    check('%snothing that could not be loaded' % name, not missing, missing[:3])

if kind == 'lines':
    shape = sys.argv[3]
    common(log)
    # (Two words of the row "Their skill" do not fit their boxes on an upright phone with "Size of everything"
    # at its largest - five boxes in 461 units: "Targets" and "Normal" are drawn cut short there.  That is old:
    # version 24's binary says the same of the same screen.  Named here, and not counted against this version.)
    OLDCUT = ('[ui] the label "Targets" is cut short: 78 wide, 68 to draw it in',
              '[ui] the label "Normal" is cut short: 73 wide, 68 to draw it in')
    cut = re.findall(r'\[ui\] the label[^\n]*', log)
    new = [c for c in cut if c not in OLDCUT]
    check('no word of a button is cut short%s' % (' (but the two that version 24 cuts short on this screen too: %s)' %
          ', '.join(re.findall(r'"([^"]*)"', ' '.join(c for c in cut if c in OLDCUT))) if len(cut) > len(new) else ''),
          not new, new[:3])
    # "[ui] small print of Mode: 2 lines, the widest 301 of 544: Standard: giant tanks, an aim hoop. | Easy: ..."
    sets = re.findall(r'\[ui\] small print of (\w+): (\d+) lines?, the widest (\d+) of (\d+): ([^\n]*)', log)
    for name, sentence in (('Mode', MODE), ('Twists', TWISTS)):
        mine = [s for s in sets if s[0] == name]
        rooms = sorted(set(int(s[3]) for s in mine))
        # (the Play screen is a card, the host's page a whole window: two rooms on a wide screen; on an upright
        # one the two may come to the same room - then the log has the one line for both, and the anchors that
        # the script waited for on each page are what says the print was on both)
        check('%s: its small print was set (in %s room%s: %s)' % (name, len(rooms), '' if len(rooms) == 1 else 's',
              ', '.join(str(r) for r in rooms)), len(rooms) >= 1 and (shape == 'narrow' or len(rooms) >= 2), mine)
        for _, n, widest, room, words in mine:
            n, widest, room = int(n), int(widest), int(room)
            parts = words.split(' | ')
            check('%s in %d: the words are the sentence that was chosen' % (name, room), ' '.join(parts) == sentence, words)
            check('%s in %d: %d line%s, the widest %d - none wider than its room' % (name, room, n, '' if n == 1 else 's', widest),
                  n == len(parts) and widest <= room)
            if shape == 'wide':
                check('%s in %d: one line on a wide screen' % (name, room), n == 1, n)
            elif name == 'Twists':
                check('%s in %d: one line on an upright screen too' % (name, room), n == 1, n)
            else:
                check('%s in %d: one line, or two that end where the sentences do' % (name, room),
                      n == 1 or (n == 2 and parts[0].endswith('.') and parts[1].startswith('Easy')), words)
    if len(sys.argv) > 4 and sys.argv[4] == 'nogame':
        check('no game was started', count(r'MobileGame: starting') == 0)
    else:
        # the game that was started from the rows as they were left: Easy, with twists
        check('the game is an Easy one (tanks of 150%)', count(r'tank size 150') >= 1)
        twist = re.findall(r'HouseRules: round 1 twist (\d+) \(([^)]*)\)', log)
        check('its first round has a twist (%s)' % (twist[-1][1] if twist else 'none'), bool(twist) and twist[-1][0] != '0', twist)

elif kind == 'continue':
    # (the second of two logs: the first is version 24's binary, which played a game into its second round and
    # was closed - tests/headless_continue_a.txt; this one is version 25's on the same home -
    # tests/headless_continue_b.txt, or tests/mock_continue25.txt on the mocked Android)
    common(log)
    check('the game that version 24 saved is offered: "Continue" is on the menu', count(r"'Continue' at ") >= 1)
    no = re.findall(r'[^\n]*(?:Cannot load a saved game|Failed to read version|Failed to read saved game)[^\n]*', log)
    check('nothing says the saved game cannot be read', not no, no[:2])
    # (the mocked Android's log calls the places it taps "[mock] ... 'FIRE' at", the headless one "[headless] ...")
    fired = count(r"'FIRE' at ")
    went = re.findall(r'MobileGame: saved round (\d+)', log)
    check('the game went on from there: FIRE was there to tap %d time%s%s' % (fired, '' if fired == 1 else 's',
          (', and round %s was saved in its turn' % ', '.join(went)) if went else ''), fired >= 1, fired)

elif kind == 'mixed':
    # (two phones of different versions in one game: what the game did on both is compared by
    # tests/tools/items24.py pair - the same lines on both.  Here: they were let in.)
    other = open(sys.argv[3], encoding='utf-8', errors='replace').read()
    turned = re.findall(r'[^\n]*(?:different versions of the game|out of date|[Vv]ersion mismatch|wrong version)[^\n]*', log + other)
    check('neither phone was turned away for its version', not turned, turned[:2])
    check('the phone that joined is in the game (its script got as far as a turn)', count(r"'FIRE' at ", other) >= 1)

else:
    print('unknown kind', kind); sys.exit(2)

print('RESULT: %s' % ('OK' if not bad else '%d BAD' % bad))
sys.exit(1 if bad else 0)
