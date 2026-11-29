#!/usr/bin/env python3
"""land_pictures_names.py <game dir (holds data/)> [write]

The lands' pictures were 64 x 64 .bmp files; tools/land_pictures.py makes them anew from the game itself as
256 x 256 .jpg files of the same names.  This changes the names in both games' landscapes.xml (and in the
classic game's landscapeblank.xml) to match: every
<picture>name.bmp</picture> whose name.jpg is there (in the game's own data/landscapes or, for the Apocalypse
game, in the classic game's, where it finds what it does not have itself) becomes <picture>name.jpg</picture>.
Nothing else in the files is touched - their line ends (CR LF) stay as they are.

It then lists the .bmp files that no <picture> names any more (for tools/removed_files.txt: the files this port
takes out of the game).  Without "write" it only says what it would do.
"""
import os, re, sys


def main():
    game = sys.argv[1]
    write = 'write' in sys.argv[2:]
    base = os.path.join(game, 'data/globalmods')
    used, changed, unused = set(), 0, []
    # (landscapeblank.xml: the empty land the game starts with has a <picture> too - the first land's)
    for mod, name in (('none', 'landscapes.xml'), ('apoc', 'landscapes.xml'), ('none', 'landscapeblank.xml')):
        path = os.path.join(base, mod, 'data', name)
        raw = open(path, 'rb').read()
        count = [0]

        def swap(m):
            name = m.group(2).decode('latin-1').strip()
            stem, ext = os.path.splitext(name)
            if ext.lower() != '.bmp':
                used.add((mod, name))
                return m.group(0)
            for where in (mod, 'none'):
                if os.path.isfile(os.path.join(base, where, 'data/landscapes', stem + '.jpg')):
                    count[0] += 1
                    used.add((where, stem + '.jpg'))
                    return m.group(1) + (stem + '.jpg').encode('latin-1') + m.group(3)
            print('%s: no %s.jpg for <picture>%s</picture> - left as it is' % (mod, stem, name))
            used.add((mod, name))
            return m.group(0)

        new = re.sub(rb'(<picture>)([^<]*)(</picture>)', swap, raw)
        assert new.count(b'\r\n') == raw.count(b'\r\n') and new.count(b'\n') == raw.count(b'\n')
        print('%s: %d picture names changed to .jpg%s' % (path, count[0], '' if write or not count[0] else ' (not written)'))
        changed += count[0]
        if write and new != raw: open(path, 'wb').write(new)
    # the old pictures nothing names any more
    for mod in ('none', 'apoc'):
        d = os.path.join(base, mod, 'data/landscapes')
        # (named by nothing: no <picture> of either game - and no other file the game reads either: a picture's
        # name could also be a height map's.  The mod's readme files do list some of them, with their makers.)
        texts = []
        for m in ('none', 'apoc'):
            for root, dirs, files in os.walk(os.path.join(base, m)):
                for x in files:
                    if x.lower().endswith(('.xml', '.lua')):
                        texts.append(open(os.path.join(root, x), 'rb').read().decode('latin-1'))
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith('.bmp'): continue
            stem = f[:-4]
            if not os.path.isfile(os.path.join(d, stem + '.jpg')): continue
            named = [t for t in texts if re.search(r'(?<![A-Za-z0-9_-])' + re.escape(f), t)]
            if not named: unused.append('data/globalmods/%s/data/landscapes/%s' % (mod, f))
            else: print('kept: %s (still named in %d files of the data)' % (f, len(named)))
    print('%d old pictures that nothing names any more%s' % (len(unused), ':' if unused else ''))
    for u in unused: print('  ' + u)


main()
