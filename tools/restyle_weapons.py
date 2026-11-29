#!/usr/bin/env python3
# Gives every weapon of the phone game something of its own to look at:
# a model where there was a plain black shape or none, a trail of smoke in
# its colour, a blast in its colour.  Version 14.
#
# Works on the games' accessories.xml (the classic game's and the
# Apocalypse mod's): for each weapon named in the tables below, the
# settings are put into its elements - the shell that is fired, the
# shells it lets go, its blasts.  What is set already is replaced, so
# running this twice changes nothing more.  Only how things look is
# touched: models, scales of models, trails, textures and colours of
# blasts.  The file keeps its line endings.
#
# The new settings <smokecolor>, <explosioncolor> and <shockwave> are the
# phone game's own (common/weapons/WeaponProjectile.cpp,
# common/actions/ExplosionParams.cpp).
# Usage: restyle_weapons.py <globalmods dir>
import re, sys
import xml.dom.minidom as minidom

base = sys.argv[1]

# ---------------------------------------------------------------------------
# settings

def phone(name, file=None):
    return ('MilkShape', 'data/accessories/phone/%s/%s.txt' % (name, file or name))

def own(path):
    return ('MilkShape', 'data/accessories/' + path)

def trail(flame1, flame2, end1, end2, smoke, flame_life=None, flame_size=None, smoke_size=None, smoke_life=None):
    s = [('flamestartcolor1', flame1), ('flamestartcolor2', flame2), ('flameendcolor1', end1), ('flameendcolor2', end2),
         ('smokecolor', smoke)]
    if flame_life: s.append(('flamelife', flame_life))
    if flame_size: s += [('flamestartsize', flame_size[0]), ('flameendsize', flame_size[1])]
    if smoke_size: s += [('smokestartsize', smoke_size[0]), ('smokeendsize', smoke_size[1])]
    if smoke_life: s.append(('smokelife', smoke_life))
    return s

FIRE = trail((1.0, 0.3, 0.0), (1.0, 0.5, 0.1), (1.0, 0.9, 0.2), (1.0, 1.0, 0.4), (0.7, 0.7, 0.7))
WHITE = trail((1.0, 1.0, 1.0), (0.9, 0.95, 1.0), (0.8, 0.9, 1.0), (1.0, 1.0, 1.0), (0.95, 0.95, 0.95))
NUCLEAR = trail((1.0, 1.0, 0.3), (0.9, 1.0, 0.2), (1.0, 0.6, 0.1), (0.8, 1.0, 0.2), (0.85, 0.9, 0.25),
                '1.2', ('0.8', '3.5'), ('0.8', '5'))
DEATH = trail((1.0, 0.0, 0.0), (0.8, 0.0, 0.0), (0.3, 0.0, 0.0), (0.5, 0.0, 0.0), (0.3, 0.04, 0.04),
              '1.4', ('0.8', '3.5'), ('0.8', '5'))
BLUE = trail((0.3, 0.5, 1.0), (0.5, 0.7, 1.0), (0.8, 0.9, 1.0), (0.6, 0.8, 1.0), (0.45, 0.6, 1.0))
CYAN = trail((0.2, 0.9, 1.0), (0.5, 1.0, 1.0), (0.8, 1.0, 1.0), (0.6, 0.9, 1.0), (0.4, 0.9, 0.95))
GREEN = trail((0.2, 1.0, 0.2), (0.5, 1.0, 0.3), (0.9, 1.0, 0.4), (0.6, 1.0, 0.3), (0.3, 0.85, 0.3))
PURPLE = trail((1.0, 0.3, 1.0), (0.6, 0.4, 1.0), (0.4, 0.8, 1.0), (1.0, 0.6, 0.9), (0.8, 0.45, 0.95))
EARTH = trail((0.6, 0.45, 0.25), (0.5, 0.4, 0.2), (0.4, 0.3, 0.2), (0.5, 0.4, 0.3), (0.5, 0.36, 0.2),
              '0.5', ('0.4', '1.2'))
