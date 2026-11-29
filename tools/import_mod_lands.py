#!/usr/bin/env python3
"""import_mod_lands.py convert <game dir> <headless binary> <scratch dir> <mod name> <mod data dir>
import_mod_lands.py apply   <game dir> <scratch dir> <mod name> [<mod name> ...]
import_mod_lands.py check   <game dir>
import_mod_lands.py landmarks <scratch dir> <mod name>

The lands of an old Scorched3D mod (made for 40.x / 41) for the Classic game of this port (engine 44.3).

convert: a scratch copy of the game's data is made (<scratch dir>/data).  All of the mod's files go into a
folder of their own in the Classic game's data - data/modlands/<mod>/... - so that no file of one mod can
stand in the way of the game's or of another mod's, and every name of a file in the mod's XML is rewritten to
where the file is now (the mod's own first, other capitals and .jpg / .png for .bmp allowed; else the game's).
Every land of the mod whose name the game does not have - and that has a file of the mod's in it: a mod's list
also carries the game's own lands, some under the names an older version of the game had for them - is then
tried by itself.

Four things are done to the mod's files before that, because the engine would either throw too much away or
not notice until the middle of a game:
  - 40.x wrapped the list of a placement file in <placements>: the wrapper goes, the placed things stay;
  - a thing placed on a land that names a weapon, shield or parachute of the mod's own game (what happens when
    it is destroyed, burnt, run into) loses that line and stays: scenery that can be shot away;
  - an event that fires a weapon the Classic game has not got goes (the engine looks for the weapon only when
    the event comes up, and stops the game there);
  - figures of people (guards, prisoners, soldiers) stay, but the photographs of real faces in the pictures
    they are skinned with are painted over with drawn faces;
  - models of real buildings stood up to be shot at (the White House, the Canadian Parliament and the CN Tower
    on Scavenger Hunt's North America) are taken off; a picture such a building laid on the land under it
    (the Great Lakes, under the tower) stays.
Trying: a round of target practice in the Classic game on that land, in the headless Linux build
(S3D_TEST_LANDSCAPE=name,look,seed,shape) - in its first shape and look, and in every shape and every look that
is the mod's own, since only what a round is made from is really built.  Where the engine stops, one repair is
made and the land is tried again:
  - a tag 44.3 no longer knows is dropped (<surround>, <lowestlandheight>, a flock or a fleet written the old
    way ...);
  - the water section of a look is rewritten (40.x: wavecolor, wavetexture1/2; 44.3: four wave colours, a
    light, foam - taken from the game's default look);
  - a file that is not where it is said to be is looked for in the mod under another directory or ending;
  - a thing of the mod's own game that the Classic game has not got - goes, with what names it;
  - a size the engine does not take (not a multiple of 32) is rounded down;
  - a look that still cannot be read is left out; if none is left the land is tried with the game's own
    default look.
Writes <scratch dir>/lands_<mod>.json (what plays, with which looks, every repair) and a picture of each land
that starts (<scratch dir>/pictures/).  Nothing outside the scratch directory is touched.

apply: for the mods named, what their playing lands need - the files their shapes and looks name, followed
through every XML file, with the pictures a model uses - is copied from the scratch into the game:
data/globalmods/none/data/modlands/<mod>/..., the lands are added to the Classic game's landscapes.xml
(<picture>modland-<mod>-<name>.jpg: tools/land_pictures.py makes those), and the mod's own licence and credit
files are put beside its lands.

check <game dir>: the lands that came from mods, read without the game - every file they name is there as it is
named, every weapon an event fires and every action of a thing placed on a land is one the Classic game has.

landmarks <scratch dir> <mod name>: only the last of the passes above, on a mod that was converted before this
tool had it (apply it again afterwards).

The mods' files are data from elsewhere: run this with python3 -I, and it runs nothing of theirs.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

EXT = r"(?:bmp|jpg|jpeg|png|wav|ogg|txt|ase|xml)"


# Land IDs are case-sensitive. Scavenger Hunt's Airfield is still in the roster.
RETIRED_LANDS = {("opscorch", "airfield"), ("scavenger", "Me"),
                 ("scavenger", "cbx550f"), ("toybox", "rgby")}


def parse_file(path):
    raw = open(path, "rb").read()
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        return ET.fromstring(raw.decode("latin-1").encode("utf-8"))


def read(path):
    return open(path, encoding="latin-1", newline="").read()


def write(path, text):
    open(path, "w", encoding="latin-1", newline="").write(text)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "", name.lower())


# (models of people: see convert)
def paint_faces(home, mine):
    """The pictures that skin the mods' figures of people have photographs of real faces in them.  Drawn faces
    are painted over those: skin, hair, two eyes, a mouth - nobody's.  Returns the pictures that were changed
    (paths in the mod).  The places are those of the two layouts these mods use: Scavenger Hunt's 256 x 256
    sheets (people/guard, prisoner, infiltrator: a round head from the front and one from behind in the lower
    right corner) and the 128 x 128 soldier's cloth of both mods (paratrooper/trooper: the face lies on its
    side in a strip along the lower edge)."""
    from PIL import Image, ImageDraw
    done = []
    K = 4                                                         # (drawn four times as big, then made smaller)

    def head_front(d, cx, cy, r, hair, skin):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=skin)
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=hair)                # hair over the brow
        d.ellipse([cx - r * 0.86, cy - r * 0.50, cx + r * 0.86, cy + r * 0.34], fill=skin)   # ... down to the brow
        d.rectangle([cx - r, cy - r * 0.30, cx - r * 0.86, cy + r * 0.25], fill=hair)       # at the temples
        d.rectangle([cx + r * 0.86, cy - r * 0.30, cx + r, cy + r * 0.25], fill=hair)
        for side in (-1, 1):
            ex, ey = cx + side * r * 0.36, cy - r * 0.12
            d.ellipse([ex - r * 0.13, ey - r * 0.09, ex + r * 0.13, ey + r * 0.09], fill=(250, 250, 250))
            d.ellipse([ex - r * 0.07, ey - r * 0.08, ex + r * 0.07, ey + r * 0.08], fill=(40, 34, 30))
            d.line([ex - r * 0.17, ey - r * 0.22, ex + r * 0.17, ey - r * 0.24], fill=hair, width=max(1, int(r * 0.07)))
        d.line([cx, cy - r * 0.02, cx - r * 0.06, cy + r * 0.20, cx + r * 0.05, cy + r * 0.22],
               fill=tuple(int(c * 0.78) for c in skin), width=max(1, int(r * 0.05)))
        d.arc([cx - r * 0.30, cy + r * 0.26, cx + r * 0.30, cy + r * 0.62], 20, 160, fill=(150, 70, 60), width=max(1, int(r * 0.07)))

    def head_rear(d, cx, cy, r, hair, skin):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hair)
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 55, 125, fill=skin)                  # the neck

    for low, rel in sorted(mine.items()):
        real = os.path.join(home, rel)
        leaf = os.path.basename(low)
        folder = os.path.basename(os.path.dirname(low))
        if folder == "people" and leaf in ("guard.bmp", "prisoner.bmp", "infiltrator.bmp"):
            im = Image.open(real).convert("RGB")
            if im.size != (256, 256):
                continue
            hair = {"guard.bmp": (74, 50, 34), "prisoner.bmp": (40, 36, 34), "infiltrator.bmp": (120, 84, 44)}[leaf]
            skin = (226, 184, 152)
            patch = Image.new("RGB", (128 * K, 70 * K), (0, 0, 0))        # the corner: x 128..255, y 186..255
            d = ImageDraw.Draw(patch)
            head_front(d, 31.5 * K, 36 * K, 31.5 * K, hair, skin)
            head_rear(d, 96 * K, 36 * K, 31.5 * K, hair, skin)
            im.paste(patch.resize((128, 70), Image.LANCZOS), (128, 186))
            im.save(real)
            done.append(rel)
        elif folder == "paratrooper" and leaf in ("trooper.bmp", "trooper.png"):
            im = Image.open(real).convert("RGB")
            if im.size != (128, 128):
                continue
            hair, skin = (60, 44, 32), (222, 180, 148)
            patch = Image.new("RGB", (128 * K, 30 * K), hair)            # the strip: y 98..127; the face's top is to the right
            d = ImageDraw.Draw(patch)
            d.ellipse([10 * K, 1 * K, 96 * K, 29 * K], fill=skin)
            d.rectangle([84 * K, 0, 128 * K, 30 * K], fill=hair)
            for ey in (9, 21):
                d.ellipse([64 * K, (ey - 2) * K, 70 * K, (ey + 2) * K], fill=(250, 250, 250))
                d.ellipse([65.5 * K, (ey - 1.5) * K, 68.5 * K, (ey + 1.5) * K], fill=(40, 34, 30))
            d.line([52 * K, 15 * K, 44 * K, 15 * K], fill=tuple(int(c * 0.78) for c in skin), width=K)
            d.line([33 * K, 10 * K, 31 * K, 15 * K, 33 * K, 20 * K], fill=(150, 70, 60), width=K)
            im.paste(patch.resize((128, 30), Image.LANCZOS), (0, 98))
            im.save(real)
            done.append(rel)
    return done


LANDMARKS = ("can_parliament", "cntower", "whitehouse")       # the folders of the models of real buildings


def drop_landmarks(home):
    """Scavenger Hunt stands three real buildings on its map of North America, to be shot at: the White House,
    the Canadian Parliament and the CN Tower.  They are taken off: a thing placed whose model is one of theirs
    goes - what it painted on the land under it (its <groundmap>: the Great Lakes are the CN Tower's) stays, as
    a thing that is only that picture; a placement file with nothing left in it goes too, with the lines of the
    looks that name it.  (On
    Titan the mod's zeppelin is called "WhiteHouse" and turns into the White House's ruin when it is shot down:
    it is called what it is, and that line goes.)  Returns what was done, for the report."""
    done = []
    scapes = os.path.join(home, "landscapes")
    if not os.path.isdir(scapes):
        return done

    def landmark(path):
        path = "/" + path.replace("\\", "/").lower()
        return any(("/" + k + "/") in path for k in LANDMARKS)

    emptied = []
    for f in sorted(os.listdir(scapes)):
        real = os.path.join(scapes, f)
        if not f.lower().endswith(".xml"):
            continue
        text = read(real)
        try:
            if parse_file(real).tag != "place":
                continue
        except ET.ParseError:
            continue

        def gone(m):
            live = re.sub(r"<!--.*?-->", "", m.group(0), flags=re.S)
            if not any(landmark(x) for x in re.findall(r"<model\b[^>]*>([^<]*)</model>", live)):
                return m.group(0)
            names = ", ".join(x.strip() for x in re.findall(r"<name>([^<]*)</name>", live)) or "a building"
            # (What the building painted on the land under it stays - the Great Lakes are the picture under the
            # CN Tower.  The engine has a thing that is nothing but such a picture: an object of type "shadow".)
            ground = re.search(r"[ \t]*<groundmap\b.*?</groundmap>", live, flags=re.S)
            target = re.search(r'<object\s+type="target"\s*>.*?</object>', live, flags=re.S)
            if ground and target and target.start() < ground.start() < target.end():
                eol = "\r\n" if "\r\n" in live else "\n"
                indent = re.match(r"[ \t]*", ground.group(0)).group(0)
                shadow = '<object type="shadow">' + eol + ground.group(0) + eol + indent[:-1] + "</object>"
                done.append("%s: %s taken off; the picture it laid on the land stays" % (f, names))
                return live[:target.start()] + shadow + live[target.end():]
            done.append("%s: %s taken off" % (f, names))
            return ""

        def ruin(m):
            if landmark(m.group(1)):
                done.append("%s: something else no longer turns into a landmark's ruin" % f)
                return ""
            return m.group(0)

        changed = re.sub(r"[ \t]*<placement\b[^>]*>.*?</placement>[ \t]*\r?\n?", gone, text, flags=re.S)
        changed = re.sub(r"[ \t]*<modelburnt\b[^>]*>([^<]*)</modelburnt>[ \t]*\r?\n?", ruin, changed)
        if changed != text and re.search(r"<name>\s*WhiteHouse\s*</name>", changed) and "ledzep" in changed.lower():
            changed = re.sub(r"<name>\s*WhiteHouse\s*</name>", "<name>Zeppelin</name>", changed)
            done.append("%s: the zeppelin is called Zeppelin" % f)
        if changed == text:
            continue
        if "<placement" not in re.sub(r"<!--.*?-->", "", changed, flags=re.S):
            os.remove(real)
            emptied.append(f)
            done.append("%s: nothing left in it - the file went" % f)
        else:
            write(real, changed)
    # (the looks that asked for a placement file that is gone)
    for f in sorted(os.listdir(scapes)):
        real = os.path.join(scapes, f)
        if not f.lower().endswith(".xml") or not emptied:
            continue
        text = read(real)
        changed = text
        for e in emptied:
            changed = re.sub(r"[ \t]*<placement>[^<]*/" + re.escape(e) + r"\s*</placement>[ \t]*\r?\n?", "", changed)
        changed = re.sub(r"[ \t]*<placements>\s*</placements>[ \t]*\r?\n?", "", changed)
        if changed != text:
            write(real, changed)
            done.append("%s: no longer asks for %s" % (f, ", ".join(e for e in emptied if e in text)))
    return done


def model_pictures(real):
    """the pictures a model file names, as paths from the model's own folder (the engine reads them so:
    backslashes are separators, nothing else is tried)"""
    text = open(real, encoding="latin-1").read()
    return sorted(set(pic.replace("\\", "/") for pic in re.findall(r'"([^"\n]+\.(?:bmp|jpg|jpeg|png))"', text, re.I)))


def classic_names(game, kind):
    """the names the Classic game's accessories.xml has for things of that kind (Weapon, Shield, Parachute)"""
    root = parse_file(os.path.join(game, "data/globalmods/none/data/accessories.xml"))
    names = set()
    for a in root.findall("accessory"):
        act = a.find("accessoryaction")
        if act is not None and (act.get("type") or "").startswith(kind):
            names.add((a.findtext("name") or "").strip())
    return names


