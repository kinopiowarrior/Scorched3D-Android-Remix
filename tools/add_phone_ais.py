#!/usr/bin/env python3
# Adds two computer players for the phone game's rules to the classic
# game's tankais.xml / tankaiweaponsets.xml:
#
#   Gunner  aims like the classic Shooter, buys Missiles at most
#   Lobber  aims like the classic Tosser, buys up to Baby Nukes
#
# The classic Shooter and Tosser buy Nukes as soon as they can pay for
# them.  With the original rules that made no difference - every weapon
# killed with a direct hit - but with graded damage the Nuke is the one
# weapon that still does, and the easy players would be the ones to have
# it.  The stock players stay as they are (games by the original rules use
# them).  Works on bytes: the files keep their CRLF line endings.
# Usage: add_phone_ais.py <globalmods dir>
import re, sys

base = sys.argv[1]
ais_path = base + '/none/data/tankais.xml'
sets_path = base + '/none/data/tankaiweaponsets.xml'
ais = open(ais_path, 'rb').read()
sets = open(sets_path, 'rb').read()

MARK = b'Scorched3D for Android'
if MARK in ais or MARK in sets:
    sys.exit('already added')

def block(name):
    m = re.search(rb'\t<ai>\r\n\t\t<name>' + name + rb'</name>.*?\r\n\t</ai>\r\n', ais, re.S)
    assert m, name
    return m.group(0)

def clone(old, new, description, weaponset):
    b = block(old)
    b = b.replace(b'<name>' + old + b'</name>', b'<name>' + new + b'</name>', 1)
    b, n = re.subn(rb'<description>.*?</description>', b'<description>' + description + b'</description>', b, count=1, flags=re.S)
    assert n == 1
    b, n = re.subn(rb'<availableforrandom>true</availableforrandom>', b'<availableforrandom>false</availableforrandom>', b)
    assert n == 1
    b, n = re.subn(rb'<weaponset>[A-Za-z]+</weaponset>', b'<weaponset>' + weaponset + b'</weaponset>', b)
    assert n == 1
    return b

new_ais = (b'\t<!-- Scorched3D for Android: computer players for the phone game\'s rules\r\n'
           b'\t     (graded damage).  They aim like the Shooter and the Tosser above and\r\n'
           b'\t     differ in what they buy: no Nukes - see tankaiweaponsets.xml. -->\r\n' +
           clone(b'Shooter', b'Gunner', b'A poor computer controlled player with small weapons.', b'WeaponSetSmall') +
           clone(b'Tosser', b'Lobber', b'An average computer controlled player with medium weapons.', b'WeaponSetMedium'))
end = ais.rfind(b'</ais>')
assert end > 0
ais = ais[:end] + new_ais + ais[end:]

def weapon(name, moneymin, moneymax, kind, buymax=4):
    return ('\t\t\t<weapon>\r\n'
            '\t\t\t\t<name>%s</name>\r\n'
            '\t\t\t\t<buymin>1</buymin>\r\n'
            '\t\t\t\t<buymax>%d</buymax>\r\n'
            '\t\t\t\t<moneymin>%d</moneymin>\r\n'
            '\t\t\t\t<moneymax>%d</moneymax>\r\n'
            '\t\t\t\t<prioritybuy>1</prioritybuy>\r\n'
            '\t\t\t\t<priorityuse>1</priorityuse>\r\n'
            '\t\t\t\t<type>%s</type>\r\n'
            '\t\t\t</weapon>\r\n' % (name, buymax, moneymin, moneymax, kind)).encode('latin-1')

def weaponset(name, weapons):
    return (b'\t<weaponset>\r\n\t\t<name>' + name + b'</name>\r\n\t\t<set>\r\n' + b''.join(weapons) +
            b'\t\t</set>\r\n\t</weaponset>\r\n')

new_sets = (b'\t<!-- Scorched3D for Android: what the Gunner and the Lobber buy (tankais.xml) -->\r\n' +
            weaponset(b'WeaponSetSmall', [
                weapon('Baby Missile', 0, 0, 'explosionsmall'),
                weapon('Missile', 3000, 0, 'explosionlarge', 3),
            ]) +
            weaponset(b'WeaponSetMedium', [
                weapon('Baby Missile', 0, 0, 'explosionsmall'),
                weapon('Missile', 3000, 9000, 'explosionlarge', 3),
                weapon('Baby Nuke', 9000, 0, 'explosionlarge', 2),
                weapon('Baby Roller', 7000, 14000, 'roller', 2),
                weapon('Parachute', 13000, 0, 'parachute', 1),
            ]))
end = sets.rfind(b'</weaponsets>')
assert end > 0
sets = sets[:end] + new_sets + sets[end:]

open(ais_path, 'wb').write(ais)
open(sets_path, 'wb').write(sets)
print('added Gunner and Lobber')