GOLD = trail((1.0, 0.8, 0.1), (1.0, 0.9, 0.3), (1.0, 0.6, 0.0), (1.0, 0.8, 0.2), (0.9, 0.75, 0.2))
NAPALM = trail((1.0, 0.45, 0.0), (1.0, 0.25, 0.0), (1.0, 0.9, 0.2), (1.0, 0.7, 0.1), (0.22, 0.2, 0.2),
               '1.6', ('0.9', '3.5'))
ICE = trail((0.5, 0.8, 1.0), (0.8, 0.95, 1.0), (1.0, 1.0, 1.0), (0.7, 0.9, 1.0), (0.6, 0.8, 1.0),
            '1.6', ('0.9', '3.5'))
PINK = trail((1.0, 0.4, 0.7), (1.0, 0.8, 0.3), (0.5, 0.9, 1.0), (1.0, 1.0, 1.0), (1.0, 0.6, 0.8))
RED = trail((1.0, 0.1, 0.1), (1.0, 0.3, 0.2), (1.0, 0.6, 0.2), (1.0, 0.4, 0.1), (0.85, 0.3, 0.25))
ACID = trail((0.4, 1.0, 0.1), (0.7, 1.0, 0.2), (0.9, 1.0, 0.3), (0.5, 0.9, 0.1), (0.5, 0.8, 0.15))

def blast(texture=None, colour=None, shockwave=None, wave_colour=None, mushroom=None, shake=None):
    s = []
    if texture: s.append(('explosiontexture', texture))
    if colour: s.append(('explosioncolor', colour))
    if shockwave is not None: s.append(('shockwave', shockwave))
    if wave_colour: s.append(('shockwavecolor', wave_colour))
    if mushroom: s.append(('createmushroomamount', mushroom))
    if shake: s.append(('explosionshake', shake))
    return s