def classic_weapons(game):
    return classic_names(game, "Weapon")


SCRIPT_LINES = ["60 waita Play", "+5 tapa Play", "+20 waita Start game", "+5 tapa Classic", "+5 tapa Targets", "+5 tapa 1",
                "+5 tapa Start game", "+30 waita FIRE", "+20 shot loaded", "+5 quit"]


def run_game(binary, scratch, out, log, land, port):
    home = os.path.join(scratch, "homes", "h%d_%d" % (os.getpid(), int(time.time() * 1000) % 100000000))
    os.makedirs(home)
    script = os.path.join(scratch, "script.txt")
    if not os.path.exists(script):
        open(script, "w").write("\n".join(SCRIPT_LINES) + "\n")
    env = dict(os.environ, S3D_TEST_SIZE="1334x600", S3D_TEST_SCRIPT=script, S3D_TEST_OUT=out, S3D_TEST_DATA=scratch,
               S3D_TEST_HOME=home, S3D_TEST_DPI="333", S3D_TEST_WIND="0", LIBGL_DEEPBIND="0", S3D_TEST_LANDSCAPE=land)
    with open(log, "wb") as lf:
        proc = subprocess.Popen([binary], stdout=lf, stderr=subprocess.STDOUT, env=env, cwd=port)
        t0 = time.time()
        seen_at = None
        while proc.poll() is None and time.time() - t0 < 240:
            time.sleep(0.5)
            cur = open(log, encoding="latin-1").read()
            if seen_at is None and ("Parse Error" in cur or "RESULT:" in cur or "does not exist" in cur
                                    or "Failed to" in cur or "ERROR: frame" in cur or "ERROR: Landscape" in cur
                                    or "Unknown object type" in cur or "Only one movement" in cur):
                seen_at = time.time()
            if seen_at is not None and time.time() - seen_at > 3.0:
                break
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
    return open(log, encoding="latin-1").read().replace("...\n", ""), proc.returncode


