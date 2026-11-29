#!/usr/bin/env python3
"""land_pictures.py <game dir (holds data/)> <headless binary> <out dir> [view=<land>:<around>,<above>,<far> ...]
                    [look=<land>:<look file>] [seed=<n>] [seed=<land>:<n>] [only=<land>,<land>...]
                    [mods=none] [again] [write] [previews]

Makes the pictures of the lands that the phone's list of lands shows (and a stop's card of the campaign).

The pictures the game came with are 64 x 64 and, for the classic game's own lands, grey height maps.  These are
taken from the game itself: for every land of a game's landscapes.xml a round of target practice is started on it
(the land's first shape in one of its looks, made from one number: S3D_TEST_LANDSCAPE), everything that is not the
land is taken out of the picture ("option TestBare 1": no controls, no tanks) and the view is put at a fixed place
("option TestView <degrees round the land's middle> <degrees above the level> <how far>").  The middle square of
that picture, made smaller, is the land's picture: 256 x 256, JPEG.

The look: the first the land lists that is neither night nor storm nor winter (a land that has nothing else is
shown as it is: the snowy hills in snow, the moon on the moon) - or the one LOOKS below names for it: chosen by
hand from the land's own list so that forty pictures are not forty green islands in a blue sea (Terraces in
Arizona's red rock, Ruffles on its beach...).  look=<land>:<file> names another.

The view: from above, 48 degrees over the level, from as far as it takes to see all of the land that stands out
of the water (the game works that out: a small island is looked at from nearer than a land that fills its
square).  The two lands that are maps - the world, the USA - are looked at from the south and from higher up, so
that north is at the top.  A land under a roof (the cavern, the icebergs) is looked at from inside, low over the
water.  view=<land>:<around>,<above>,<far> gives one land a view of its own (far below nought: so many times
the distance the game works out).

Two things are done to a picture afterwards, as one would to a photograph.  One that comes out dark (the moon,
the cavern) is made lighter, so that it can be told from its neighbours on a phone in daylight.  One with hardly
any colour in it (the cavern's water is blue in the game, but only just; the volcano's fog) has its colours made
stronger - at most 1.8 times, and nothing where there is no colour to begin with: the moon stays grey.

"again": the game is not run for a land whose run is still in <out dir>/runs - its picture there is used (to
try what is done afterwards without waiting for forty rounds of the game).

Without "write" the pictures go to <out dir> only (with a sheet of all of them, sheet_<mod>.jpg, to look at);
with it they are also put where the game looks for them - data/globalmods/<mod>/data/landscapes/<name>.jpg, <name>
being what the land's <picture> in landscapes.xml says with .jpg for .bmp (landscapes.xml itself is not touched:
tools/land_pictures_names.py changes the names in it, once).  A picture file that both games use is made from the
classic game's land of that name.

With "previews", each run produces a 512 x 512 map preview and a matching 256 x 256
list picture. The larger files live in the landscapes/previews directory alongside the
list artwork and load only when a player opens a preview.

Needs Pillow.  The binary is the Linux test build (scripts/run_headless_test.sh runs it).
"""
import os, re, subprocess, sys

# the looks chosen by hand (land -> a look file of its own list), and the views
LOOKS = {
    'ridge': 'textropical.xml', 'halfed': 'texsand.xml', 'Big Hill': 'textropical_bldg.xml',
    'Hex Isle': 'textropical.xml', 'Desert Mesa': 'texdesert.xml', 'Terraces': 'texarizona_bldg.xml',
    'Steppes': 'textropical_bldg.xml', 'Arizona Islands': 'texarizona_bldg.xml', 'Ruffles': 'texplage.xml',
    'Two Towers': 'texarizona_bldg.xml', 'Volcano': 'texvulcano_bldg.xml',
}
# Keep the shape shown on the original picker for these two multi-shape lands.
SHAPES = {'ring': 'data/landscapes/defnring2.xml', 'craters': 'data/landscapes/defncraters2.xml'}
VIEWS = {'World Map': '180 62 -1', 'USA': '180 62 -1',
         # (a plain without water under a big airship: from far enough to see both)
         'Titan': '200 50 560'}


def capture_ok(directory, land):
    try:
        with open(os.path.join(directory, 'log.txt'), encoding='utf-8', errors='replace') as log:
            log_text = log.read()
    except OSError:
        return False
    return ('[headless] landscape %s (shape ' % land in log_text and
            '[headless] RESULT: OK' in log_text and os.path.isfile(os.path.join(directory, 'picture.png')))