# name: {'acc': the model shown with the weapon's name, 'top': the shell
# that is fired, 'sub': every other shell of it, 'exp': its blasts that
# hurt, 'dig': its blasts that only move earth, 'roller': its rollers}
CLASSIC = {
    'Baby Missile': dict(acc=phone('dart'), top=[('projectilemodel', phone('dart')), ('projectilescale', '0.8')] + WHITE),
    'Missile': dict(acc=own('hawkmissile/hawk.txt'), top=[('projectilemodel', own('hawkmissile/hawk.txt')),
                    ('projectilescale', '1.3')] + FIRE),
    'Baby Nuke': dict(acc=phone('babynuke'), top=[('projectilemodel', phone('babynuke')), ('projectilescale', '1.4')] + NUCLEAR,
                      exp=blast('exp01', mushroom='1.0', wave_colour=(1.0, 0.95, 0.6))),
    'Nuke': dict(acc=phone('nuke'), top=[('projectilemodel', phone('nuke')), ('projectilescale', '1.8')] + NUCLEAR,
                 exp=blast('exp01', wave_colour=(1.0, 0.95, 0.6))),
    "Death's Head": dict(top=DEATH,
                         sub=[('projectilemodel', phone('skull')), ('projectilescale', '0.9')] + DEATH,
                         exp=blast('exp04', wave_colour=(1.0, 0.3, 0.2))),
    'Funky Bomb': dict(acc=phone('disco'), top=[('projectilemodel', phone('disco')), ('projectilescale', '1.6'),
                       ('spinspeed', '3')] + PURPLE,
                       sub=[('projectilemodel', phone('disco')), ('projectilescale', '0.7'), ('spinspeed', '4')] + PURPLE,
                       exp=blast(wave_colour=(1.0, 0.5, 1.0))),
    'MIRV': dict(top=BLUE + [('projectilescale', '1.4')], sub=BLUE + [('projectilescale', '0.5')], exp=blast('exp05')),
    'Spread MIRV': dict(top=CYAN + [('projectilescale', '1.4')], sub=CYAN + [('projectilescale', '0.5')], exp=blast('exp07')),
    'Napalm': dict(acc=phone('firecan'), top=[('projectilemodel', phone('firecan')), ('projectilescale', '1.3')] + NAPALM),
    'Hot Napalm': dict(acc=phone('hotcan'), top=[('projectilemodel', phone('hotcan')), ('projectilescale', '1.5')] + ICE),
    'Baby Roller': dict(acc=own('roller/roller.txt'), top=[('projectilemodel', own('roller/roller.txt')),
                        ('projectilescale', '0.8'), ('nocreateflame', None)]),
    'Roller': dict(acc=own('roller/roller.txt'), top=[('projectilemodel', own('roller/roller.txt')),
                   ('projectilescale', '1.2'), ('nocreateflame', None)]),
    'Heavy Roller': dict(acc=('ase', 'data/accessories/roller.ase', 'data/accessories/magma.bmp'),
                         top=[('projectilemodel', ('ase', 'data/accessories/roller.ase', 'data/accessories/magma.bmp')),
                              ('projectilescale', '1.8')] + NAPALM,
                         roller=[('rollermodel', ('ase', 'data/accessories/roller.ase', 'data/accessories/magma.bmp'))],
                         exp=blast('exp04')),
    'Leap Frog': dict(acc=phone('frog'), top=[('projectilemodel', phone('frog')), ('projectilescale', '1.5')] + GREEN,
                      sub=[('projectilemodel', phone('frog')), ('projectilescale', '1.2')] + GREEN,
                      exp=blast('exp01', (0.5, 1.0, 0.4))),
    'Dirt Clod': dict(top=EARTH, dig=blast('exp06', (0.75, 0.6, 0.4))),
    'Dirt Ball': dict(top=EARTH, dig=blast('exp06', (0.75, 0.6, 0.4))),
    'Ton Of Dirt': dict(top=EARTH, dig=blast('exp06', (0.75, 0.6, 0.4))),
    'Dirt Charge': dict(top=EARTH, sub=EARTH, dig=blast('exp06', (0.75, 0.6, 0.4))),
    'Riot Bomb': dict(top=WHITE, dig=blast('exp08', (0.8, 0.9, 1.0))),
    'Hvy Riot Bomb': dict(top=WHITE + [('projectilescale', '1.5')], dig=blast('exp08', (0.8, 0.9, 1.0))),
    'Riot Charge': dict(dig=blast('exp08', (0.8, 0.9, 1.0))),
    'Riot Blast': dict(dig=blast('exp08', (0.8, 0.9, 1.0))),
    'Baby Digger': dict(top=EARTH, sub=EARTH, dig=blast('exp06', (0.7, 0.55, 0.35))),
    'Digger': dict(top=EARTH, sub=EARTH, dig=blast('exp06', (0.7, 0.55, 0.35))),
    'Heavy Digger': dict(top=EARTH, sub=EARTH, dig=blast('exp06', (0.7, 0.55, 0.35))),
    'Baby Sandhog': dict(acc=phone('hog'), top=[('projectilemodel', phone('hog'))] + GOLD,
                         sub=[('projectilemodel', phone('hog'))] + GOLD, exp=blast('exp06'), dig=blast('exp06')),
    'Sandhog': dict(acc=phone('hog'), top=[('projectilemodel', phone('hog'))] + GOLD,
                    sub=[('projectilemodel', phone('hog'))] + GOLD, exp=blast('exp06'), dig=blast('exp06')),
    'Heavy Sandhog': dict(acc=phone('hog'), top=[('projectilemodel', phone('hog'))] + GOLD,
                          sub=[('projectilemodel', phone('hog'))] + GOLD, exp=blast('exp06'), dig=blast('exp06')),
    'Heat-Seeking Maverick': dict(top=[('projectilemodel', own('sa6/sa6.txt')), ('projectilescale', '1.5')] + RED,
                                  sub=[('projectilemodel', own('sa6/sa6.txt')), ('projectilescale', '1.5')] + RED,
                                  exp=blast('exp04')),
    'Baby Ring': dict(acc=own('sonicring/sonicring.txt')),
    'Skipper': dict(acc=phone('stone'), top=[('projectilemodel', phone('stone')), ('projectilescale', '1.4'),
                    ('spinspeed', '4'), ('nocreateflame', None)] + WHITE,
                    sub=[('projectilemodel', phone('stone')), ('projectilescale', '1.2'), ('spinspeed', '4'),
                         ('nocreateflame', None)] + WHITE,
                    exp=blast('exp07', shockwave='1', wave_colour=(0.6, 0.85, 1.0))),
    'Popcorn': dict(acc=phone('bucket'), top=[('projectilemodel', phone('bucket')), ('projectilescale', '1.6'),
                    ('spinspeed', '2')] + GOLD,
                    sub=[('projectilemodel', phone('bucket', 'kernel')), ('projectilescale', '0.9'), ('spinspeed', '5'),
                         ('nocreateflame', None), ('smokecolor', (1.0, 0.97, 0.8))],
                    exp=blast('exp08', (1.0, 0.95, 0.7))),
    'Lucky Dip': dict(acc=phone('gift'), top=[('projectilemodel', phone('gift')), ('projectilescale', '1.5'),
                      ('spinspeed', '2')] + PINK),
    'Teleport Position': dict(top=CYAN),
    'Powder Keg Blast': dict(exp=blast('exp04', shockwave='1', wave_colour=(1.0, 0.6, 0.3))),
    'Sinkhole': dict(top=[('projectilescale', '1.8')] + EARTH, dig=blast('exp06', (0.65, 0.5, 0.3))),
    'Big Shove': dict(top=[('projectilescale', '2.4'), ('smokecolor', (1.0, 1.0, 1.0))]),
    'Magnet': dict(top=[('projectilescale', '2.4'), ('smokecolor', (1.0, 0.4, 0.4))]),
    'Swapper': dict(top=[('projectilescale', '1.8')]),
    'Weather Rocket': dict(top=[('projectilescale', '2.0')]),
    'Chain Lightning': dict(top=[('projectilescale', '1.8')]),
    'Powder Kegs': dict(top=[('projectilescale', '2.0'), ('smokecolor', (0.5, 0.36, 0.2))]),
    'Air Strike': dict(top=[('projectilescale', '1.4'), ('smokecolor', (1.0, 0.15, 0.1))],
                       sub=[('projectilescale', '1.6'), ('smokecolor', (0.3, 0.3, 0.3))]),
}