def convert(game, binary, scratch, mod, moddata):
    scratch = os.path.realpath(scratch)
    port = os.path.dirname(os.path.realpath(game))
    data = os.path.join(scratch, "data")
    if not os.path.isdir(data):
        # (without the lands that were imported before: they are made anew here)
        shutil.copytree(os.path.join(game, "data"), data, ignore=lambda d, names: [n for n in names if n == "modlands"])
    none = os.path.join(data, "globalmods", "none")
    apoc = os.path.join(data, "globalmods", "apoc")
    space = "data/modlands/%s" % mod                      # as the game's files name it
    home = os.path.join(none, space)                      # where that is
    # (a second run on the same scratch: the mod's files are there, rewritten, and what was found is known -
    # only the lands that did not come through whole are tried again)
    again = os.path.isdir(home)
    before = {}
    if again:
        before = {r["name"]: r for r in json.load(open(os.path.join(scratch, "lands_%s.json" % mod)))["tried"]}

    # the mod's files, into their own folder
    mine = {}                                             # lower-case path in the mod ("landscapes/x.bmp") -> as it is
    for base, dirs, files in os.walk(moddata):
        for f in files:
            src = os.path.join(base, f)
            rel = os.path.relpath(src, moddata).replace(os.sep, "/")
            if "/" not in rel or f.lower() == "thumbs.db":
                continue
            dst = os.path.join(home, rel)
            if not again:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)
            mine[rel.lower()] = rel
    # (the mod's papers - licence, credits, readme - for apply to put beside its lands)
    papers = os.path.join(scratch, "papers", mod)
    os.makedirs(papers, exist_ok=True)
    for folder in (os.path.dirname(os.path.realpath(moddata)), moddata):
        for f in sorted(os.listdir(folder)):
            if os.path.isfile(os.path.join(folder, f)) and re.search(r"licen[cs]e|copying|authors|credits|readme", f, re.I):
                shutil.copyfile(os.path.join(folder, f), os.path.join(papers, f))
    ours = {}                                             # lower-case "data/..." -> as it is, in the game
    for layer in (apoc, none, scratch):
        for base, dirs, files in os.walk(os.path.join(layer, "data")):
            if layer == scratch and "globalmods" in base:
                continue
            if "/modlands/" in base.replace(os.sep, "/") + "/":
                continue
            for f in files:
                rel = os.path.relpath(os.path.join(base, f), layer).replace(os.sep, "/")
                ours[rel.lower()] = rel
    by_base = {}
    for low, rel in mine.items():
        by_base.setdefault(os.path.basename(low), []).append(rel)

    def resolve(value):
        """a file named in one of the mod's XML files -> the name it has today, or None"""
        v = value.strip().replace("\\", "/")
        low = v.lower()
        tails = []
        if low.startswith("data/"):
            tails.append(low[5:])
        if "/data/" in low:
            tails.append(low.split("/data/")[-1])
        tails += [low, "accessories/" + low, "tanks/" + low, "landscapes/" + low, "textures/" + low, "meshes/" + low, "wav/" + low]
        for t in tails:
            cands = [t]
            if t.endswith((".bmp", ".jpg", ".png")):
                cands += [t[:-4] + e for e in (".jpg", ".png", ".bmp")]
            for c in cands:
                if c in mine:
                    return space + "/" + mine[c]
        for t in tails[:2] if low.startswith("data/") or "/data/" in low else []:
            cands = ["data/" + t]
            if t.endswith((".bmp", ".jpg", ".png")):
                cands += ["data/" + t[:-4] + e for e in (".jpg", ".png", ".bmp")]
            for c in cands:
                if c in ours:
                    return ours[c]
        hits = by_base.get(os.path.basename(low), [])
        if len(hits) == 1:
            return space + "/" + hits[0]
        return None

    my_xml = sorted(os.path.join(home, rel) for rel in mine.values() if rel.lower().endswith(".xml"))
    renamed = 0
    for real in ([] if again else my_xml):
        text = read(real)

        def fix(mm):
            nonlocal renamed
            new = resolve(mm.group(2))
            if new is None or new == mm.group(2).strip():
                return mm.group(0)
            renamed += 1
            return mm.group(1) + new + mm.group(3)
        new_text = re.sub(r"(>\s*)([^<>\n]+\.%s)(\s*<)" % EXT, fix, text, flags=re.I)
        if new_text != text:
            write(real, new_text)

    # the water of the old looks
    ours_tex = read(os.path.join(game, "data/globalmods/none/data/landscapes/texdefault.xml"))
    wm = re.search(r"<border type=\"water\">.*?</border>", ours_tex, re.S)
    new_parts = "".join(m.group(0) + "\n\t\t" for m in re.finditer(
        r"<(wavetopa|wavetopb|wavebottoma|wavebottomb|wavelight|foam)>.*?</\1>", wm.group(0) if wm else "", re.S))
    water_rewritten = 0
    for real in my_xml:
        text = read(real)

        def water(mm):
            block = mm.group(0)
            if "<foam>" in block or not new_parts:
                return block
            block = re.sub(r"[ \t]*<(wavecolor|wavetexture1|wavetexture2)>.*?</\1>[ \t]*\r?\n?", "", block, flags=re.S)
            k = block.find("<height>")
            if k < 0:
                k = block.rfind("</border>")
            return block[:k] + new_parts + block[k:]
        new_text = re.sub(r"<border type=\"water\">.*?</border>", water, text, flags=re.S)
        if new_text != text:
            write(real, new_text)
            water_rewritten += 1

    sets_added = []       # (texture sets are for explosions and smoke: no land of these mods asks for one of its own)

    touched = set()       # (files of the mod changed in this run by what follows: lands made of them are tried again)
    # 40.x wrapped the list of a placement file in <placements>; in 44.3 the <placement>s stand directly under
    # <place>.  (Left to the engine, the wrapper is "a tag it no longer knows" and everything placed on the land -
    # trees, houses, whatever the mod stood there - would go with it.)
    unwrapped = []
    for real in my_xml:
        text = read(real)
        if "<placements>" not in text:
            continue
        try:
            if parse_file(real).tag != "place":
                continue
        except ET.ParseError:
            continue
        write(real, re.sub(r"[ \t]*</?placements>[ \t]*\r?\n?", "", text))
        unwrapped.append(os.path.relpath(real, home).replace(os.sep, "/"))
    if unwrapped:
        print("  <placements> taken from around the list in %d placement files" % len(unwrapped))

    # Figures of people.  Two of these mods stand guards, prisoners, soldiers and mechanics on their lands - small
    # models whose faces are photographs of real people.  Whose, nobody can tell from the mod.  The figures stay;
    # in the pictures they are skinned with, drawn faces are painted over the photographs (paint_faces).
    faces = paint_faces(home, mine) if not again else []
    if faces:
        print("  drawn faces painted over the photographs in %s" % ", ".join(faces))
        touched.update(space + "/" + f for f in faces)

    # Real buildings stood up as targets (see drop_landmarks).
    landmarks = drop_landmarks(home) if not again else []
    for line in landmarks:
        print("  landmarks: %s" % line)

    # A thing placed on a land can name what happens when it is destroyed, burnt or run into, and a shield or a
    # parachute of its own - by the names of the mod's own weapons.  Where the Classic game has not got one, the
    # line goes and the thing stays: it stands there and can be destroyed, with nothing following.
    weapons = classic_weapons(game)
    shields, chutes = classic_names(game, "Shield"), classic_names(game, "Parachute")
    actions_dropped = {}
    for real in my_xml:
        rel = os.path.relpath(real, home).replace(os.sep, "/")
        if not rel.lower().startswith("landscapes/"):
            continue
        text = read(real)
        new_text = text
        for tag, have in (("removeaction", weapons), ("burnaction", weapons), ("collisionaction", weapons),
                          ("shield", shields), ("parachute", chutes)):
            def unknown_action(mm):
                n = mm.group(1)
                if not n or n == "none" or n in have:
                    return mm.group(0)
                actions_dropped.setdefault(n, [])
                if rel not in actions_dropped[n]:
                    actions_dropped[n].append(rel)
                return ""
            new_text = re.sub(r"[ \t]*<%s>\s*([^<]*?)\s*</%s>[ \t]*\r?\n?" % (tag, tag), unknown_action, new_text)
        if new_text != text:
            write(real, new_text)

    # An event fires a weapon by its name, and the engine only looks for that weapon when the event comes up - in
    # the middle of a round, and there the game stops if it has not got it ("Failed to find weapon named ...").
    # A round of target practice does not last long enough to meet every event, so nothing is left to that:
    # every event whose weapon the Classic game has not got goes before anything is tried, and a file that is
    # left without an event is no longer asked for.
    events_dropped = {}
    for real in my_xml:
        rel = os.path.relpath(real, home).replace(os.sep, "/")
        if not rel.lower().startswith("landscapes/"):
            continue
        text = read(real)
        if "<event" not in text or "<weapon>" not in text:
            continue

        def unknown(mm):
            bad = [n for n in re.findall(r"<weapon>\s*([^<]*?)\s*</weapon>", mm.group(0)) if n not in weapons]
            for n in bad:
                events_dropped.setdefault(n, [])
                if rel not in events_dropped[n]:
                    events_dropped[n].append(rel)
            return "" if bad else mm.group(0)
        new_text = re.sub(r"[ \t]*<event\b[^>]*>.*?</event>[ \t]*\r?\n?", unknown, text, flags=re.S)
        if new_text == text:
            continue
        write(real, new_text)
        try:
            left = len(list(parse_file(real)))
        except ET.ParseError:
            left = 1
        if left == 0:
            name = space + "/" + rel
            for other in my_xml:
                t2 = read(other)
                n2 = re.sub(r"[ \t]*<(\w+)>\s*%s\s*</\1>[ \t]*\r?\n?" % re.escape(name), "", t2)
                if n2 != t2:
                    write(other, n2)
    if again:
        old = json.load(open(os.path.join(scratch, "lands_%s.json" % mod)))
        for key, now in (("events_dropped_before_trying", events_dropped), ("actions_dropped_before_trying", actions_dropped)):
            for n, files in old.get(key, {}).items():
                for f in files:
                    if f not in now.setdefault(n, []):
                        now[n].append(f)
        unwrapped = sorted(set(unwrapped) | set(old.get("placement_lists_unwrapped", [])))
        faces = sorted(set(faces) | set(old.get("faces_painted_over", [])))
        landmarks = old.get("landmarks_taken_off", []) + landmarks
    for n in sorted(actions_dropped):
        print("  %s is not in the Classic game: the things that name it stay, without it (%s)" % (n, ", ".join(actions_dropped[n])[:200]))
    for n in sorted(events_dropped):
        print("  %s is not a weapon of the Classic game: the events that fire it went from %s" % (n, ", ".join(events_dropped[n])))

    def drop_tag(real, node):
        text = read(real)
        new_text = re.sub(r"[ \t]*<%s\b[^>]*?(?:/>|>.*?</%s>)[ \t]*\r?\n?" % (node, node), "", text, flags=re.S)
        if new_text != text:
            write(real, new_text)
            return True
        return False

    def drop_child_naming(what):
        """the thing directly under a file's root (an event, a placed thing, a flock) that names this: out of
        every file of the mod that has one; a file that is left with nothing is no longer asked for"""
        done = []
        for real in my_xml:
            text = read(real)
            if what not in text:
                continue
            try:
                root = parse_file(real)
            except ET.ParseError:
                continue
            kinds = set(c.tag for c in root if what in ET.tostring(c, encoding="unicode"))
            new_text = text
            for kind in kinds:
                def gone(mm):
                    return "" if what in mm.group(0) else mm.group(0)
                new_text = re.sub(r"[ \t]*<%s\b[^>]*>.*?</%s>[ \t]*\r?\n?" % (kind, kind), gone, new_text, flags=re.S)
            if new_text != text:
                write(real, new_text)
                done.append(os.path.relpath(real, home).replace(os.sep, "/"))
                try:
                    left = len(list(parse_file(real)))
                except ET.ParseError:
                    left = 1
                if left == 0:
                    # nothing left in it: the lines that ask for this file go too
                    name = space + "/" + os.path.relpath(real, home).replace(os.sep, "/")
                    for other in my_xml:
                        t2 = read(other)
                        n2 = re.sub(r"[ \t]*<(\w+)>\s*%s\s*</\1>[ \t]*\r?\n?" % re.escape(name), "", t2)
                        if n2 != t2:
                            write(other, n2)
        return done

    # (the game's own lands: a land that came from a mod before - this one's, on an earlier run - is not one of them,
    # in the names as in the list the trials are run with)
    our_names = set()
    for m in ("apoc", "none"):
        r = parse_file(os.path.join(game, "data/globalmods/%s/data/landscapes.xml" % m))
        our_names |= set((l.findtext("name") or "").strip().lower() for l in r.findall("landscape")
                         if not any("data/modlands/" in (i.text or "") for i in l.iter("item")))
    ls_text = read(os.path.join(game, "data/globalmods/none/data/landscapes.xml")).replace("\r\n", "\n")
    ls_text = re.sub(r"[ \t]*<landscape>(?:(?!</landscape>).)*?data/modlands/.*?</landscape>[ \t]*\n?", "", ls_text, flags=re.S)
    head = ls_text[:ls_text.rindex("</landscapes>")]
    target = os.path.join(none, "data", "landscapes.xml")
    out = os.path.join(scratch, "pictures")
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(scratch, "logs"), exist_ok=True)
    OURS = "data/landscapes/texdefault.xml"
    dropped_kinds = {}

    def cover(defns, use):
        """the pairs of shape and look a land is seen made in before it counts as playing: the first shape in
        the first look, and every shape and every look that is the mod's own at least once.  (All of a land's
        files are read when the game starts; but only what a round is made from is really built - its models
        loaded, its placed things given their shields and actions - and the game's own looks are known.)"""
        shapes = [defns[0]] + [d for d in defns[1:] if d.startswith(space + "/") and d != defns[0]]
        looks_ = [use[0]] + [l for l in use[1:] if l.startswith(space + "/") and l != use[0]]
        return [(shapes[i % len(shapes)], looks_[i % len(looks_)]) for i in range(max(len(shapes), len(looks_)))]

    def entry_text(name, picture, defns, texs):
        return ("\t<landscape>\n\t\t<name>%s</name>\n\t\t<description></description>\n\t\t<picture>%s</picture>\n"
                "\t\t<weight>100</weight>\n\t\t<defn>\n%s\t\t</defn>\n\t\t<tex>\n%s\t\t</tex>\n\t</landscape>\n" % (
                    name, picture, "".join("\t\t\t<item>%s</item>\n" % d for d in defns),
                    "".join("\t\t\t<item>%s</item>\n" % t for t in texs)))

    def closure(item):
        seen, todo = set(), [item]
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            real = os.path.join(none, f)
            if not os.path.isfile(real):
                continue
            todo += re.findall(r"data/[^<>\"\n]+?\.xml", read(real))
        return seen

    results = []
    skipped = []
    own = []
    lands = parse_file(os.path.join(moddata, "landscapes.xml")).findall("landscape")
    for l in lands:
        name = (l.findtext("name") or "").strip()
        if name.lower() in our_names or (mod, name) in RETIRED_LANDS:
            skipped.append(name)
            continue
        defns = [resolve((i.text or "").strip()) or (i.text or "").strip() for i in l.findall("defn/item")]
        texs = [resolve((i.text or "").strip()) or (i.text or "").strip() for i in l.findall("tex/item")]
        if (defns or texs) and not any(x.startswith(space + "/") for x in defns + texs):
            # (nothing of the mod's in it: one of the game's own lands under the name an older version of the
            # game had for it - Scavenger Hunt's "icebergs1" is the game's Icebergs)
            own.append(name)
            continue
        r = {"name": name, "defns": defns, "texs": texs, "repairs": [], "result": None}
        was = before.get(name)
        if (was and was["result"] == "plays" and not was.get("looks_left_out")
                and all(list(c) in was.get("combos_played", []) for c in cover(defns, was["looks_kept"]))
                and not any(x in touched for item in defns + was["looks_kept"] for x in closure(item))):
            results.append(was)
            continue
        if was:
            r["repairs"] = list(was["repairs"])
        if not defns or not texs:
            r["result"] = "no shape or no look listed"
            results.append(r)
            continue
        looks = list(texs)
        left_out = []
        played = []
        tries = 0
        while tries < 40:
            use = looks if looks else [OURS]
            # (what has to be seen made: see cover())
            todo = [c for c in cover(defns, use) if list(c) not in played]
            if not todo:
                r["result"] = "plays" if looks else "plays with the game's default look"
                r["looks_kept"] = list(use)
                r["combos_played"] = played
                break
            shape, look = todo[0]
            tries += 1
            write(target, head + entry_text(name, "", defns, use) + "</landscapes>\n")
            log = os.path.join(scratch, "logs", "log_%s_%s_%02d.txt" % (mod, slug(name), tries))
            loaded = os.path.join(out, "loaded.png")
            if os.path.exists(loaded):
                os.replace(loaded, os.path.join(out, "old_%d.png" % int(time.time() * 1000)))
            logt, rc = run_game(binary, scratch, out, log, "%s,%s,1234,%s" % (name, look, shape), port)
            if "RESULT: OK" in logt and "[headless] landscape %s (shape %s, look %s," % (name, shape, look) in logt:
                pic = os.path.join(out, "land_%s_%s%s.png" % (mod, slug(name), "_%d" % len(played) if played else ""))
                if os.path.exists(loaded):
                    os.replace(loaded, pic)
                    r.setdefault("shot", pic)
                played.append([shape, look])
                continue
            after = logt[logt.find("'Start game'"):] if "'Start game'" in logt else logt
            said = re.findall(r"^[A-Za-z0-9 ]+ : ([^\n]*)", after, re.M)
            said += re.findall(r"^(ERROR: Landscape[^\n]*|Unknown object type[^\n]*|Only one movement[^\n]*)", after, re.M)
            pe = re.search(r"Parse Error, File:(\S+) Line:(\d+) Col:(\d+) Node:(\S*) Error:([^\n]*)", after)
            fixed = False
            # a tag the engine no longer knows
            if pe and pe.group(5).startswith("Unrecognised node"):
                real = os.path.realpath(pe.group(1))
                node = pe.group(4)
                if real.startswith(home + os.sep) and os.path.isfile(real):
                    try:
                        root_tag = parse_file(real).tag
                    except ET.ParseError:
                        root_tag = "?"
                    n = 0
                    for other in my_xml:
                        try:
                            if parse_file(other).tag == root_tag and drop_tag(other, node):
                                n += 1
                        except ET.ParseError:
                            pass
                    if n:
                        key = "<%s> under <%s>" % (node, root_tag)
                        dropped_kinds[key] = dropped_kinds.get(key, 0) + n
                        r["repairs"].append("dropped <%s> (no longer known) from %d files" % (node, n))
                        fixed = True
            # a thing of the mod's own game
            if not fixed:
                for s in said:
                    m = re.search(r'Failed to find (?:weapon|shield|accessory|parachute|battery|death action|removal action|'
                                  r'collision action|action)[^"]*"([^"]+)"', s)
                    if m:
                        done = drop_child_naming(">%s<" % m.group(1))
                        if done:
                            r["repairs"].append("%s is not in the Classic game: what names it went from %s" % (m.group(1), ", ".join(done)[:160]))
                            fixed = True
                            break
            # an object type / a second movement the engine does not take
            if not fixed and any("Unknown object type" in s for s in said):
                kind = [re.search(r"Unknown object type (\S+)", s) for s in said if "Unknown object type" in s][0].group(1)
                done = drop_child_naming("type='%s'" % kind) + drop_child_naming('type="%s"' % kind)
                if done:
                    r["repairs"].append("things of the kind \"%s\" went from %s" % (kind, ", ".join(done)[:160]))
                    fixed = True
            if not fixed and any("Only one movement" in s for s in said):
                done = []
                for real in my_xml:
                    text = read(real)
                    # (an object with two <movement>: the second goes)
                    def second(mm):
                        block = mm.group(0)
                        parts = list(re.finditer(r"[ \t]*<movement\b.*?</movement>[ \t]*\r?\n?", block, re.S))
                        if len(parts) < 2:
                            return block
                        for p in reversed(parts[1:]):
                            block = block[:p.start()] + block[p.end():]
                        return block
                    new_text = re.sub(r"<object\b(?:(?!<object\b).)*?</object>", second, text, flags=re.S)
                    if new_text != text:
                        write(real, new_text)
                        done.append(os.path.relpath(real, home).replace(os.sep, "/"))
                if done:
                    r["repairs"].append("a second movement of one thing went from %s" % ", ".join(done)[:160])
                    fixed = True
            # a size that is not a multiple of 32
            if not fixed and any("multiple of 32" in s for s in said):
                for d in defns:
                    real = os.path.join(none, d)
                    if not os.path.isfile(real):
                        continue
                    text = read(real)

                    def round32(mm):
                        return "%s%d%s" % (mm.group(1), max(32, int(mm.group(2)) // 32 * 32), mm.group(3))
                    new_text = re.sub(r"(<(?:landscapewidth|landscapeheight|arenawidth|arenaheight)>\s*)(\d+)(\s*<)", round32, text)
                    if new_text != text:
                        write(real, new_text)
                        r["repairs"].append("sizes rounded down to multiples of 32 in %s" % os.path.basename(d))
                        fixed = True
            # a file that is not where it is said to be
            if not fixed:
                msgs = [s for s in said if "does not exist" in s or "Failed to find" in s or "Failed to load" in s
                        or "Cannot" in s or "not found" in s.lower() or "Failed to open" in s]
                for s in msgs[:1]:
                    m = re.search(r'"([^"]+\.%s)"' % EXT, s, re.I) or re.search(r'(\S+\.%s)' % EXT, s, re.I)
                    if not m:
                        continue
                    want = m.group(1).replace("\\", "/")
                    tail = want.split("/data/")[-1] if "/data/" in want else (want[5:] if want.startswith("data/") else want)
                    new = resolve(tail) or resolve(os.path.basename(tail))
                    if not new or new.endswith(tail):
                        continue
                    changed = 0
                    for real in my_xml:
                        text = read(real)
                        new_text = text
                        for v in sorted(set([want, tail, "data/" + tail, os.path.basename(tail)]), key=len, reverse=True):
                            new_text = re.sub(r">(\s*)%s(\s*)<" % re.escape(v), lambda mm: ">" + mm.group(1) + new + mm.group(2) + "<", new_text)
                        if new_text != text:
                            write(real, new_text)
                            changed += 1
                    if changed:
                        r["repairs"].append("%s is %s today (%d files)" % (tail, new, changed))
                        fixed = True
            # the file the engine stopped at
            msg = (pe.group(0) if pe else None) or (said[-1] if said else "")
            bad = None
            for s in ([pe.group(1)] if pe else []) + said[::-1]:
                m = re.search(r"(data/[^\s\"]+?\.xml)", s.split("/globalmods/none/")[-1] if "/globalmods/none/" in s else s)
                if m:
                    bad = m.group(1)
                    break
            # one of the game's own files, asked for the way 40.x read it (a flock file where 44.3 expects a
            # list of sounds): the mod's files no longer ask for it
            if not fixed and bad and not bad.startswith(space + "/"):
                n = 0
                for real in my_xml:
                    text = read(real)
                    new_text = re.sub(r"[ \t]*<(\w+)>\s*%s\s*</\1>[ \t]*\r?\n?" % re.escape(bad), "", text)
                    if new_text != text:
                        write(real, new_text)
                        n += 1
                if n:
                    r["repairs"].append("%s of the game is not read the old way any more: no longer asked for (%d files)" % (bad, n))
                    fixed = True
            if fixed:
                continue
            dropped_look = None
            if bad and looks:
                for item in looks:
                    if bad == item or bad in closure(item):
                        dropped_look = item
                        break
            if dropped_look:
                short = re.sub(r"Parse Error, File:\S*/([^/ ]+) Line:\d+ Col:\d+ Node:(\S+) Error:", r"\1, <\2>: ", msg)
                left_out.append({"look": dropped_look, "why": (short + " | " + " / ".join(said[-3:])).replace(scratch, "")[:300]})
                looks = [x for x in looks if x != dropped_look]
                continue
            r["result"] = "stops: " + (msg or ("exit %s, no message" % rc)).replace(scratch, "")[:300]
            r["said"] = [s.replace(scratch, "") for s in said[-4:]]
            break
        r["looks_left_out"] = left_out
        if r["result"] is None:
            r["result"] = "stops: still not starting after %d tries" % tries
        results.append(r)
        print("  %-22s %s %s %s" % (name, r["result"][:100], ("| repairs: %d" % len(r["repairs"])) if r["repairs"] else "",
                                    ("| looks left out: %d of %d" % (len(left_out), len(texs))) if left_out else ""), flush=True)
    # (the list of the game's own lands, back)
    write(target, ls_text)
    json.dump({"mod": mod, "lands_in_mod": len(lands), "names_the_game_has": skipped,
               "the_games_own_lands_under_another_name": own, "events_dropped_before_trying": events_dropped,
               "actions_dropped_before_trying": actions_dropped, "placement_lists_unwrapped": unwrapped,
               "faces_painted_over": faces, "landmarks_taken_off": landmarks,
               "tried": results,
               "names_rewritten": renamed, "tags_dropped_everywhere": dropped_kinds, "water_sections_rewritten": water_rewritten,
               "texture_sets_added": sets_added},
              open(os.path.join(scratch, "lands_%s.json" % mod), "w"), indent=1)
    ok = [r for r in results if r["result"] == "plays"]
    ok2 = [r for r in results if r["result"].startswith("plays with")]
    print("%s: %d lands, %d names the game has, %d more are the game's own under another name, %d new: %d play with "
          "their own looks, %d with the game's default look, %d stop"
          % (mod, len(lands), len(skipped), len(own), len(results), len(ok), len(ok2), len(results) - len(ok) - len(ok2)))


def apply(game, scratch, mods):
    scratch = os.path.realpath(scratch)
    none_s = os.path.join(scratch, "data", "globalmods", "none")
    none_g = os.path.join(game, "data", "globalmods", "none")
    ls_path = os.path.join(none_g, "data", "landscapes.xml")
    ls = open(ls_path, "rb").read().decode("latin-1")
    have = set(n.strip() for n in re.findall(r"<name>([^<]*)</name>", ls))
    new_entries = ""
    total_files = total_bytes = 0
    for mod in mods:
        d = json.load(open(os.path.join(scratch, "lands_%s.json" % mod)))
        space = "data/modlands/%s" % mod
        need = set()

        def follow(f):
            todo = [f]
            while todo:
                x = todo.pop()
                if x in need or not x.startswith(space + "/"):
                    continue
                real = os.path.join(none_s, x)
                if not os.path.isfile(real):
                    continue
                need.add(x)
                low = x.lower()
                if low.endswith(".xml"):
                    todo += [m.strip() for m in re.findall(r">\s*(%s/[^<>\n]+?\.%s)\s*<" % (re.escape(space), EXT),
                                                           re.sub(r"<!--.*?-->", "", read(real), flags=re.S), re.I)]
                elif low.endswith((".txt", ".ase")):
                    # a model: the pictures it names, from its own folder (most lie beside it; some are
                    # another model's, "..\\ship\\hull.bmp")
                    for pic in model_pictures(real):
                        todo.append(os.path.normpath(os.path.join(os.path.dirname(x), pic)).replace(os.sep, "/"))
        n_lands = 0
        for r in d["tried"]:
            if not r["result"].startswith("plays"):
                continue
            name = r["name"]
            if (mod, name) in RETIRED_LANDS:
                continue
            if name in have:
                print("%s: the game has a land called %s already - left out" % (mod, name))
                continue
            if not any(x.startswith(space + "/") for x in r["defns"] + r["looks_kept"]):
                print("%s: %s is made of the game's own files only - one of the game's lands under an older name, left out"
                      % (mod, name))
                continue
            for f in r["defns"] + r["looks_kept"]:
                follow(f)
            new_entries += ("\t<landscape>\r\n\t\t<name>%s</name>\r\n\t\t<description></description>\r\n"
                            "\t\t<picture>modland-%s-%s.jpg</picture>\r\n\t\t<weight>100</weight>\r\n\t\t<defn>\r\n%s\t\t</defn>\r\n"
                            "\t\t<tex>\r\n%s\t\t</tex>\r\n\t</landscape>\r\n" % (
                                name, mod, slug(name), "".join("\t\t\t<item>%s</item>\r\n" % x for x in r["defns"]),
                                "".join("\t\t\t<item>%s</item>\r\n" % x for x in r["looks_kept"])))
            have.add(name)
            n_lands += 1
        size = 0
        for x in sorted(need):
            dst = os.path.join(none_g, x)
            # (the scratch itself as the game: only the list is written - to look at the lands there)
            if os.path.realpath(dst) != os.path.realpath(os.path.join(none_s, x)):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(none_s, x), dst)
            size += os.path.getsize(dst)
        total_files += len(need)
        total_bytes += size
        added = []
        papers = os.path.join(scratch, "papers", mod)
        if n_lands and os.path.isdir(papers) and os.path.realpath(none_g) != os.path.realpath(none_s):
            for f in sorted(os.listdir(papers)):
                os.makedirs(os.path.join(none_g, space), exist_ok=True)
                shutil.copyfile(os.path.join(papers, f), os.path.join(none_g, space, f))
                added.append(f)
        print("%s: %d lands, %d files (%.1f MB)%s" % (mod, n_lands, len(need), size / 1048576.0,
                                                     (", its papers: " + ", ".join(added)) if added else ""))
    k = ls.rindex("</landscapes>")
    open(ls_path, "wb").write((ls[:k] + new_entries + ls[k:]).encode("latin-1"))
    print("landscapes.xml: %d lands now; %d files, %.1f MB in all" % (len(re.findall(r"<landscape>", ls)) + new_entries.count("<landscape>"),
                                                                    total_files, total_bytes / 1048576.0))


def check(game):
    """the lands of the Classic list that came from mods, read without the game: every file they name - through
    every XML file - is there, written as it is named (a phone tells capitals from small letters); every weapon
    an event fires, every shield, parachute and action of a thing placed on the land is one the Classic game
    has.  These are the things the engine does not look at until they are wanted."""
    none = os.path.join(game, "data", "globalmods", "none")
    text = re.sub(r"<!--.*?-->", "", read(os.path.join(none, "data", "landscapes.xml")), flags=re.S)
    weapons, shields, chutes = classic_names(game, "Weapon"), classic_names(game, "Shield"), classic_names(game, "Parachute")

    def there(f):
        for base in (none, game):
            real = os.path.join(base, f)
            if os.path.isfile(real):
                # (as it is written: the directory's own list has to hold that very name)
                folder, leaf = os.path.split(real)
                return real if leaf in os.listdir(folder) and os.path.isdir(folder) else None
        return None
    lands = bad = files_seen = 0
    all_files = set()
    model_pics = set()
    for e in re.findall(r"<landscape>(.*?)</landscape>", text, re.S):
        items = [x.strip() for x in re.findall(r"<item>([^<]*)</item>", e)]
        if not any(x.startswith("data/modlands/") for x in items):
            continue
        name = re.search(r"<name>([^<]*)</name>", e).group(1).strip()
        lands += 1
        said = []
        seen, todo = set(), list(items)
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            real = there(f)
            if real is None:
                said.append("%s is not there" % f)
                continue
            low = f.lower()
            if low.endswith(".xml"):
                t = re.sub(r"<!--.*?-->", "", read(real), flags=re.S)
                todo += [m.strip() for m in re.findall(r">\s*(data/[^<>\n]+?\.%s)\s*<" % EXT, t, re.I)]
                if f.startswith("data/modlands/"):
                    for tag, have, what in (("weapon", weapons, "weapon"), ("removeaction", weapons, "weapon"),
                                            ("burnaction", weapons, "weapon"), ("collisionaction", weapons, "weapon"),
                                            ("shield", shields, "shield"), ("parachute", chutes, "parachute")):
                        for n in re.findall(r"<%s>\s*([^<]*?)\s*</%s>" % (tag, tag), t):
                            if n and n != "none" and n not in have:
                                said.append("%s: <%s> %s is not a %s of the Classic game" % (f, tag, n, what))
            elif low.endswith((".txt", ".ase")) and f.startswith("data/modlands/"):
                # a model: every picture it names is where it says, written as it says
                for pic in model_pictures(real):
                    want = os.path.normpath(os.path.join(os.path.dirname(f), pic)).replace(os.sep, "/")
                    if there(want) is None:
                        said.append("%s: its picture %s is not there" % (f, pic))
                    else:
                        model_pics.add(want)
        all_files |= set(x for x in seen if x.startswith("data/modlands/"))
        files_seen += len(seen)
        if said:
            bad += 1
            print("%-18s %d files, NOT WHOLE:" % (name, len(seen)))
            for line in sorted(set(said)):
                print("      " + line)
    # (and nothing lies in the mods' folders that no land asks for - but for the papers)
    spare = []
    for base, dirs, files in os.walk(os.path.join(none, "data", "modlands")):
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), none).replace(os.sep, "/")
            if rel not in all_files and rel.count("/") > 3:
                spare.append(rel)
    pictures_of_models = model_pics
    spare = [x for x in spare if x not in pictures_of_models]
    print("%d lands from mods read: %d whole, %d not; %d files of the mods asked for, %d pictures of their models, "
          "%d files nobody asks for%s" % (lands, lands - bad, bad, len(all_files), len(pictures_of_models - all_files), len(spare),
                                         (": " + ", ".join(spare[:8])) if spare else ""))
    return bad == 0


if __name__ == "__main__":
    if len(sys.argv) >= 7 and sys.argv[1] == "convert":
        convert(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6])
    elif len(sys.argv) >= 5 and sys.argv[1] == "apply":
        apply(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        sys.exit(0 if check(sys.argv[2]) else 1)
    elif len(sys.argv) == 4 and sys.argv[1] == "landmarks":
        report = os.path.join(sys.argv[2], "lands_%s.json" % sys.argv[3])
        found = json.load(open(report))
        did = drop_landmarks(os.path.join(sys.argv[2], "data", "globalmods", "none", "data", "modlands", sys.argv[3]))
        for line in did:
            print("  landmarks: %s" % line)
        if did:
            found["landmarks_taken_off"] = did
        json.dump(found, open(report, "w"), indent=1)
        print("%s: %d things done" % (sys.argv[3], len(did)))
    else:
        sys.exit(__doc__)
