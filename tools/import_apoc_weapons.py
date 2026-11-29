#!/usr/bin/env python3
# Brings six weapons of the Apocalypse mod into the classic game (version 15
# of the phone game): Sat. Strike, Volcano, Hornet Nest, Shotgun, EMP Grenade
# and Wall Of Dirt - the classic game's shop had little on its top shelf and
# nothing like them.
#
# What is copied, from globalmods/apoc to globalmods/none:
#   - the six accessories and every accessory they are made of (what they
#     name in <weapon>, <removeaction>, <burnaction>), as they stand in the
#     mod's accessories.xml, to the end of the classic game's (every
#     accessory that was there keeps its number);
#   - the models, textures, pictures and sounds those name that the classic
#     game does not have, and the explosion texture sets (textureset.xml).
# What is changed in the copy: what the six cost, how many come in a bundle
# and their arms levels - the classic game's money is not the mod's.
#
# The mod is the work of its authors (globalmods/apoc/authors.txt) and under
# the Creative Commons Attribution-ShareAlike 3.0 licence
# (globalmods/apoc/license.txt); so is what this tool copies.  The copy is
# marked in accessories.xml and textureset.xml, and data/apoc-weapons.txt
# lists it file by file.
#
# Works on bytes: each file keeps its line endings.
# Usage: import_apoc_weapons.py <globalmods dir>
import os, re, shutil, sys

base = sys.argv[1]
APOC, NONE = base + '/apoc', base + '/none'
MARK = b'six weapons of the Apocalypse mod'

#        name            arms level, cost, bundle
WANT = [('Shotgun',       9,  2000, 5),
        ('EMP Grenade',   7,  5000, 2),
        ('Wall Of Dirt',  7,  4000, 2),
        ('Hornet Nest',   2, 30000, 1),
        ('Volcano',       2, 36000, 1),
        ('Sat. Strike',   1, 45000, 1)]

def read(path):
    return open(path, 'rb').read().decode('latin-1')

src = read(APOC + '/data/accessories.xml').replace('\r', '')
blocks = re.findall(r'[ \t]*<accessory>.*?</accessory>', src, re.S)
byname = {}
for b in blocks:
    byname[re.search(r'<name>([^<]*)</name>', b).group(1)] = b

def refs(b):
    found = []
    for m in re.finditer(r'<(?:weapon|removeaction|burnaction)>([^<]+)</', b):
        if m.group(1) in byname and m.group(1) not in found: found.append(m.group(1))
    return found

order = []
def take(name):
    if name in order: return
    for r in refs(byname[name]): take(r)      # (what a thing is made of comes before it)
    order.append(name)
for name, level, cost, bundle in WANT: take(name)

def reprice(b, level, cost, bundle):
    head, sep, rest = b.partition('<accessoryaction')
    assert sep, b[:80]
    def put(tag, value, text):
        new, n = re.subn(r'<%s>[^<]*</%s>' % (tag, tag), '<%s>%d</%s>' % (tag, value, tag), text, count=1)
        assert n == 1, (tag, text[:120])
        return new
    head = put('armslevel', level, head)
    head = put('cost', cost, head)
    head = put('bundlesize', bundle, head)
    return head + sep + rest

classic = read(NONE + '/data/accessories.xml')
copied_names = []
out = ["""
<!-- Scorched3D for Android 15: six weapons of the Apocalypse mod - Sat. Strike,
     Volcano, Hornet Nest, Shotgun, EMP Grenade, Wall Of Dirt - and the parts
     they are made of, copied from the mod's accessories.xml.  They are the
     work of the mod's authors (globalmods/apoc/authors.txt) and under the
     mod's licence, Creative Commons Attribution-ShareAlike 3.0
     (globalmods/apoc/license.txt); so is this copy of them.  Changed here:
     what the six cost, how many come in a bundle and their arms levels, to
     go with the classic game's money.  See tools/import_apoc_weapons.py and
     data/apoc-weapons.txt. -->"""]
prices = dict((n, (l, c, b)) for n, l, c, b in WANT)
for name in order:
    assert '<name>%s</name>' % name not in classic, 'the classic game has a ' + name
    b = byname[name]
    if name in prices: b = reprice(b, *prices[name])
    out.append(b)
    copied_names.append(name)
text = '\n'.join(out) + '\n'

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

copied, same, kept, missing = [], [], [], []
for path in needed:
    s, d = APOC + '/' + path, NONE + '/' + path
    if os.path.exists(d):
        if os.path.exists(s) and open(s, 'rb').read() != open(d, 'rb').read(): kept.append(path)
        else: same.append(path)
        continue
    if not os.path.exists(s):
        missing.append(path)
        continue
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copyfile(s, d)
    copied.append(path)
assert not missing, missing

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
<!-- Scorched3D for Android 15: texture sets of the Apocalypse mod, for the six
     weapons of the Apocalypse mod that the classic game has since then (see
     accessories.xml).  The mod's authors' work, Creative Commons
     Attribution-ShareAlike 3.0 (globalmods/apoc/license.txt). -->
""" + '\n'.join(set_blocks[n] for n in new_sets) + '\n'
    add(NONE + '/data/textureset.xml', sets_text, b'</texturesets>', MARK)

# ---- what was copied, for whoever wants to know whose work it is ----
note = """Six weapons of the Apocalypse mod in the classic game
=====================================================

Since version 15 of Scorched3D for Android the classic game's shop sells six
weapons that come from the Apocalypse mod (which this app also has, whole, as
its second game):

    Sat. Strike, Volcano, Hornet Nest, Shotgun, EMP Grenade, Wall Of Dirt

They and everything they are made of are the work of the mod's authors -
Bobirov (Robert Hand) and the people named in globalmods/apoc/authors.txt -
and are under the mod's licence, the Creative Commons Attribution-ShareAlike
3.0 licence (globalmods/apoc/license.txt).  So is this copy of them.

What was copied (by tools/import_apoc_weapons.py of the port's source):

Accessories, from the mod's data/accessories.xml to the end of the classic
game's (marked there with a comment):
%s

Changed in the copy: what the six cost, how many come in a bundle, and their
arms levels (which decide the shelf of the shop and the prize money) - the
classic game's money is not the mod's:
%s
Nothing else about them was changed here.  (How some of them look had been
changed in the mod's own copy for version 14 of the port: see
globalmods/apoc/readme-android.txt.)

Explosion texture sets, from the mod's data/textureset.xml to the classic
game's (marked there with a comment):
    %s

Files, from globalmods/apoc/ to the same place under globalmods/none/:
%s
""" % ('\n'.join('    ' + n for n in copied_names),
       ''.join('    %-13s arms level %d, $%d for %d\n' % w for w in WANT),
       ', '.join(new_sets) if new_sets else '(none)',
       '\n'.join('    ' + p for p in copied) if copied else '    (none)')
open(NONE + '/data/apoc-weapons.txt', 'w', newline='\n').write(note)
print('%d accessories, %d texture sets, %d files copied (%d the classic game had, %d it has its own of: %s)' %
      (len(copied_names), len(new_sets), len(copied), len(same), len(kept), ', '.join(kept) if kept else '-'))