# The Apocalypse mod looks after its own things; what it shares with the
# classic game (and left as plain) gets the classic game's new look, and a
# few of its own that had none get one.
APOC = {}
for name in ('Baby Missile', 'Missile', 'Baby Nuke', 'Nuke', "Death's Head", 'MIRV', 'Spread MIRV', 'Napalm',
             'Baby Roller', 'Roller', 'Leap Frog', 'Dirt Clod', 'Dirt Ball', 'Ton Of Dirt', 'Riot Bomb',
             'Hvy Riot Bomb', 'Riot Blast', 'Baby Digger', 'Digger', 'Baby Sandhog', 'Sandhog', 'Powder Keg Blast',
             'Big Shove', 'Magnet', 'Swapper', 'Weather Rocket', 'Powder Kegs', 'Air Strike'):
    APOC[name] = dict(CLASSIC[name])
# (the mod's shells have scales of their own: its looks, not its sizes)
for name in APOC:
    for part in ('top', 'sub'):
        if part in APOC[name] and name not in ('Big Shove', 'Magnet', 'Swapper', 'Weather Rocket', 'Powder Kegs',
                                               'Air Strike', 'Baby Missile', 'Missile', 'Baby Nuke', 'Nuke'):
            APOC[name][part] = [s for s in APOC[name][part] if s[0] != 'projectilescale']
