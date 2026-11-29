Apocalypse 4.1 in Scorched3D for Android
----------------------------------------

This copy of the Apocalypse mod comes with the unofficial Android port of
Scorched3D.  It is the mod as it comes with Scorched3D 44.3, with three files
changed for the port (the changes are marked in the files with comments
that begin "Scorched3D for Android"):

data/tankais.xml
    Four computer players added: Moron, Shooter, Tosser and Chooser.  They
    aim like the players of these names in the classic game and use the
    mod's weapons.  The phone's menu uses them for its "Easy" and "Normal"
    games; the mod's own players (Cyborg, Pyro, Chemist, Shocker, Sniper)
    are its "Hard" ones.  The new players are not among those the mod's
    "Random" player is chosen from.

data/tankaiweaponsets.xml
    Two weapon sets added for them: WeaponSetBasic (Baby Missile, Missile,
    Baby Nuke) and WeaponSetMinimal (Baby Missile).

data/accessories.xml
    Accessories added at the end (the mod's own keep their numbers), each
    group under its comment.  "Twist Meteor" is the meteor of the phone
    game's "meteor shower" twist: the game fires it at random through a
    round with that twist; nobody can buy it.  Since version 14 of the
    port, ten things of the phone game's shop: Air Strike, Powder Kegs
    (and "Powder Keg Blast", which is what a keg does when it goes up),
    Big Shove, Magnet, Swapper, Weather Rocket, Spotter Drone, Lucky Charm
    and Insurance.  They are made of the game's building blocks, of a few
    new ones in the port's source, and of the port's own models, pictures
    and sounds.

    Also since version 14, how fifty of the mod's weapons look was
    changed, so that each can be told at a glance on a small screen: the
    models some of them fly as (a mirror ball for the Funky Bomb and The
    Travolta, a frog for the Bunny Bomb, a drill for the Bottomless Pit,
    a fat yellow bomb for the Fatman, and so on), their trails of smoke
    and flame, the textures and colours of their blasts.  What they do,
    what they cost and what they are called is as the mod has it.  A
    comment at the top of the file lists the weapons;
    tools/restyle_weapons.py in the port's source has every setting.

    Since version 15, thirteen more things of the phone game's shop: Time
    Bomb, Wind-up Mouse, Snowball, Bowling Ball, Fireworks, Thunder Cloud,
    Tornado, Freeze Bomb, Pillar, Supply Flare, Bounty, Anchor and Repair
    Bot - and what those and the phone game's twists need that nobody
    buys ("Time Bomb Blast", "Time Bomb Turn", "Thunder Cloud Turn",
    "Supply Crate Prize", "Frozen", "Wanted", "Twist Keg", "Twist Crate",
    "Twist Tornado", "Twist Bolt").  They are at the end of the file under
    their own comment (tools/add_v15_items.py in the port's source).

    Also since version 15, six of the mod's own weapons - Sat. Strike,
    Volcano, Hornet Nest, Shotgun, EMP Grenade and Wall Of Dirt - are sold
    in the classic game as well.  That is a copy in the classic game's
    files (globalmods/none/data/apoc-weapons.txt says what was copied);
    nothing of the mod was changed for it.  Since version 23 six more are
    sold there in the same way: Self Destruct, Mirror Shield, Earthquake,
    Meteor Shower, Lightning Strike and Lightning Storm.

    Since version 23, six weapons made after those of three other mods
    for older versions of Scorched3D - RPG (Operation: Scorched), Roller
    MIRV, Roller Pit, Angry Mole and Inferno Cage (ShockMod), Infiltrator
    (Scavenger Hunt) - at the end of the file under their own comment
    (tools/add_v23_items.py in the port's source).  The classic game has
    the same six.  They are written anew, of the game's building blocks
    and one new one in the port's source; what is those mods' about them,
    whose work the mods are and under which terms the six are passed on
    is in globalmods/none/data/mod-weapons.txt, where their models,
    pictures and sound are as well.

Nothing else of the mod was changed.  How its games are played on the
phone - a hit takes off as much as its blast is big, tanks have half as
much life again, and before every round each tank's shop sells a
selection of the mod's things, sorted by the mod's own arms levels - is
the game's doing (its options), not a change to the mod.  The mod is the
work of its authors
(authors.txt) and stays under its licence (license.txt, Creative Commons
Attribution-ShareAlike 3.0); so do these changes - but for the six
weapons after other mods, for which see mod-weapons.txt.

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
