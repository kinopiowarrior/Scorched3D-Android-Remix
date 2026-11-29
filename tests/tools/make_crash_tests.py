#!/usr/bin/env python3
"""make_crash_tests.py <tests directory> <game/data/globalmods directory> [Easy]

Writes the tests that go with the "looks" tests (make_looks_tests.py: every weapon a practice tank has, fired
once) to make the round of every weapon of the game complete - for runs on the checking build (address
sanitizer, the array check of gl4es):

  headless_crash_movers.txt
      what the looks tests leave out because it moves the player's own tank: the teleports and the Blink
      Device are fired, Fuel and its kin are sent somewhere with a tap on the land.

  headless_crash_hidden_a.txt ...
      every accessory of the game's data that is a weapon and that nobody can buy or fire - what a building
      does when it goes down, what an event drops, the parts other weapons are made of, the phone game's
      twists' own - set off one after another beside the target furthest off ("option TestInvoke <name>").
      The list is read from the game's accessories.xml; it is everything that is a weapon and is not in
      make_looks_tests.py's list.

(Up to version 23 of the port the same tests were written for the Apocalypse mod's game, which the app no
longer has.)

The tests play as the set-up screen stands when the game is new: Standard mode, giant tanks.  With "Easy" as
third argument the same tests are written for the other mode ("Mode: Easy" on the set-up screen: big tanks and
the aim line) - give another directory for those: they have the same names.
"""
import os, re, sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_looks_tests as looks

where, mods = sys.argv[1], sys.argv[2]
easy = len(sys.argv) > 3 and sys.argv[3] == 'Easy'
PER_TEST = 24


def weapons(mod):
    """every accessory whose action is a weapon, in the file's order"""
    root = ET.fromstring(open(os.path.join(mods, mod, 'data/accessories.xml'), 'rb').read())
    out = []
    for a in root.findall('accessory'):
        action = a.find('accessoryaction')
        if action is not None and action.get('type', '').startswith('Weapon'):
            out.append(a.findtext('name').strip())
    return out


def start(mod):
    out = ['60 waita Play', '+5 tapa Play', '+20 waita Start game', '+5 tapa Targets', '+5 tapa 7']
    if easy:
        out.append('+5 tapa Mode:Easy')
    out += ['+5 tapa Start game', '+30 waita FIRE']
    return out


def movers(path, mod, fired, tapped, last):
    out = ['# Every weapon, %s game: the ones that move the player\'s own tank (the looks tests leave them out).' % mod,
           '# Fired: %s.  Sent somewhere with a tap on the land: %s.%s' % (', '.join(fired), ', '.join(tapped),
                                                                          ('  Last: %s.' % last) if last else ''),
           '# Run with S3D_TEST_WIND=0 S3D_TEST_BLASTLOG=1: the log then has "Shot: Player fires <name>" for each of',
           '# them, "Movement: Player sets off at ... for ..." and "... stops at ..." for each that is sent somewhere',
           '# with a tap, and the gun\'s own little blast ("Explosion: WeaponMuzzle ... at") says where the tank',
           '# stands - it has to be somewhere else after each of these.',
           '# Written by tests/tools/make_crash_tests.py.']
    out += start(mod)

    def marker():
        # (a Baby Missile at the nearest target: its muzzle blast says where the tank is now)
        return ['+10 option TestWeapon Baby Missile', '+5 option TestAim 1', '+5 tapa FIRE', '+5 gonea FIRE',
                '+40 waita TurnOrScore', '+30 waita FIRE']
    out += marker()
    for name in fired:
        out += ['+10 option TestWeapon %s' % name, '+5 option TestAim far 12', '+5 tapa FIRE', '+5 gonea FIRE',
                '+40 waita TurnOrScore', '+30 waita FIRE', '+10 shot %s' % re.sub(r'[^a-z]', '', name.lower())]
        out += marker()
    for name in tapped:
        # (the land a little in front of the tank, in the middle of the aiming view)
        out += ['+10 option TestWeapon %s' % name, '+10 waita LandAhead', '+5 tapa LandAhead', '+40 waita TurnOrScore',
                '+30 waita FIRE', '+10 shot %s' % re.sub(r'[^a-z]', '', name.lower())]
        out += marker()
    if last:
        out += ['+10 option TestWeapon %s' % last, '+5 tapa FIRE', '+5 gonea FIRE', '+40 waita TurnOrScore',
                '+60 shot %s' % re.sub(r'[^a-z]', '', last.lower())]
    out += ['+10 quit']
    open(path, 'w').write('\n'.join(out) + '\n')


def hidden(path, mod, part, parts, names):
    out = ['# Every weapon, %s game, the hidden ones, part %d of %d: accessories of the game\'s data that are weapons' % (mod, part, parts),
           '# and that nobody can buy or fire, set off one after another beside the target furthest off',
           '# ("option TestInvoke <name>": as if the player had set them off).  The log has "AdminSimAction: <name> set',
           '# off at ..." twice for each - the game\'s own side and the phone\'s.  Written by tests/tools/make_crash_tests.py.',
           '#   ' + ', '.join(names)]
    out += start(mod)
    for name in names:
        # (a round that was ended by what went before: on with the next)
        out += ['+5 trya Next round', '+5 waita FIRE', '+5 option TestInvoke %s' % name, '+110 trya Next round']
    out += ['+60 shot end', '+10 quit']
    open(path, 'w').write('\n'.join(out) + '\n')


for mod, data, text, stem in (('Classic', 'none', looks.CLASSIC, 'headless_crash'),):
    practice = looks.names(text)
    all_weapons = weapons(data)
    missing = [n for n in practice if n not in all_weapons]
    assert not missing, 'in the looks tests\' list but not weapons of the data: %s' % missing
    not_fired = [n for n in looks.NOT_FIRED if n in practice]
    tapped = [n for n in not_fired if n in ('Fuel', 'Rocket Fuel', 'Nitro', 'Transporter')]
    last = 'Self Destruct' if 'Self Destruct' in not_fired else ''
    fired = [n for n in not_fired if n not in tapped and n != last]
    movers('%s/%s_movers.txt' % (where, stem), mod, fired, tapped, last)
    rest = [n for n in all_weapons if n not in practice]
    parts = (len(rest) + PER_TEST - 1) // PER_TEST
    size = (len(rest) + parts - 1) // parts
    for p in range(parts):
        hidden('%s/%s_hidden_%s.txt' % (where, stem, 'abcdefghijklmnop'[p]), mod, p + 1, parts, rest[p * size:(p + 1) * size])
    print('%s: movers %d fired, %d tapped%s; hidden %d in %d tests of up to %d' % (
        mod, len(fired), len(tapped), ', 1 last' if last else '', len(rest), parts, size))