APOC.update({
    'Fatman': dict(acc=phone('nuke'), top=[('projectilemodel', phone('nuke')), ('projectilescale', '2.2')] + NUCLEAR,
                   exp=blast('exp01', wave_colour=(1.0, 0.95, 0.6))),
    'Baby Napalm': dict(acc=phone('firecan'), top=[('projectilemodel', phone('firecan'))] + NAPALM),
    'Napalm MIRV': dict(top=NAPALM, sub=NAPALM),
    'Napalm S-MIRV': dict(top=NAPALM, sub=NAPALM),
    'Mega MIRV': dict(top=BLUE, sub=BLUE),
    'Mega S-MIRV': dict(top=CYAN, sub=CYAN),
    'Funky Bomb': dict(acc=phone('disco'), top=[('projectilemodel', phone('disco')), ('spinspeed', '3')] + PURPLE),
    'The Travolta': dict(acc=phone('disco'), top=[('projectilemodel', phone('disco')), ('spinspeed', '5')] + PINK),
    'Bunny Bomb': dict(acc=phone('frog'), top=[('projectilemodel', phone('frog'))] + GREEN,
                       sub=[('projectilemodel', phone('frog'))] + GREEN),
    'Haymaker': dict(top=RED),
    'Bottomless Pit': dict(acc=phone('drill'), top=[('projectilemodel', phone('drill')), ('spinspeed', '3')] + EARTH),
    'Quicksand': dict(top=EARTH),
    'Apocalypse': dict(top=DEATH),
    'Dmsday Device': dict(top=DEATH),
    'Strangelove': dict(top=DEATH),
    'Acid Blast': dict(top=[('smokecolor', (0.5, 0.8, 0.15))]),
    'Acid Rain': dict(top=[('smokecolor', (0.5, 0.8, 0.15))]),
    'Acid Splash': dict(top=[('smokecolor', (0.5, 0.8, 0.15))]),
    'EMP Missile': dict(top=BLUE),
    'EMP Grenade': dict(top=[('smokecolor', (0.45, 0.6, 1.0))]),
    'Shockwave': dict(top=BLUE),
    'Tsar Bomba': dict(top=NUCLEAR, exp=blast(wave_colour=(1.0, 0.95, 0.6))),
    'MOAB': dict(top=[('smokecolor', (0.9, 0.9, 0.9))]),
    'Small Meteor': dict(top=NAPALM),
    'Mega Meteor': dict(top=NAPALM),
    'Volcano': dict(top=NAPALM),
    'Gas Grenade': dict(top=[('smokecolor', (0.6, 0.8, 0.3))]),
    'Hornet Nest': dict(top=[('smokecolor', (0.9, 0.75, 0.2))]),
    'Hornet Swarm': dict(top=[('smokecolor', (0.9, 0.75, 0.2))]),
})

# ---------------------------------------------------------------------------
# putting them in

def elements(node):
    return [c for c in node.childNodes if c.nodeType == c.ELEMENT_NODE]

def child(node, tag):
    for c in elements(node):
        if c.tagName == tag: return c
    return None

def indent_of(node):
    # the white space a child of this element starts its line with
    for c in node.childNodes:
        if c.nodeType == c.TEXT_NODE and c.data.strip() == '' and '\n' in c.data:
            return c.data[c.data.rfind('\n'):]
    # (an element without children yet: one step in from its own line)
    prev = node.previousSibling
    if prev is not None and prev.nodeType == prev.TEXT_NODE and '\n' in prev.data:
        return prev.data[prev.data.rfind('\n'):] + '\t'
    return '\n\t\t\t'

