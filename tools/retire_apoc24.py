#!/usr/bin/env python3
# Version 24 of the phone game has one game, the classic game: the Apocalypse
# mod's own game, which the app had beside it up to version 23, is gone, and
# the mod's folder (globalmods/apoc) is no longer packed into the app
# (tools/build_apk.py leaves it out; tools/removed_files.txt has its files,
# so that a phone that had them loses them).  The folder stays in the port's
# source: what the classic game has of the mod was copied from it, by
# tools/import_mod_lands.py's forerunner for the lands (version 17),
# tools/import_apoc_weapons.py and import_apoc_weapons23.py for twelve
# weapons, tools/import_apoc_twists24.py for two twists.
#
# This tool does what is left to do in the classic game's data:
#   - the note the port kept in the mod's folder, readme-android.txt, is
#     copied beside the classic game's data as apoc-readme-android.txt, with
#     a section added that says what became of the mod in version 24 (the
#     mod's authors.txt and license.txt are put there by
#     import_apoc_twists24.py, as apoc-authors.txt and apoc-license.txt);
#   - apoc-weapons.txt no longer says that the app has the mod whole.
# Run again, it changes nothing.
# Usage: retire_apoc24.py <globalmods dir>
import os, sys

base = sys.argv[1]
APOC, NONE = base + '/apoc', base + '/none'
MARK = b'Version 24: the mod\'s game is no longer in the app'

SECTION = """

Version 24: the mod's game is no longer in the app
--------------------------------------------------

Up to version 23 of Scorched3D for Android this file stood in the mod's own
folder, globalmods/apoc, and the app had the mod whole, as its second game
beside the classic game.  Version 24 has one game, the classic game.  The
mod's folder is not part of the app any more (it is still in the port's
source: everything named below was copied from it).  This file, the mod's
authors.txt and its license.txt are kept beside the classic game's data as
apoc-readme-android.txt, apoc-authors.txt and apoc-license.txt, because much
of the mod is part of that game:

  - twenty-six lands: Mountains, Big Hill, Donut Hills, Apoc City, World
    Map, USA, Maze, Volcano, Pillars, Colosseum, Ruffles, Bullseye, Plateau,
    Castle, Moon, Pyramids, Weathered, Hex Isle, Two Towers, Craters,
    Pyramids 2, Desert Mesa, Terraces, Steppes, Nexus Canyon and Arizona
    Islands - with their buildings, trees, looks, sounds and events.  Their
    files were moved from the mod's folder to the classic game's in version
    17 of the port (the mod found them there as well), the lands were
    entered in the classic game's landscapes.xml, and what they set off -
    what a building does when it burns or falls - in its accessories.xml.
    Nothing of that data was changed.  One rule of the game about it is new
    in version 24 (the port's source, common/actions/Napalm.cpp): a building
    loses a third of its life to every fire that sets it alight.  With the
    data as it is a building's own fire set it alight again and again for a
    few tenths of a point each time, and a turn in a town could last
    minutes;
  - twelve weapons of the shop, and two twists of a round with the six
    weapons one of them needs: see apoc-weapons.txt.

All of that is the work of the mod's authors and under the mod's licence.

What went with the mod's game: the rest of its shop (some forty things), its
computer players Pyro, Chemist, Shocker and Sniper, the looks with buildings
that thirteen of the classic game's older lands had in the mod's games, and
what this file says was added to the mod's files for the phone - the classic
game has its own copies of all of that.
"""

src = open(APOC + '/readme-android.txt', 'rb').read()
assert b'\r\n' in src
dst_path = NONE + '/data/apoc-readme-android.txt'
if os.path.exists(dst_path) and MARK in open(dst_path, 'rb').read():
    print('already there:', dst_path)
else:
    section = SECTION.encode('ascii').replace(b'\n', b'\r\n')
    open(dst_path, 'wb').write(src.rstrip(b'\r\n') + section)
    print('written:', dst_path)

note_path = NONE + '/data/apoc-weapons.txt'
note = open(note_path, 'rb').read()
old = b'weapons that come from the Apocalypse mod (which this app also has, whole, as\nits second game):'
new = b'weapons that come from the Apocalypse mod (which this app had, whole, as its\nsecond game up to version 23):'
if old in note:
    open(note_path, 'wb').write(note.replace(old, new))
    print('changed:', note_path)
else:
    assert new in note, note_path
    print('already there:', note_path)
