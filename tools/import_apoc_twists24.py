#!/usr/bin/env python3
# Version 24 of the phone game takes the Apocalypse mod's game out of the app
# (every game is the classic game from then on) and keeps two things of it as
# twists of a round:
#
#   "Doomsday"         the mod's Meteor and Lightning events, which hurt
#                      there (the classic game's are a show);
#   "Reactive deaths"  the mod's list of what a destroyed tank goes off as
#                      (its WeaponDeathAnimation).
#
# This tool copies what those need from globalmods/apoc to globalmods/none,
# as tools/import_apoc_weapons.py and import_apoc_weapons23.py did for the
# twelve weapons of the shop:
#   - the mod's "Meteor" as "Twist Sky Meteor" and its "Lightning" as "Twist
#     Sky Bolt" (the classic game has harmless ones under the mod's names);
#   - the mod's "WeaponDeathAnimation" as "Twist Death";
#   - the six weapons that list names and the classic game does not have -
#     Acid Blast, Fatman, EMP Missile, Landscaper, Quicksand, Gas Grenade -
#     with every accessory they are made of, as they stand in the mod's
#     accessories.xml, to the end of the classic game's.  Nobody can buy or
#     own them there (maximumnumber 0): they only go off where a tank was;
#   - the models, textures, pictures and sounds those name that the classic
#     game does not have, and the explosion texture sets (textureset.xml).
# What is changed in the copy: the three names above; maximumnumber 0 for
# the six; and the bolt's sting (seghurt), see BOLT below.
#
# The mod is the work of its authors (globalmods/none/data/apoc-authors.txt,
# a copy of the mod's authors.txt) and under the Creative Commons
# Attribution-ShareAlike 3.0 licence (globalmods/none/data/apoc-license.txt,
# a copy of the mod's license.txt); so is what this tool copies.  The copy
# is marked in accessories.xml and textureset.xml, and data/apoc-weapons.txt
# lists it file by file.
#
# Works on bytes: each file keeps its line endings.
# Usage: import_apoc_twists24.py <globalmods dir> [check]
#   check: nothing is written - what would be copied is printed.
import os, re, shutil, sys

base = sys.argv[1]
CHECK = len(sys.argv) > 2 and sys.argv[2] == 'check'
APOC, NONE = base + '/apoc', base + '/none'
MARK = b'Scorched3D for Android 24: two twists of the Apocalypse mod'
NOTE_MARK = 'For two twists, since version 24'

RENAME = [('Meteor', 'Twist Sky Meteor'), ('Lightning', 'Twist Sky Bolt'), ('WeaponDeathAnimation', 'Twist Death')]
HIDE = ['Acid Blast', 'Fatman', 'EMP Missile', 'Landscaper', 'Quicksand', 'Gas Grenade']
# The mod's event bolt takes half a point of life for every piece of it that
# passes a tank (seghurt 0.5) - and the phone's damage rules leave two fifths
# of what lightning does: a fifth of a point, nothing anybody would notice.
# A twist that says its lightning hurts has to hurt: 25 a piece here, which
# the rules make 10 - one or two pieces pass a tank that a bolt comes down
# beside.
BOLT = ('<seghurt>0.5</seghurt>', '<seghurt>25</seghurt>')

def read(path):
    return open(path, 'rb').read().decode('latin-1')

src = read(APOC + '/data/accessories.xml').replace('\r', '')
blocks = re.findall(r'[ \t]*<accessory>.*?</accessory>', src, re.S)
byname = {}
for b in blocks:
    byname[re.search(r'<name>([^<]*)</name>', b).group(1)] = b

classic = read(NONE + '/data/accessories.xml')
classic_names = set(re.findall(r'<accessory>\s*<name>([^<]*)</name>', classic.replace('\r', '')))
already = MARK in classic.encode('latin-1')

def refs(b):
    found = []
    for m in re.finditer(r'<(?:weapon|invoke|removeaction|burnaction)>([^<]+)</', b):
        if m.group(1) in byname and m.group(1) not in found: found.append(m.group(1))
    return found

renamed = dict(RENAME)
order = []
def take(name):
    if name in order: return
    for r in refs(byname[name]):
        # (what the classic game has under the same name is the classic
        # game's: a Nuke is its Nuke)
        if r in classic_names and not (already and r in HIDE): continue
        take(r)                                # (what a thing is made of comes before it)
    order.append(name)
for name, new in RENAME: take(name)
for name in HIDE: assert name in order, name

def hide(b):
    if '<maximumnumber>' in b.partition('<accessoryaction')[0]:
        return re.sub(r'<maximumnumber>[^<]*</maximumnumber>', '<maximumnumber>0</maximumnumber>', b, count=1)
    new, n = re.subn(r'(\n[ \t]*)(<armslevel>[^<]*</armslevel>)', r'\1\2\1<maximumnumber>0</maximumnumber>', b, count=1)
    assert n == 1, b[:120]
    return new

