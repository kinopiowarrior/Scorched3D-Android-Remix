#!/usr/bin/env python3
"""make_looks_tests.py <tests directory>

Writes the tests that fire every weapon once in target practice, for their looks (models, trails, blasts):
headless_looks_a..c.txt.  (Up to version 23 of the port there was a second set, for the Apocalypse mod's game,
which the app no longer has.)  The list is
what a practice tank has ("option TestWeaponNumber 999" prints it; each of these tests ends with that line,
and scripts-v14/items14.py compares it with what was fired), less the things that move the player's own tank.

A practice round is over after 25 turns and a game after three rounds, so no test fires more than 22: a round
that ends early costs nothing.  Shots are aimed at the target furthest off ("option TestAim far"): what digs
its way to the tanks near its blast (the Diggers and Sandhogs go for any tank within 75, the one that fired
them too) then leaves the player's tank alone - a tank in a pit fires duds - and the big blasts are far away.
"""
import sys

CLASSIC = """Air Strike, Baby Digger, Baby Missile, Baby Nuke, Baby Roller, Baby Sandhog, Big Shove, Bounty, Bowling Ball,
Chain Lightning, Death's Head, Digger, Dirt Ball, Dirt Charge, Dirt Clod, EMP Grenade, Fireworks, Freeze Bomb, Fuel,
Funky Bomb, Heavy Digger, Heavy Laser, Heavy Roller, Heavy Sandhog, Hornet Nest, Hot Napalm, Hvy Riot Bomb, Laser,
Leap Frog, Lucky Dip, MIRV, Magnet, Missile, Napalm, Nuke, Pillar, Popcorn, Powder Kegs, Repair Kit, Riot Blast,
Riot Bomb, Riot Charge, Rocket Fuel, Roller, Sandhog, Sat. Strike, Shotgun, Sinkhole, Skipper, Smoke Tracer, Snowball,
Spread MIRV, Supply Flare, Swapper, Teleport, Teleport Position, Thunder Cloud, Time Bomb, Ton Of Dirt, Tornado, Tracer,
Volcano, Wall Of Dirt, Weather Rocket, Wind-up Mouse"""

# (these move or end the player's own tank: not for a test that wants to stay where it is)
NOT_FIRED = ('Fuel', 'Rocket Fuel', 'Nitro', 'Teleport', 'Teleport Position', 'Teleporter', 'Transporter',
             'Blink Device', 'Self Destruct')
# (a picture at the moment of the blast)
PICTURES = {'Nuke': 'nuke', 'Funky Bomb': 'funky', "Death's Head": 'deathshead',
            'Popcorn': 'popcorn', 'Fatman': 'fatman', 'The Travolta': 'travolta', 'Acid Rain': 'acidrain',
            'Tsar Bomba': 'tsar', 'Volcano': 'volcano', 'Bunny Bomb': 'bunny',
            'Frag Grenade': 'frag', 'Mega Meteor': 'megameteor'}
# (... or so many frames after the shot: what burns has no blast to wait for)
TIMED = {'Napalm': ('napalm', 100), 'Flame Thrower': ('flames', 40), 'Hornet Swarm': ('hornets', 70)}
PER_TEST = 22


def names(text):
    return [n.strip() for n in text.replace('\n', ' ').split(',') if n.strip()]


def write(path, mod, part, parts, fired):
    out = []
    out.append('# Looks, %s game, part %d of %d: these weapons fired once each in target practice (run with' % (mod, part, parts))
    out.append('# S3D_TEST_WIND=0) - the game has to load every model and texture set that their data names, and draw')
    out.append('# them: smoke in their colours, blasts in their colours, rings over the land from the big ones.  A few')
    out.append('# pictures are taken at the moment of a blast ("Boom").  Written by tests/tools/make_looks_tests.py.')
    out.append('#   ' + ', '.join(fired))
    out.append('60 waita Play')
    out.append('+5 tapa Play')
    out.append('+20 waita Start game')
    out.append('+5 tapa Targets')
    out.append('+5 tapa 7')
    out.append('+5 tapa Start game')
    for name in fired:
        out.append('+30 waita FIRE')
        out.append('+10 option TestWeapon %s' % name)
        out.append('+5 option TestAim far')
        out.append('+5 tapa FIRE')
        out.append('+5 gonea FIRE')
        if name in PICTURES:
            out.append('+2 waita Boom')
            out.append('+2 shot %s' % PICTURES[name])
        if name in TIMED:
            out.append('+%d shot %s' % (TIMED[name][1], TIMED[name][0]))
        out.append('+40 waita TurnOrScore')
    out.append('+30 waita FIRE')
    out.append('+10 option TestWeaponNumber 999')
    out.append('+10 shot end')
    out.append('+10 quit')
    open(path, 'w').write('\n'.join(out) + '\n')


def main():
    where = sys.argv[1]
    for mod, text, stem in (('Classic', CLASSIC, 'headless_looks'),):
        fired = [n for n in names(text) if n not in NOT_FIRED]
        parts = (len(fired) + PER_TEST - 1) // PER_TEST
        size = (len(fired) + parts - 1) // parts
        for p in range(parts):
            write('%s/%s_%s.txt' % (where, stem, 'abcdefgh'[p]), mod, p + 1, parts, fired[p * size:(p + 1) * size])
        print('%s: %d weapons in %d tests of up to %d' % (mod, len(fired), parts, size))


if __name__ == '__main__':
    main()