def fill(doc, element, value):
    while element.firstChild: element.removeChild(element.firstChild)
    for name in list(element.attributes.keys()): element.removeAttribute(name)
    if value is None:
        return
    if isinstance(value, str):
        element.appendChild(doc.createTextNode(value))
    elif isinstance(value[0], str):
        # a model: (type, file) or ('ase', mesh, skin)
        element.setAttribute('type', value[0])
        if value[0] == 'ase':
            for tag, text in (('mesh', value[1]), ('skin', value[2])):
                sub = doc.createElement(tag)
                sub.appendChild(doc.createTextNode(text))
                element.appendChild(sub)
        else:
            element.appendChild(doc.createTextNode(value[1]))
    else:
        # a colour: A, B, C
        for tag, number in zip('ABC', value):
            sub = doc.createElement(tag)
            sub.appendChild(doc.createTextNode('%g' % number))
            element.appendChild(sub)

def put(doc, node, tag, value):
    existing = child(node, tag)
    if existing is None:
        existing = doc.createElement(tag)
        first = node.firstChild
        node.insertBefore(doc.createTextNode(indent_of(node)), first)
        node.insertBefore(existing, first)
    fill(doc, existing, value)

def typed(node, kind):
    return [e for e in node.getElementsByTagName('*') if e.getAttribute('type') == kind]

def hurts(explosion):
    amount = child(explosion, 'hurtamount')
    try:
        return amount is not None and float(amount.firstChild.data) > 0
    except Exception:
        return True   # (a formula: it hurts)

def restyle(block, style):
    doc = minidom.parseString(block.encode('utf-8'))
    acc = doc.documentElement
    if 'acc' in style: put(doc, acc, 'model', style['acc'])
    shells = typed(acc, 'WeaponProjectile')
    for i, shell in enumerate(shells):
        for tag, value in style.get('top' if i == 0 else 'sub', []):
            put(doc, shell, tag, value)
    for roller in typed(acc, 'WeaponRoller'):
        for tag, value in style.get('roller', []): put(doc, roller, tag, value)
    for explosion in typed(acc, 'WeaponExplosion'):
        for tag, value in style.get('exp' if hurts(explosion) else 'dig', []):
            put(doc, explosion, tag, value)
    return acc.toxml()

def run(path, styles):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    text = raw.decode('latin-1').replace('\r\n', '\n')
    done = []
    def one(match):
        block = match.group(0)
        name = re.search(r'<name>(.*?)</name>', block)
        if not name or name.group(1) not in styles: return block
        done.append(name.group(1))
        return restyle(block, styles[name.group(1)])
    text = re.sub(r'<accessory>.*?</accessory>', one, text, flags=re.S)
    missing = sorted(set(styles) - set(done))
    assert not missing, (path, missing)
    # what was changed is said in the file itself, at its top (once: a note
    # of an earlier run is replaced)
    text = re.sub(r'<!-- Scorched3D for Android 14: how these weapons look.*?-->\n', '', text, flags=re.S)
    names, line = [], '     '
    for name in sorted(set(done)):
        if len(line) + len(name) + 2 > 78:
            names.append(line.rstrip())
            line = '     '
        line += name + ', '
    names.append(line.rstrip().rstrip(','))
    note = ('<!-- Scorched3D for Android 14: how these weapons look was changed for the\n'
            '     phone game - the models they fly as, their trails of smoke and flame,\n'
            '     the textures and colours of their blasts (the settings smokecolor,\n'
            '     explosioncolor, shockwave and shockwavecolor are the phone game\'s own).\n'
            '     Nothing of what they do was touched.  See tools/restyle_weapons.py.\n'
            + '\n'.join(names) + ' -->\n')
    head = text.find('<accessories>')
    assert head >= 0
    head += len('<accessories>\n')
    text = text[:head] + note + text[head:]
    out = text.encode('latin-1')
    if crlf: out = out.replace(b'\n', b'\r\n')
    open(path, 'wb').write(out)
    print('%s: %d weapons restyled' % (path, len(done)))

run(base + '/none/data/accessories.xml', CLASSIC)
run(base + '/apoc/data/accessories.xml', APOC)