copied_names = []
out = ["""
<!-- Scorched3D for Android 24: two twists of the Apocalypse mod.  The mod's
     game is no longer in the app; two things of it are twists of a round of
     the classic game.  "Doomsday": the mod's Meteor and Lightning events,
     here as Twist Sky Meteor and Twist Sky Bolt.  "Reactive deaths": what a
     destroyed tank goes off as in the mod (its WeaponDeathAnimation), here
     as Twist Death, with the six weapons that names and the classic game
     did not have - Acid Blast, Fatman, EMP Missile, Landscaper, Quicksand,
     Gas Grenade - and the parts they are made of.  Copied from the mod's
     accessories.xml; the work of the mod's authors (apoc-authors.txt beside
     this file) and under the mod's licence, Creative Commons
     Attribution-ShareAlike 3.0 (apoc-license.txt beside this file); so is
     this copy.  Changed here: the three names; nobody can buy or own the
     six (maximumnumber 0); the bolt takes 25 for every piece of it that
     passes a tank where the mod's took 0.5.  See
     tools/import_apoc_twists24.py and data/apoc-weapons.txt. -->"""]
for name in order:
    b = byname[name]
    new = renamed.get(name, name)
    if not already: assert new not in classic_names, 'the classic game has a ' + new
    if name in renamed:
        b = b.replace('<name>%s</name>' % name, '<name>%s</name>' % new, 1)
    if name == 'Lightning':
        assert b.count(BOLT[0]) == 1
        b = b.replace(BOLT[0], BOLT[1])
    if name in HIDE: b = hide(b)
    out.append(b)
    copied_names.append(new if name not in renamed else '%s (the mod\'s %s)' % (new, name))
text = '\n'.join(out) + '\n'
for m in re.finditer(r'<invoke>([^<]+)</invoke>', text):
    assert m.group(1) in classic_names or ('<name>%s</name>' % m.group(1)) in text, m.group(1)

# ---- the files those name ----
needed = []
def need(path):
    path = path.replace('\\', '/')
    if path not in needed: needed.append(path)

def model_files(path):
    need(path)
    full = APOC + '/' + path
    if not os.path.exists(full): full = NONE + '/' + path
    if not os.path.exists(full) or not path.endswith('.txt'): return
    folder = os.path.dirname(path)
    for m in re.finditer(r'"\.?[\\/]?([^"\\/]+\.(?:bmp|png|jpg))"', read(full)):
        need(folder + '/' + m.group(1))

for m in re.finditer(r'<icon>([^<]+)</icon>', text): need('data/textures/wicons/' + m.group(1))
for m in re.finditer(r'>([^<>]+\.wav)<', text):
    p = m.group(1)
    need(p if p.startswith('data/') else 'data/wav/' + p)
for m in re.finditer(r'>(data/[^<>]+\.(?:txt|ase))<', text): model_files(m.group(1))
for m in re.finditer(r'>(data/[^<>]+\.(?:bmp|png|jpg))<', text): need(m.group(1))

# the explosion texture sets the classic game does not have
sets_src = read(APOC + '/data/textureset.xml').replace('\r', '')
sets_dst = read(NONE + '/data/textureset.xml')
set_blocks = dict((m.group(1), m.group(0)) for m in
    re.finditer(r'[ \t]*<textureset name=["\']([^"\']+)["\']>.*?</textureset>', sets_src, re.S))
new_sets = []
for m in re.finditer(r'<(?:explosiontexture|napalmtexture)>([^<]+)</', text):
    n = m.group(1)
    if n == 'none' or n.startswith('data/') or n in new_sets: continue
    if re.search(r'<textureset name=["\']%s["\']>' % re.escape(n), sets_dst): continue
    assert n in set_blocks, 'no texture set ' + n
    new_sets.append(n)
    for t in re.finditer(r'<texture[^>]*>([^<]+)</texture>', set_blocks[n]): need('data/' + t.group(1))
    for t in re.finditer(r'<(?:alpha|mask)[^>]*>([^<]+)</', set_blocks[n]): need('data/' + t.group(1))

# (a file is looked for in the game's own data when neither game's folder
# has it: the game finds it there for both)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(base)))    # .../game
copied, same, kept, shared, missing = [], [], [], [], []
for path in needed:
    s, d = APOC + '/' + path, NONE + '/' + path
    if os.path.exists(d):
        if os.path.exists(s) and open(s, 'rb').read() != open(d, 'rb').read(): kept.append(path)
        else: same.append(path)
        continue
    if not os.path.exists(s):
        if os.path.exists(ROOT + '/' + path): shared.append(path)
        else: missing.append(path)
        continue
    if already:
        missing.append(path)
        continue
    if not CHECK:
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(s, d)
    copied.append(path)
