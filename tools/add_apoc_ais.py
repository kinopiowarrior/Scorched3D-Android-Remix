#!/usr/bin/env python3
# Adds the easier computer players (the classic game's Moron, Shooter,
# Tosser and Chooser, with weapons of the Apocalypse mod) to the mod's
# tankais.xml / tankaiweaponsets.xml.  Works on bytes: the files keep
# their CRLF line endings.  Usage: add_apoc_ais.py <globalmods dir>
import re, sys

base = sys.argv[1]
none_ais = open(base + '/none/data/tankais.xml', 'rb').read()
apoc_path = base + '/apoc/data/tankais.xml'
apoc_ais = open(apoc_path, 'rb').read()
sets_path = base + '/apoc/data/tankaiweaponsets.xml'
apoc_sets = open(sets_path, 'rb').read()

MARK = b'Scorched3D for Android'
if MARK in apoc_ais or MARK in apoc_sets:
    sys.exit('already added')

def block(name):
    m = re.search(rb'\t<ai>\r\n\t\t<name>' + name + rb'</name>.*?\r\n\t</ai>\r\n', none_ais, re.S)
    assert m, name
    return m.group(0)

def sets(*names):
    return b''.join(b'\t\t\t<weaponset>' + n + b'</weaponset>\r\n' for n in names)

out = []
for name, weapon_sets in (
        (b'Chooser', sets(b'WeaponSetNukes', b'WeaponSetFire', b'WeaponSetChem', b'WeaponSetShock')),
        (b'Tosser', sets(b'WeaponSetBasic', b'WeaponSetFire', b'WeaponSetShock')),
        (b'Shooter', sets(b'WeaponSetBasic')),
        (b'Moron', sets(b'WeaponSetMinimal'))):
    b = block(name)
    # (the mod's own "Random" player stays one of the mod's own kinds)
    b, n = re.subn(rb'<availableforrandom>true</availableforrandom>', b'<availableforrandom>false</availableforrandom>', b)
    assert n == 1, name
    b, n = re.subn(rb'\t\t\t<weaponset>\w+</weaponset>\r\n', weapon_sets.replace(b'\\', b'\\\\'), b)
    assert n == 1, name
    out.append(b)

comment = (b'\t<!-- ' + MARK + b': easier computer players for the phone menu\'s\r\n'
           b'\t     "Easy" and "Normal" (the mod\'s own are all as sharp as a Cyborg).\r\n'
           b'\t     They aim like the classic game\'s players of these names and use\r\n'
           b'\t     the mod\'s weapons. -->\r\n')
anchor = b'\t<!--\r\n\t\r\n\t<ai>\r\n\t\t<name>Shark</name>'
assert apoc_ais.count(anchor) == 1
apoc_ais = apoc_ais.replace(anchor, comment + b'\r\n'.join(out) + b'\r\n' + anchor)
open(apoc_path, 'wb').write(apoc_ais)

def weapon(name, buymin, buymax, moneymin, moneymax, kind):
    return (b'\t\t\t<weapon>\r\n'
            b'\t\t\t\t<name>%s</name>\r\n'
            b'\t\t\t\t<buymin>%d</buymin>\r\n'
            b'\t\t\t\t<buymax>%d</buymax>\r\n'
            b'\t\t\t\t<moneymin>%d</moneymin>\r\n'
            b'\t\t\t\t<moneymax>%d</moneymax>\r\n'
            b'\t\t\t\t<prioritybuy>1</prioritybuy>\r\n'
            b'\t\t\t\t<priorityuse>1</priorityuse>\r\n'
            b'\t\t\t\t<type>%s</type>\r\n'
            b'\t\t\t</weapon>\r\n') % (name, buymin, buymax, moneymin, moneymax, kind)

def weapon_set(name, weapons):
    return (b'\t<weaponset>\r\n\t\t<name>' + name + b'</name>\r\n\t\t<set>\r\n' + b''.join(weapons) +
            b'\t\t</set>\r\n\t</weaponset>\r\n')

added = (b'\t<!-- ' + MARK + b': for the easier computer players (see tankais.xml) -->\r\n' +
         weapon_set(b'WeaponSetBasic', [
             weapon(b'Baby Missile', 1, 4, 0, 0, b'explosionsmall'),
             weapon(b'Missile', 1, 2, 8000, 0, b'explosionsmall'),
             weapon(b'Baby Nuke', 1, 2, 15000, 0, b'explosionlarge'),
         ]) +
         weapon_set(b'WeaponSetMinimal', [
             weapon(b'Baby Missile', 1, 4, 0, 0, b'explosionsmall'),
         ]))
end = b'</weaponsets>'
assert apoc_sets.count(end) == 1
apoc_sets = apoc_sets.replace(end, added + end)
open(sets_path, 'wb').write(apoc_sets)
print('added')