def main():
    game, binary, out = sys.argv[1:4]
    views, looksFor, seeds, seed, only, mods, write, again = {}, {}, {}, '1234', None, ['none'], False, False
    previews = False
    for a in sys.argv[4:]:
        if a.startswith('view='):
            land, v = a[5:].rsplit(':', 1)
            views[land] = v.replace(',', ' ')
        elif a.startswith('look='):
            land, v = a[5:].rsplit(':', 1)
            looksFor[land] = v
        elif a.startswith('seed=') and ':' in a:
            land, v = a[5:].rsplit(':', 1)
            seeds[land] = v
        elif a.startswith('seed='): seed = a[5:]
        elif a.startswith('only='): only = a[5:].split(',')
        elif a.startswith('mods='): mods = a[5:].split(',')
        elif a == 'write': write = True
        elif a == 'again': again = True
        elif a == 'previews': previews = True
        else: sys.exit('what is "%s"?' % a)
    from PIL import Image
    port = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(out, exist_ok=True)
    missing = []
    made = {}       # picture file name -> the mod it was made from
    for mod in mods:
        text = open(os.path.join(game, 'data/globalmods/%s/data/landscapes.xml' % mod), 'rb').read().decode('latin-1')
        text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
        tiles = []
        for e in re.findall(r'<landscape>(.*?)</landscape>', text, re.S):
            name = re.search(r'<name>([^<]*)</name>', e).group(1).strip()
            picture = re.search(r'<picture>([^<]*)</picture>', e).group(1).strip()
            picture = os.path.splitext(picture)[0] + '.jpg'
            looks = [x.strip() for x in re.findall(r'<item>([^<]*)</item>', re.search(r'<tex>(.*?)</tex>', e, re.S).group(1))]
            shapes = [x.strip() for x in re.findall(r'<item>([^<]*)</item>', re.search(r'<defn>(.*?)</defn>', e, re.S).group(1))]
            if previews and name == 'practice': continue
            if only and name not in only: continue
            # (two lands of a game can share a picture - the land of the first lesson has the first land's: it is
            # the first that is shown on it)
            if made.get(picture) == mod: continue
            # (a picture both games use: the classic game's, made once - unless the mod has a land file of its own
            # by that picture's name, as it has for its "Craters")
            own = os.path.exists(os.path.join(game, 'data/globalmods/%s/data/landscapes' % mod,
                                              os.path.splitext(picture)[0] + '.bmp')) or \
                  os.path.exists(os.path.join(game, 'data/globalmods/%s/data/landscapes' % mod, picture))
            if mod != 'none' and not own and picture in made:
                tiles.append((name, os.path.join(out, 'none', picture)))
                continue
            shape_file = SHAPES.get(name, shapes[0])
            if shape_file not in shapes: shape_file = shapes[0]
            shape = None
            for base in (mod, 'none'):
                f = os.path.join(game, 'data/globalmods/%s' % base, shape_file)
                if os.path.exists(f):
                    shape = open(f, 'rb').read().decode('latin-1')
                    break
            roofed = bool(shape) and re.search(r'roof type=["\']cavern', shape) is not None
            wide = bool(shape) and re.search(r'<landscapewidth>\s*(\d+)', shape)
            width = int(wide.group(1)) if wide else 256
            # (from above: as far away as it takes to see all of the land that stands out of the water - the game
            # works that out, "-1"; "-0.9" would be a tenth nearer.  Under a roof: from inside, low over the water.)
            view = views.get(name) or VIEWS.get(name) or ('200 16 %d' % int(150 * width / 256) if roofed else '200 48 -1')
            # (the look: the first that is not a dim one; a volcano in its own)
            dim = ('storm', 'night', 'hell', 'moon', 'winter', 'snow', 'cavern', 'ice')
            look = looks[0]
            for l in looks:
                if not any(d in os.path.basename(l) for d in dim):
                    look = l
                    break
            for want in (LOOKS.get(name), looksFor.get(name)):
                if not want: continue
                found = [l for l in looks if os.path.basename(l) == want or os.path.basename(l) == want + '.xml']
                if not found: sys.exit('%s has no look "%s" (it has: %s)' % (name, want, ' '.join(os.path.basename(l) for l in looks)))
                look = found[0]
            script = os.path.join(out, 'script_%s.txt' % mod)
            open(script, 'w').write('\n'.join([
                '2 waita Play', '+2 tapa Play', '+6 waita Start game',
                '+3 tapa Targets', '+3 tapa 1', '+4 tapa Start game',
                '+3 waita FIRE', '+2 option TestBare 1', '+2 option TestView ' + view,
                '+16 shot picture', '+2 quit']) + '\n')
            run = 'landpic_%s_%s' % (mod, re.sub(r'[^A-Za-z0-9]', '', name))
            env = dict(os.environ, S3D_GAME=game, BIN=binary, S3D_TEST_BASE=os.path.join(out, 'runs'),
                       S3D_TEST_LANDSCAPE='%s,%s,%s,%s' % (name, look, seeds.get(name, seed), shape_file), S3D_TEST_WIND='0',
                       S3D_TEST_DPI='333',
                       LIBGL_DEEPBIND='0', TIMEOUT='300')
            shot = ''
            if again:
                runs = os.path.join(out, 'runs')
                old = [d for d in (os.listdir(runs) if os.path.isdir(runs) else []) if d.rsplit('-', 1)[0] == run and
                       capture_ok(os.path.join(runs, d), name)]
                if old: shot = os.path.join(runs, max(old, key=lambda d: int(d.rsplit('-', 1)[1])), 'picture.png')
            if not shot:
                p = subprocess.run(['bash', os.path.join(port, 'scripts/run_headless_test.sh'), run, script, '1152x540' if previews else '1600x720'],
                                   env=env, capture_output=True, text=True, cwd=port)
                m = re.search(r'out=(\S+)', p.stdout)
                shot = os.path.join(m.group(1), 'picture.png') if m else ''
                if not shot or 'exit=0 ' not in p.stdout or not capture_ok(os.path.dirname(shot), name):
                    missing.append(name)
                    print('%-5s %-18s NO PICTURE (%s)' % (mod, name, p.stdout.strip()[-120:]), flush=True)
                    continue
            im = Image.open(shot).convert('RGB')
            w, h = im.size
            side = 512 if previews else 256
            im = im.crop(((w - h) // 2, 0, (w + h) // 2, h)).resize((side, side), Image.LANCZOS)
            # (a dark picture is made lighter: the whole range used, then the middle lifted)
            from PIL import ImageStat
            mean = ImageStat.Stat(im.convert('L')).mean[0]
            if mean < 80.0:
                from PIL import ImageOps
                import math
                im = ImageOps.autocontrast(im, cutoff=0.3, preserve_tone=True)
                mean = max(1.0, ImageStat.Stat(im.convert('L')).mean[0])
                if mean < 80.0:
                    gamma = max(0.45, math.log(88.0 / 255.0) / math.log(mean / 255.0))
                    im = im.point([int(255.0 * (i / 255.0) ** gamma + 0.5) for i in range(256)] * 3)
            # (hardly any colour: what there is, made stronger)
            colour = ImageStat.Stat(im.convert('HSV')).mean[1] / 255.0
            lifted = ''
            if 0.02 < colour < 0.22:
                from PIL import ImageEnhance
                factor = min(1.8, 0.30 / colour)
                im = ImageEnhance.Color(im).enhance(factor)
                lifted = 'colour x%.2f' % factor
            os.makedirs(os.path.join(out, mod), exist_ok=True)
            target = os.path.join(out, mod, picture)
            if previews:
                large = os.path.join(out, mod, 'previews', picture)
                os.makedirs(os.path.dirname(large), exist_ok=True)
                im.save(large, quality=92)
                if write:
                    large = os.path.join(game, 'data/globalmods/%s/data/landscapes/previews' % mod, picture)
                    os.makedirs(os.path.dirname(large), exist_ok=True)
                    im.save(large, quality=92)
                im = im.resize((256, 256), Image.LANCZOS)
            im.save(target, quality=90)
            made[picture] = mod
            tiles.append((name, target))
            if write:
                im.save(os.path.join(game, 'data/globalmods/%s/data/landscapes' % mod, picture), quality=90)
            print('%-5s %-18s %-26s %-18s view %-12s %s %s %d bytes' % (mod, name, picture,
                  os.path.basename(look)[3:-4], view, 'roofed' if roofed else '', lifted, os.path.getsize(target)), flush=True)
        # a sheet of the game's pictures
        if tiles:
            from PIL import ImageDraw
            cols = 8
            rows = (len(tiles) + cols - 1) // cols
            sheet = Image.new('RGB', (cols * 200, rows * 218), (20, 20, 24))
            draw = ImageDraw.Draw(sheet)
            for i, (name, f) in enumerate(tiles):
                x, y = (i % cols) * 200, (i // cols) * 218
                if os.path.exists(f): sheet.paste(Image.open(f).resize((192, 192), Image.LANCZOS), (x + 4, y + 4))
                draw.text((x + 6, y + 200), name, fill=(235, 235, 160))
            sheet.save(os.path.join(out, 'sheet_%s.jpg' % mod), quality=88)
    if missing:
        sys.exit('Missing map captures: ' + ', '.join(missing))
    print('DONE')

main()