assert not missing, missing

# the mod's own word on whose work it is and under what licence: beside the
# classic game's data, now that the mod's folder is not in the app
papers = [('authors.txt', 'data/apoc-authors.txt'), ('license.txt', 'data/apoc-license.txt')]
for s, d in papers:
    if not os.path.exists(NONE + '/' + d) and not CHECK:
        shutil.copyfile(APOC + '/' + s, NONE + '/' + d)
        print('copied', s, 'to', d)

if CHECK:
    print('accessories:', ', '.join(copied_names))
    print('texture sets:', ', '.join(new_sets) if new_sets else '(none)')
    print('files to copy:', copied)
    print('the classic game has its own of:', kept)
    print('the same in both:', len(same), ' in the game\'s own data:', shared)
    sys.exit(0)

def add(path, new, before, mark):
    data = open(path, 'rb').read()
    if mark in data:
        print('already there:', path)
        return False
    crlf = b'\r\n' in data
    end = data.rfind(before)
    assert end > 0, path
    raw = new.encode('latin-1')
    if crlf: raw = raw.replace(b'\n', b'\r\n')
    open(path, 'wb').write(data[:end] + raw.lstrip(b'\r\n') + data[end:])
    print('added to', path)
    return True

add(NONE + '/data/accessories.xml', text, b'</accessories>', MARK)
if new_sets:
    sets_text = """
<!-- Scorched3D for Android 24: two twists of the Apocalypse mod - texture
     sets of the mod, for what a destroyed tank goes off as in a round of
     "Reactive deaths" (see accessories.xml).  The mod's authors' work,
     Creative Commons Attribution-ShareAlike 3.0 (apoc-license.txt). -->
""" + '\n'.join(set_blocks[n] for n in new_sets) + '\n'
    add(NONE + '/data/textureset.xml', sets_text, b'</texturesets>', MARK)

# ---- what was copied, for whoever wants to know whose work it is ----
note_path = NONE + '/data/apoc-weapons.txt'
note = open(note_path, encoding='utf-8').read()
if NOTE_MARK in note:
    print('already there:', note_path)
else:
    note = note.rstrip('\n') + """


%s
================================

Since version 24 the app no longer has the Apocalypse mod's game: every game
is the classic game.  Two things of the mod's game are twists of a round
there:

    Doomsday          the mod's Meteor and Lightning events.  In the mod
                      they hurt; the classic game's lands have them as a
                      show.  In a round with this twist every land has
                      both, and they are the mod's.
    Reactive deaths   what a destroyed tank goes off as in the mod: the list
                      of its WeaponDeathAnimation.

What that needs was copied by tools/import_apoc_twists24.py of the port's
source.  It is the work of the mod's authors too, and under the same licence;
so is this copy.

Accessories, from the mod's data/accessories.xml to the end of the classic
game's (marked there with a comment):
%s

Changed in the copy:
    - three names (the classic game has accessories of its own called
      Meteor, Lightning and WeaponDeathAnimation);
    - Acid Blast, Fatman, EMP Missile, Landscaper, Quicksand and Gas Grenade
      are weapons of the mod's shop; here nobody can buy or own them
      (maximumnumber 0) - they only go off where a tank was destroyed;
    - Twist Sky Bolt takes 25 from a tank for every piece of the bolt that
      passes it, where the mod's Lightning took 0.5 (which the app's damage
      rules, leaving two fifths of what lightning does, made a fifth of a
      point).
Where the mod's list names a weapon the classic game has under the same name
(Tank Explosion, Hvy Riot Bomb, Nuke, Ton Of Dirt, Funky Bomb, Dirt Charge),
it is the classic game's that goes off.

Explosion texture sets, from the mod's data/textureset.xml to the classic
game's (marked there with a comment):
    %s

Files, from globalmods/apoc/ to the same place under globalmods/none/:
%s

The mod's authors.txt and license.txt are beside this file as
apoc-authors.txt and apoc-license.txt.
""" % (NOTE_MARK,
       '\n'.join('    ' + n for n in copied_names),
       ', '.join(new_sets) if new_sets else '(none)',
       '\n'.join('    ' + p for p in copied) if copied else '    (none)')
    open(note_path, 'w', newline='\n').write(note)
    print('added to', note_path)
print('%d accessories, %d texture sets, %d files copied (%d the classic game had, %d it has its own of: %s; %d in the game\'s own data)' %
      (len(copied_names), len(new_sets), len(copied), len(same), len(kept), ', '.join(kept) if kept else '-', len(shared)))
