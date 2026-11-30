# Scorched3D for Android (unofficial port)

An Android port of [Scorched3D](https://github.com/bberberov/scorched3d) 44.3 with
touch controls and a phone-sized UI.  Scorched3D is released under the GNU GPL v2,
and so is this port.  A few things in this archive came from elsewhere and keep
their own licences: what the game has of the Apocalypse mod - twenty-six
lands, twelve weapons, two twists (Creative Commons Attribution-ShareAlike
3.0; the mod's own game was part of the app up to version 23) - and, since
version 19, the lands of three older mods - ShockMod (Creative Commons
Attribution-ShareAlike 2.0), Scavenger Hunt and Operation: Scorched (both
GPL) - with, since version 23, six weapons made after theirs; and, since
version 26, ten lands of a fourth, Toy Box (Creative Commons
Attribution-ShareAlike 2.0).  The game's
*Credits* screen names them, and their own licence and credit files lie
beside them (`game/data/globalmods/none/data/modlands/`; one folder up
`mod-weapons.txt` and, for the Apocalypse mod, `apoc-weapons.txt`,
`apoc-authors.txt`, `apoc-license.txt` and `apoc-readme-android.txt`).

* `Scorched3D-44.3-mobile.31-arm64.apk` - the game, for 64-bit ARM phones and
  tablets (arm64-v8a) running Android 7.0 or newer.  It is a native app (C++,
  OpenGL ES through a NativeActivity): no WebView, no Java code.
* this archive - everything needed to rebuild it.

**Version 31**

Settings → Music playback style offers Original (default for new installs and updates) and Reordered (the v30 behavior). The choice also appears on the Sound tab and is saved on the device.

**Version 30**
- Tank models are sorted A–Z. Maps are sorted A–Z in each player-count section, including maps with randomized terrain.

Tank thumbnails and enlarged previews turn 180 degrees from their previous angle.

**Version 29**

The Land picker labels the restricted map group “For 4 or more tanks only”.

**Version 28**

The Profile roster lists all 250 named tanks at Low, Medium, and Max detail. Cannon and Tiger II are both available in free-for-all. In team games, Cannon belongs to the Red team and Tiger II belongs to the Blue team. Version 28 uses the same game protocol and save format as version 27.

**Version 27**

* Panther's Tank Pack 1.2 adds 149 playable models. Choose one in **Profile** at any tank detail setting. At maximum tank detail, the roster has 248 playable models. The original credits are bundled with the models.
* Tapping a tank opens a larger rotating view. Tapping a map opens its picture, including when hosting a multiplayer game. **Confirm** applies the choice. **Cancel** or Android Back returns to the same spot in the list.
* Airfield 2, cbx550f, me and RGBY have been removed. The map picker offers 79 named maps plus **Any land**.
* Multiplayer requires version 27 on both devices. Profiles, campaign progress and version 26 solo saves carry over. A save on a removed map resumes on an available map.

The Linux test build opened all 149 added models in the large preview, checked selection at each detail level, and exercised map and tank confirmation in portrait and landscape. A target-practice match loaded Pumpkin Chunker and fired its pumpkin projectile.

> **Testing history through version 26.** The APK was built and checked without an Android device: the code
> is cross-compiled with a reconstructed NDK toolchain, the Android-specific code
> runs against a mocked Android on Linux, and the APK files are checked with
> Android's own resource parsers and signature rules.  Versions 5, 10, 11,
> 12, 13, 14, 15 and 23 were played on a real phone (version 23's turn
> that did not end came with a picture taken on one), and what was said
> about them - and about versions 16 to 22 - shaped versions 6, 11, 12, 13,
> 14, 15, 16, 18, 19, 20, 21, 22, 23 and 24.  What is new in versions 18 to
> 26 - the
> two modes, giant tanks as the rule, a game with only a hoop by the gun
> to aim by, the free view, the lands' pictures, the campaign with giant
> tanks, twenty-nine lands from three old mods, the game as a picture
> behind its cards, the land drawn in a handful of calls, a tank whose
> power no longer goes with its life, twelve more weapons, one game
> where there were two, two more twists, a town whose fires end, two
> rows that say in small print what they choose, computer players that
> get at a tank behind a shield, ten lands from a fourth mod, a frame
> rate that only Battery Saver lowers, a tank out of the game in the
> icon - was
> played on Linux with scripted fingers (also under AddressSanitizer, which looks as well
> at what every draw call hands the graphics driver) and on the mocked
> Android only, not on a phone: how hard aiming by eye at giant tanks is,
> how the free view feels under real fingers, and whether the campaign's
> stops are as hard as they should be that way - they were set with a
> scripted player that works its aim out, not with people - is for a
> phone to tell.  So is the reason for much of versions 20 and 21:
> whether the game runs cooler.  What it does less of was measured, on
> Linux; how warm a phone gets was not.  **Version 15 stopped once on the phone**, in the
> first picture of a round in the cavern.  The note it left gave the place,
> and with that the cause was found: an old fault of the game's own that
> made the graphics driver read far past the end of an array (see *New in
> version 16*).  It is mended, and the same wrong read is now caught on
> Linux, where the unmended game shows it with the phone's own call stack.
> It is probably also what stopped version 13 once ("when I won and got to
> the third round"); that cannot be shown.  **The move from Bluetooth onto
> Wi-Fi Direct has only ever run between two simulated phones**: the part
> that carries the game is tested hard (see *New in version 15*), the part
> that asks Android for a Wi-Fi Direct group and joins it by name has
> never met a real Android.  If it does not work on a phone the game stays
> on Bluetooth, as it would have been without it.
> `adb logcat -s Scorched3D` shows what the game prints.

**New in version 26** - six answers: the computer players get at a tank behind a shield, only Battery Saver slows the picture, ten more lands, a campaign's end that promises nothing, words that fit - and a tank out of the game in the icon

Six things had been found on the way through the versions and left for
the phone to decide.  Asked for all at once ("What are you waiting on
me for"), they were answered all at once:

> 1. Fix it
> 2. Only keep battery saver
> 3. Add it
> 4. Keep it out
> 5. Just remove that for now
> 6. Fix it
>
> Also change the icon to a 3d model from the game, you could give me
> options to choose from before you do
>
> Refrain from unnecessary test checking, only test the things you
> change or add

* **1. The computer players and a tank behind a shield.**  In a
  *Standard* game a computer player that lobbed at a tank with a shield
  up never thought itself close enough for anything but its small
  weapon (see *New in version 23*: the shot it works out ends on the
  shield, with giant tanks that is 12 from the tank, and close was
  under 10).  Close is counted from the shield's edge now: a shot that
  ends on the shield is as close as a shot can come, and the tank
  behind it gets what beats a shield - a digger, napalm, a big blast.
  One thing beside it: where the PC game gives the lob up when it has
  nothing of that kind left, the small weapon is thrown, as it was all
  along - a computer player with a poor shop would otherwise have
  nothing to lob at any shield.  For a shield that throws shots back
  nothing changes.  The test: three hard computer players and the
  player, every tank behind a Heavy Shield.  With version 25's binary
  they called 1 lob close and 27 far and fired the Baby Missile 41
  times and a Hot Napalm once; nobody was destroyed.  With this one: 44
  close and none far; their nine Hot Napalms went in the first four
  turns, their three Inferno Cages after them, then their Missiles, and
  the Baby Missile when nothing else was left - and two tanks were
  gone, the player's to the Inferno Cage of the fourth turn.  It makes
  every *Standard* game with shields in it harder, the campaign's stops
  included, as was said when it was asked.
  (`server/tankai/TankAICurrentMove.cpp`.)
* **2. Only Battery Saver lowers the frame rate.**  Three things used
  to: a picture in which nothing moved and that nobody touched was
  drawn 30 times a second after a moment and 15 after half a minute;
  a phone that Android called hot was held to 30 and a hotter one to
  20; and Battery Saver, to 30.  The first two are gone.  The picture
  is drawn at the rate chosen in *Settings* (*Frame rate*: 30, 60 or
  all the screen has) whatever it shows and whether anybody touches it
  or not; the row *Idle frame rate* went out of *Settings* with the
  thing it set, and a `display.xml` that still has the number is simply
  not asked for it.  What is kept is the phone's Battery Saver - and
  Android's own battery mode for one game (the Game Dashboard's), which
  is the same wish put another way and was not among the things asked
  about.  Not touched either, because they are not the app lowering the
  rate by itself: the 30 frames of the *Battery* kind of graphics,
  which is chosen; and the one still picture behind a card that covers
  the game (version 20), where nothing moves that the card does not
  hide.  (`client/touch/FramePacing.cpp`;
  `platform/android/android_backend.c`.)
* **3. Ten lands from Toy Box; 4. Jdog stays out.**  Toy Box 4.01 by
  Brain Damage had been converted with the other mods and waited: *Sunken*,
  *Merged Islands*, *Alps*, *Rippled Surface*, *Europe*, *Atoll*,
  *RGBY*, *Maya Pyramid*, *Hell Cave* and *Swamp* - land, water and
  sky, no buildings and no figures; some in looks of the mod's own
  (winter, summer, thunder, a black night, eight-bit colours).  The
  mod's credits put what its lands use under Creative Commons
  Attribution-ShareAlike 2.0 (I am not a lawyer; the licence and the
  credits are packed beside the lands, as the other mods' are).  One
  event went in the conversion, a "Meteor Strike" that fired a weapon
  of the mod's own game.  The game has 83 lands now, 39 of them from
  four mods; *Credits* says so, and the list of lands has a picture of
  each, taken from the game like the others.  Two of the mod's file
  names have a blank in them ("maya pyramid.bmp", a folder "8 bit are
  enought"): the tool that packs the APK took no such name until now;
  it does (the list of files a phone unpacks is cut at each line's
  last blank; the first start on the mocked Android unpacks them).
  Jdog's seventeen lands stay out: the mod names no licence.
  (`tools/import_mod_lands.py apply`, `tools/land_pictures.py`.)
* **5. The campaign's end promises nothing.**  The card of the last
  stop, won for the first time, said "That was the last stop of the
  tour: the league is yours. A second tour is still being built."  The
  second sentence is gone.
* **6. Words that fit.**  With *Size of everything* at its largest on
  an upright phone two words of *Their skill* were drawn cut short,
  "Targets" and "Normal" (found for version 25).  A row of choices
  whose widest word does not fit its box is drawn in smaller letters
  now, the whole row in one size, down to 12 where 16 is the rule; only
  below that would a word be cut.  (`MobileUi::fitSize`; the *Play*
  screen's rows and the host's.)
* **The icon has a tank out of the game.**  The tank of the icon was
  worked out for it (version 19) and was none of the game's.  One of
  the game's own models stands on the island now - the LAV-25, picked
  from six that were shown.  `tools/icon_model.py` reads the model as
  the game does (its MilkShape or ASE file and its textures), raises
  the gun the way the game raises a tank's and draws it with the icon
  scene's camera, sun and shadows; the island takes the model's
  shadow.  The flash at the muzzle went with the old tank.  The
  one-colour layer for themed icons is the model's outline.  Not among
  the six: the models that are somebody's figure or machine from a
  film, a game or television, and three with a national cross on their
  skins.  (`tools/make_icons.py`: `MODEL`.)
* **A game version of its own again.**  Version 25 had kept version
  24's, because it changed nothing of the game.  This one changes how
  the computer players choose and what lands there are: its game
  version is "ew-m26".  A phone with it and a phone with 24 or 25 are
  turned away from each other with the line about different versions,
  and a game that 24 or 25 saved is not offered after the update - as
  with every version that changed the game.  The note beside the mods'
  weapons (`mod-weapons.txt`) that still spoke of "both games' shops"
  speaks of the one game now; version 25 had to leave it, since any
  changed data file would have been sent between a 24 and a 25.

**New in version 25** - two rows say what they choose: a sentence each under *Mode* and under *Twists*; and a version that changes nothing of the game plays with the one before it

This version is the answer to a question about version 24 and to what
came after the answer.  The question: "what does standard vs easy mode
change?"  Then: "make it into a simple sentence let me pick before we
can put it in the settings to describe" - and: "same with twist events".
Four sentences were offered for each row, and the phone picked:

* ***Mode*** - **"Standard: giant tanks, an aim hoop. Easy: smaller tanks,
  an aim line."**  (Not picked: "Easy adds an aim line and makes the
  tanks smaller."; "Easy: smaller tanks, and a line shows your shot's
  arc."; and a line for each choice, shown for the one that is chosen -
  "Giant tanks. A hoop to aim through." / "Smaller tanks. A line along
  your shot's arc.")
* ***Twists*** - **"A random event changes the rules each round."**  (Not
  picked: "A random surprise every round: meteors, low gravity and
  more."; "Every round gets a twist, like Gold rush or Doomsday.";
  "Each round, one of 19 surprises shakes things up.")

What was done with them:

* **Where they stand.**  On the *Play* screen and on the host's page of
  *Play with Friends* - the two places that have the two rows - in the
  small print of the lines under the rows of *Settings* (size 13, the
  colour of hints).  On an upright screen each stands under its row's
  name, as in *Settings*, and the choices under it; the sentence about
  the modes takes two lines there and breaks where its first sentence
  ends ("Standard: giant tanks, an aim hoop." / "Easy: smaller tanks, an
  aim line.").  On a screen on its side the names have a column a third
  of the card wide, 233 units - too narrow for either sentence (570 units
  the one, 388 the other) - so the row stays as it is and the line
  stands under the whole of it, from the name's edge.  Where the twists
  cannot be chosen (*Targets*) their line is paler, as their row is.
  Version 18 had a line under *Mode* that said what the chosen mode is,
  and version 19 took it away with the rest of the small print; these
  two are back because they were asked for, and say what was asked.
  (`MobileUi::smallPrint` and `MobileScreen::choiceRow` in
  `client/touch/MobileUi.cpp`; the sentences are `MobileGame::modeHint`
  and `twistsHint`, one place for both pages; the pages are
  `MobileHome.cpp` and `MobileNetDialog.cpp`.)
* **The room they take.**  *Play* on a phone on its side: seven rows of
  54 units and two lines of 17 are 412 of the 414 the card has at a
  phone's height, so nothing there is smaller than it was; on a lower
  screen (a bar at the bottom, a bigger *Size of everything*) the rows
  stand closer before the list rolls, as they did.  The host's page on
  a phone on its side had fitted its nine rows by standing them 46.7
  apart; they stand 43 apart now and their boxes are 40 high where they
  were 42 - as low as they could be before, on a lower screen, and no
  lower - so that all nine rows are still in view without rolling.
  Upright, both pages are three lines of small print longer (50 units);
  the host's page still fits a phone's screen whole.
* **Nothing of the game changed, and the app knows it.**  Every version
  up to now changed the game - its rules or its data - so every version
  turned away a phone that had another, and did not offer a game that
  an older one had saved.  This version changes two screens.  The
  game's version therefore stays "ew-m24" (`ScorchedGameVersion`): **a
  phone with version 24 and a phone with version 25 play in one game**,
  whichever of them hosts, and **version 25 takes up the game that
  version 24 saved** - *Continue* is there after the update.  The app's
  own number is a thing of its own now (`ScorchedPortVersion`, "25"):
  *Credits* shows it, and a problem report begins with it.  No file of
  the game's data was touched: the APK's 2,153 game files are version
  24's byte for byte.  (That is also why `mod-weapons.txt` - a note
  beside the data, shown nowhere in the game - still says "both games'
  shops".  Phones that meet in a game compare their data files, and a
  file that differed would be sent from the one to the other.  It waits
  for a version that changes the game.)
* **Found on the way, and left as it is:** with *Size of everything* at
  its largest (130%) on an upright phone, two words of the row *Their
  skill* do not fit their boxes and are drawn cut short ("Targe...",
  "Norm..."): five boxes share 461 units there.  Version 24 does the
  same - the tests' log says so of both - and this version does not
  change it: it was not asked for, and it is for the phone to say
  whether it matters.

**New in version 24** - one game: the Apocalypse game is gone, and two twists are made of it; a town's fires burn out; a turn that does not end is stopped; "Devices playing"

This version is the answer to: "we could make the meteor and lightning
events in classic a twist instead, how about that? and it would be more
balanced. same with the tank deaths, that could be its own twist, like
reactive deaths in one twist. so do that.  then remove apocalypse from
the game after you implement those, so there is no more choice between
classic and apocalypse because it will always be classic.  change the
wording of phone splaying to devices playing" - and to a second message
that came with a picture of a town under a grey sky, two red noughts in
the air over it: "I used meteor shower and something kept getting damaged
at 0 so it didn't end".

* **The turn that did not end.**  It was not the Meteor Shower: it was
  fire in a town.  Every building of the town lands (Apoc City and the
  other lands with houses on them) has a small fire of its own - what
  the mod's data calls its `burnaction`, set off when a fire reaches the
  building.  That small fire reaches the building too, two seconds
  later; it took a few tenths of the building's life (the game writes
  what a thing loses over it in red, to the whole number: "0") and set
  the building's fire off again.  And again: a building has a life of 50
  to 100.  A farm standing alone burnt some ninety times; in the middle
  of the town, where each fire reaches the neighbours as well, the
  offices burnt two and three hundred times each.  Played again as in the
  picture - Apoc City in its stormy look, a round of Twisters, a Meteor
  Shower - the shots of the first turn went on for 4 minutes 15 seconds
  and those of the second for 3 minutes 37; a later one was not over when
  the test gave up.  Any fire in a town did it (a Baby Missile on the
  petrol station: 3,313 fires in one turn).  The data is the mod's as it
  came, and so is the game's code for fire: the PC game does the same.

  **Mended:** a thing with a fire of its own loses **a third of its life
  to every fire that sets it alight** (`common/actions/Napalm.cpp`).  So
  a building is down at the third fire, about six seconds after it
  caught - it still burns down, as it always did in the end, and its fire
  still reaches the houses beside it - and since nothing has a fire more
  than three times, the fires of a turn end.  The same six turns now
  took 32, 28, 28, 42, 28 and 28 seconds, of which a Meteor Shower by itself is some
  thirty; 58 fires of buildings in the whole game where one
  turn had had 1,600.

  **And a turn's shots get a minute and a half.**  What a shot sets off
  may set off more, and a land's data can make a circle of that - this
  was one; the game waited for as long as anything went on.  Now what is
  still going on 90 seconds after a turn's shots were fired is taken
  away, on every phone of the game at the same moment, a line says
  "Turn stopped: It went on for too long.  The game goes on.", and the
  next turn begins (`ServerTurns.cpp`, `ServerStateFinishWait.cpp`, a
  new kind of `AdminSimAction`).  The game has always done that to a
  single thing that goes on for thirty seconds; this is the same for
  the turn as a whole.  The longest turn of all the tests of this
  version took 42 seconds.  Tested with the old fires
  switched back on and the limit at 40 seconds: two of the six turns were stopped, on the game's side and on the phone's in the same moment, and the game went on through all six.
* **Doomsday** - the first of the two twists.  The lands of the game
  have meteors (the hellish and the lunar looks) and lightning (the
  stormy ones) that hurt nobody.  In the Apocalypse game the same
  events hurt: its meteors had a blast of half strength and dug a
  crater, its bolts stung what they passed.  In a round of *Doomsday*
  **every land has both, and they are the mod's**: five meteors come
  down together somewhere on the land every 10 to 25 seconds - a blast
  of 4 each, which takes up to 25 from a tank it lands on - and a bolt
  every 3 to 15 seconds, which takes 10 for every piece of it that
  passes a tank (one or two pieces, when a bolt comes down beside one).
  They come while everybody aims as well as while the shots fly, and not
  before the first tank is on the land.  A land that has meteors or
  lightning of its own keeps its own, as often as it has them - they are
  the ones that hurt for that round.  Nobody is credited with what they
  do.  One number is not the mod's: its bolt took half a point a piece,
  which the game's rule for lightning (two fifths of it) made a fifth of
  a point - nothing anybody would have noticed.  A twist that says its
  lightning hurts has to hurt.
  It is not the twist *Meteor shower* (bigger meteors, more often, that
  go for the tanks) nor *Thunderstorm* (one sure bolt on one tank as
  every turn begins); those are as they were.
* **Reactive deaths** - the second.  A destroyed tank goes off as
  something: in the game as it is, a Baby Nuke every other time, else a
  Nuke, a Ton Of Dirt, a Heavy Riot Bomb, a Funky Bomb, a Dirt Charge or
  a harmless beam of light.  The Apocalypse game had another list, and
  in a round of *Reactive deaths* that list is used: an **Acid Blast**,
  the Tank Explosion (a crater and nine fire bombs) or a Heavy Riot
  Bomb (one time in seven each), a Nuke or a Ton Of Dirt (one in ten
  each), a Funky Bomb, a Dirt Charge or the beam (one in fourteen each),
  a **Fatman** (a blast of 24: 75 and 110 from the tank next to it in
  two tests), an **EMP Missile** (hard on shields: 25 from a tank
  without one), a **Landscaper** (a crater of 26 that hurts nobody -
  the fall into it took 27 and 75), **Quicksand** (one in twenty-eight
  each) or a **Gas Grenade** (one in forty-two: a cloud that reaches 60
  and took 98 from a tank in the middle of it).  Whoever destroyed
  the tank is credited with what it does.  The six in bold type were
  not in the game: they are weapons of the mod's shop, copied as they
  are, and **nobody can buy them** here - they only go off where a tank
  was.
  Where the mod's list names something the game has under the same name,
  it is the game's own that goes off.
  `tools/import_apoc_twists24.py` copied the nine parts, two sets of
  pictures of a cloud and eleven files; `apoc-weapons.txt` in the game's
  data (`game/data/globalmods/none/data/`) lists them.  They are the
  mod's authors' work under the mod's licence (Creative Commons
  Attribution-ShareAlike 3.0).
  With the two there are nineteen twists.
* **One game.**  The choice of *Classic* or *Apocalypse* is gone: from
  the *Play* page, whose first row it was, and from the host's page of
  *Play with Friends*, where the land has the row now.  Every game is
  the game that was called Classic - which has the mod's twenty-six
  lands (since version 17), twelve of its weapons (versions 15 and 23)
  and now the two twists.  The list of who is in says "A game with
  twists." where it said "A Classic game, with twists."  A profile that
  had the Apocalypse game set up finds the game there is, with the land
  that was last chosen for it; the four lines an older version kept for
  the choice are dropped when the profile is next written.  A game
  version 23 saved by itself is not offered to go on with, as after
  every update.
  The mod's folder (`game/data/globalmods/apoc`, 200 files, 6.4 MB) is
  **no longer in the app**: `tools/build_apk.py` leaves it out, and
  `tools/removed_files.txt` has its files, so a phone that had version
  23 loses them at the first start (the APK is 1.7 MB smaller).
  The mod's `authors.txt` and `license.txt` and the port's own note
  about what it had changed in the mod are kept beside the game's data,
  as `apoc-authors.txt`, `apoc-license.txt` and
  `apoc-readme-android.txt`; the *Credits* screen says what of the mod
  is in the game.  In the source the folder stays where it was: it is
  what the copies were made from.
  **What went with the mod's game** - none of it was asked to be kept:
  the forty-four things only its shop sold (the doomsday machines from
  the MOAB to the Strangelove, napalm and fire in seven kinds, acid in
  three, the machine gun, the Frag Grenade, the Bunny Bomb, two kinds of
  armour and two more shields ...; five of them still go off where a
  tank dies in a round of *Reactive deaths*); its computer players Pyro, Chemist, Shocker
  and Sniper; the looks with buildings that thirteen of the older lands
  had in its games, and three looks only it used; its higher prices and
  prize money; and the four things its tanks started with that never
  ran out.  The line at the campaign's end no longer promises a second
  tour through the mod's lands - only a second tour.
* **Devices playing.**  The row on the host's page that was called
  *Phones playing* is *Devices playing*, and the other lines of *Play
  with Friends* say "device" where they said "phone": "On the other
  devices: Play with Friends, then Join a game.", "they find this device
  in the list", "accept the invitation on that device", "This device and
  the one hosting the game have different versions of the game." and
  the like - sixteen lines in all.  (*Settings* still has a preset called
  *Phone* and a few lines that say "phone"; they were not asked about.)
* **Smaller things.**  The tips at the loading screen: the one about
  the two games is gone, the two about the mod's weapons and lands are
  rewritten, three are new (the two twists, a building on fire).  The shop's words for the mod's
  own things are gone with its shop.  The tests of the Apocalypse game
  - thirty-one scripts - are gone from `tests/`; `tests/tools/` no
  longer writes any.

**New in version 23** - twelve more weapons: six of Apocalypse's in the Classic shop, six after three old mods in both games; the gate is the one aim mark

This version is the answer to: "add those 6 new stuff from apocalyse, and
the 6 new stuff from the mods.  remove the other aim mark options in the
settings, gate is the default for normal.  is there anything else new
that apocalyse has that classic doesnt? lands? twists? events? answer
this first"

* **The question first.**  Besides its weapons the Apocalypse game has
  next to nothing that the Classic game has not:
  no land of its own - all forty are in the Classic list by name since
  version 17, though thirteen of the older ones (the plain hills,
  islands, the cavern, Arizona, the glaciers ...) carry buildings and
  more looks there, and three looks are used by Apocalypse only (night,
  and two with towns);
  the same seventeen twists; the same five events on its lands - but
  its meteors and its lightning hurt (a meteor: a blast of half
  strength and a crater; a bolt: half strength within 4), where the
  Classic game's are a show; other deaths for a tank; and four computer
  players of its own - Pyro, Chemist, Shocker and Sniper, who differ in
  what they like to fire.  None of that was moved: it was asked about,
  not asked for.
* **Six more of Apocalypse's weapons in the Classic shop** - of the
  fifty-one things only the mod's shop sold, the six that do something
  nothing in the Classic game did (version 15 brought the first six).
  They are the mod's own, copied as they are, at Classic prices:

  | | | |
  |---|---|---|
  | Self Destruct | 15,000 | Blows your own tank up - a blast of 48 round it, a crater, burning shrapnel.  For the tank that is lost anyway and has company. |
  | Mirror Shield | 2 for 7,000 | Stops lasers at its edge, and takes 5 of anything else.  With another shield in the tank it has to be raised by hand (the list behind your health): the defences that go up by themselves take the strongest shield you have, and this is the weakest there is. |
  | Earthquake | 45,000 | Somewhere near the middle of the land: six pulses that reach 128 - most of the map, your own tank included - and a fissure to the nearest tank within 50.  What it takes goes by where it happens to be: in one test 125 from the tank the fissure went for and under 10 from two far off, in another a quarter to three quarters of a life from each of five. |
  | Meteor Shower | 40,000 | Eight clusters of burning meteors from a cloud somewhere over the land - forty-eight in all, blasts of 10 to 18 - that go for tanks within 50 and scatter fire. |
  | Lightning Strike | 2 for 8,000 | Two bolts out of a cloud somewhere over the land, each bent toward a tank within 40 if there is one: a column of blasts from the cloud to the ground.  14 from the tank one came down beside, in the test. |
  | Lightning Storm | 30,000 | The same from a line of clouds: twelve bolts. |

  The last four **cannot be aimed**: the gun's turn, barrel and power do
  not count, the game draws no aim mark for them and the spotter says
  nothing afterwards.  `tools/import_apoc_weapons23.py` copied the
  twenty-two parts and fourteen files; `apoc-weapons.txt` in the
  classic game's data (`game/data/globalmods/none/data/`) lists them.  They are the mod's authors' work
  under the mod's licence (Creative Commons Attribution-ShareAlike 3.0),
  as the first six are.
* **Six weapons after three old mods, in both games** - of the 150
  things ShockMod, Scavenger Hunt and Operation: Scorched sold (the mods
  twenty-nine of the Classic lands come from), the six that do something
  neither game did (one of them, the Infiltrator, was not sold there:
  it happened on Scavenger Hunt's lands).  What each does is the mod's
  idea and each has the mod's name; how it is built was written anew
  (`tools/add_v23_items.py`): the mods are for Scorched3D 40 and 41,
  for tanks of 100 life and other money.  Prices in a Classic game (the
  Apocalypse game's are lower, like everything of it):

  | | | |
  |---|---|---|
  | RPG (Operation: Scorched) | 3 for 9,000 | A rocket with a motor: it leaves at one speed whatever the power, flies fast and nearly straight, and goes off after 160 at the latest - in the air, if it has met nothing.  A blast of 8 and six pieces: 96 from the tank it hit in the tests.  **Point the gun at the tank**: turn and barrel are all there is to set.  (The mod's flew on for five seconds - across a whole land of this game.) |
  | Roller MIRV (ShockMod) | 2 for 12,000 | Splits at the top of its flight into five warheads in a row; three rollers roll off downhill from where each comes down (96 from a tank they found, in the tests).  Like the game's own MIRVs it is a dud if it meets the ground before the top of its flight. |
  | Roller Pit (ShockMod) | 2 for 14,000 | Digs a pit of 16 that hurts nobody and throws eighteen rollers into it, after whoever stood there.  It took 94 to 124 from the tank it landed on in the tests - 125 is the most one shot may take. |
  | Angry Mole (ShockMod) | 2 for 5,000 | Three times, three seconds apart, it heaves the land up under the tank it landed on, sets the tank on top and takes the mound away again: three drops of about 6 - three parachutes, or about 20 a fall (58 to 65 in the tests).  The mole itself hurts nobody.  On the shop's shelf of tricks.  A shield does not keep it out: it works from the ground under where its shell went off, and a fall goes past any shield (65 from a tank behind a Heavy Shield in a test). |
  | Inferno Cage (ShockMod) | 24,000 | Sets fire to where it lands, rolls on downhill for five seconds as a cage with fire in it, bursts (a blast of 12) and throws six fire bombs at the tanks within 40. |
  | Infiltrator (Scavenger Hunt) | 12,000 | A gunman stands where the shot lands and fires six bursts of three, each at the nearest tank within 80 that is not yours (nor your team's) - 5 a bullet for the first eight, a third of that after: 57 at most, 54 in the tests.  A hill in the way stops bullets.  In the mod he was an event of its lands and fired in directions picked at random. |

  The Infiltrator's figure is the mod's own model (GPL), with another
  face - the mod's picture had a photograph of a real person's on it,
  as its other figures had (see *New in version 20*).  The other models,
  the six icons and the gunfire are made for this
  (`tools/make_v23_assets.py`).  One new building block carries the
  gunman: `WeaponSentry` (`common/weapons/WeaponPhone.hpp`, drawn and
  fired by `Sentry` in `common/actions/PhoneActions.cpp`).  It runs
  inside the simulation like the rest: every phone of a game sees the
  same bursts.  `mod-weapons.txt`, beside `apoc-weapons.txt`, says for
  each of the six what is the mod's and what was changed; the *Credits*
  screen names the mods and their authors.  The four after ShockMod are passed on under its
  licence (Creative Commons Attribution-ShareAlike 2.0), the other two
  under the GPL.
  Left out: ShockMod's bigger Roller MIRV, the *Roller Army* - the same
  thing with more of it.
* **The gate is the one aim mark.**  The choice of twenty-eight that
  version 21 brought is gone - from *Settings* (the row *Aim mark*) and
  from the round's menu (the button *Aim marks* and its bar).  A
  *Standard* game shows the **gate**: one hoop, six along the first of
  the flight, for the shot to fly through.  A profile that has another
  mark chosen gets the gate; the two lines an older version kept in the
  profile for it are dropped when the profile is next written.  The
  Spotter Drone is as it was: its line in place of the hoop.  *Easy*
  games, which draw a line, are not touched.  (The five source files
  that held the marks are 600 lines shorter.)
* **What the aim help knows of the new things.**
  An **RPG**'s hoop stands on its real flight - speed of its own, motor
  and all (the game works that flight out now: `AimAssist`,
  `WeaponVelocity::getFixedSpeed`, `WeaponProjectile::getSteadyFlight`).
  Where its rocket falls short the spotter does not ask for more power:
  "37 short, 3 right of Ted.  Power does not count here: raise the
  barrel.  Turn left a touch." - and "Off the map - it flew into the
  wall at the edge.  Power does not count here: move the barrel." in
  place of "Less power".  The same goes for the Apocalypse game's own
  guns (Shotgun, machine gun, rifle).
  For what **cannot be aimed** - the four that come down at a place of
  their own choosing - there is no hoop, and the spotter keeps quiet:
  before, he called the first piece of an Earthquake "84 short of Fred.
  Much more power."  (A Self Destruct is not among them yet: it is
  loaded like a shell, so the hoop is there, and the spotter still
  calls where its shrapnel fell - to a tank that is gone.  Known, and
  left for the next version.)
* **Smaller things.**
  A **Lucky Charm does not save a tank from its own Self Destruct** (it
  did, in the Apocalypse game, since version 14: the tank stood there
  afterwards with one life).
  The game's lines say "killed Fred with **an** Inferno Cage", "with an
  Earthquake", "with an Infiltrator" - not "with a".
  A **computer player** buys and fires of the twelve what is lobbed like
  its own big things - Roller MIRV, Roller Pit, Inferno Cage,
  Infiltrator - and leaves the rest alone.  It no longer takes a Mirror
  Shield for a shield: one without a shield whose shop had nothing else
  bought it, in the Apocalypse game too, and raised it in front of a
  better one.
  On the shop's shelves the **Mirror Shield goes with the gear**, in
  both games: every shop has one shield, and that is always one that
  takes hits (in the Apocalypse game the round's one shield could be
  the Mirror Shield).
  The shop has a line for each of the twelve; the tips at the loading
  screen have seven new ones and lost the one about choosing marks.
* **Found, and not mended here: the computer players and a tank behind
  a shield.**  In a *Standard* game a computer player that lobs at a
  tank with a shield up never thinks itself close enough for anything
  but its small weapon.  It works a shot out before it fires it, the
  worked-out shot ends on the shield, and with giant tanks - whose
  shields are as much wider - that is 12 from the tank where it used to
  be 4; "close" is under 10.  So it has been since version 18.  In the
  test for this version three hard computer players facing Heavy
  Shields called fifty-six lobs "far" and threw their small weapon
  fifty-six times - all but the first turn, when one of them caught a
  tank before its shield was up, and the ninth, when the player's shield
  had been worn away by all that and the three sent two Inferno Cages
  and a Roller Pit after it at once.  With no shield on sale the same
  three went through their Roller Pits, Inferno Cages and an Infiltrator
  in a round.  The mend is a line or two
  (`TankAICurrentMove.cpp`: count from the shield, not from the tank),
  but it makes every standard game harder at once, the campaign's stops
  included, which were set as they are - so it is asked about first,
  not slipped in.

**New in version 22** - the gate is the aim mark a standard game starts with; a tank that is hurt fires as far as a whole one, in every game

This version is the answer to: "Gate is the new default normal aiming
thing, it doesn't change that one item that helps aiming.  Also, the
lucky item isn't so helpful when we don't have enough power at low health
to shoot anything. What should we do about that?"

* **The gate is the default.**  Of version 21's twenty-eight aim marks
  the one a profile starts with is now the **Gate** - one hoop, six
  along the first of the flight, for the shot to fly through - and no
  longer the stub.  A profile that an earlier version wrote goes to the
  gate once, whatever it had tried; what is chosen after that stays, and
  the other twenty-seven are where they were (the menu of a standard
  round, *Aim marks*; or *Settings*).  The list keeps its order: the
  gate is its fifteenth.
  "That one item that helps aiming", the **Spotter Drone**, is not
  changed by it: while a tank has its drone the game draws the drone's
  line, as it did, and no mark.
* **Full power to the last life.**  The original game gives a tank only
  as much of its power as it has of its life, and a shot's reach goes by
  the square of its power: with half its life a tank reaches a quarter as
  far, and with the one life a **Lucky Charm** leaves it, not past its
  own tracks - a charm bought a turn in which there was nothing to do.
  Asked what to do about that - a floor under the power, full power for
  a tank its charm has saved, or no limit at all - the answer was the
  last: health no longer limits power in any game the phone starts
  (*Play*, *Play with Friends*, target practice, the lesson; classic and
  Apocalypse).  The campaign has played so since it has kits.  It is one
  option of the game (`LimitPowerByHealth`, off), set with the rest of
  the phone's rules, so both phones of a game play by the host's.
  What it changes: a tank that has been hit can still get at whoever hit
  it; the computer's tanks, which used to grow harmless as they were
  worn down, stay dangerous to their last life; a battery mends life,
  as it did, and no longer buys reach.

**New in version 21** - twenty-eight aim marks, flipped through with the round in view; the frame rate left alone, and the land drawn in a handful of calls instead; the lands that are thrown anew first in the list; North America without its three buildings

This version is the answer to: "Yes remove the landmarks.  Delete the
leftover folders.  Put all the randomized maps at the top of their list,
and organize all by alphabetical.  Please do not drop the games frame
rate. I want you to optimize rendering processes, not make visual
compromises.  The land pictures was good though.  Add a ton of
experimental aiming graphics for the normal short aim line I can choose
from. I Claude the original original too."  (The last sentence is read
as "Include the original original too", a keyboard having had its say:
the first short line there was, version 18's.)

* **Twenty-eight aim marks.**  What a *Standard* game shows of a shot
  before it is fired was one of six in version 20.  There are twenty-two
  more to try now, in this order: lines along the first of the flight,
  dots and shapes along it, marks that only say where the barrel points,
  marks on the land, nothing.  (The numbers are lengths in the land's
  own measure: a land is 256 across.)

  | | mark | what it shows |
  |---|---|---|
  | 1 | **Stub** | the first 7 of the flight - what a new profile had until version 22 |
  | 2 | **Line** | the first 19 of the flight (version 19's line) |
  | 3 | **Faint** | the first 12, barely there |
  | 4 | **Dashes** | the first 12 in six pieces |
  | 5 | **Twin** | two thin lines along the first 9 |
  | 6 | **Comet** | the first 8, wide at the gun and running to a point |
  | 7 | **Ruler** | the first 10 with a notch every 2 |
  | 8 | **Pulse** | a piece that runs out along the first 14, again and again |
  | 9 | **Dots** | three dots along the first 10 |
  | 10 | **Beads** | eight small dots along the first 12 |
  | 11 | **Bead** | one dot, 10 along |
  | 12 | **Tempo** | three dots where the shot is after one, two and three beats of its flight: further apart with more power |
  | 13 | **Chevrons** | three arrowheads, 3, 6 and 9 along |
  | 14 | **Rings** | three hoops the shot flies through, 4, 8 and 12 along |
  | 15 | **Gate** | one hoop, 6 along - what a new profile has since version 22 |
  | 16 | **Sight** | a cross with a dot in it, 8 along the flight |
  | 17 | **Brackets** | a frame round the place 8 along the flight |
  | 18 | **Original** | version 18's line: 19 straight out of the barrel, whatever the power and the wind |
  | 19 | **Cross** | a cross 8 straight out of the barrel |
  | 20 | **Arrow** | an arrow 4 long where the barrel points |
  | 21 | **Tick** | 3.5 along the barrel |
  | 22 | **Barrel** | 1.4 at the muzzle, no more |
  | 23 | **Power** | a bar where the barrel points, as long as the power is high |
  | 24 | **Fan** | two lines opening from the muzzle |
  | 25 | **Ground** | a line on the land where the gun is turned |
  | 26 | **Shadow** | the first 12 of the flight, laid on the land under it |
  | 27 | **Pointer** | an arrowhead on the land in front of the tank |
  | 28 | **None** | nothing |

  With that many there is a quicker way through them than *Settings*:
  the menu of a standard round has **Aim marks** beside *Settings*.  It
  puts a bar under the top row - an arrow either way, between them the
  mark's name and which of the twenty-eight it is, and *Done* - and
  every tap on an arrow puts the next mark on the gun, with the round in
  view.  The bar stays from round to round until *Done* (it goes with
  the game); the mark is kept in the profile as it is chosen.  *Settings
  > Aim mark* is the same choice, as a row with an arrow at either end.

  The six marks of version 20 and version 18's line are drawn by the
  code that drew them, unchanged.  The new ones are made of the same
  ribbon - a bright line with a dark edge under it, as wide in the
  picture near as far - and of round dots; a mark of many pieces (the
  brackets, the ruler) is collected first and costs two draw calls, as
  the plain line does.  *Pulse* is the only one that moves.  A weapon
  that does not fly a plain arc (a laser) has no flight to show: the
  marks are cut from a straight line where the barrel points instead.
  The numbers a profile keeps for the marks are their own, not their
  places in the list (`AimAssist.cpp` has the table), so a list in
  another order later changes nobody's choice.
* **A line that could go missing** - in versions 18, 19 and 20.  The
  aim help's ribbons were drawn with the game's culling of back faces
  left on, and a line whose first piece ran *down* the picture was laid
  out the wrong way round and not drawn at all: with the gun turned
  toward the eye and the round looked at steeply from above (LOOK,
  tilted), the short line of a standard game and the whole line of an
  easy one were gone.  Found while the new marks were looked at from
  every side; the aim help is drawn without culling now.
* **The frame rate is left alone.**  "Please do not drop the games frame
  rate. I want you to optimize rendering processes, not make visual
  compromises."  Version 20 had answered "it runs too hot" partly by
  drawing fewer frames.  That is taken out again, all four parts of it:
  - a phone that says it is getting warm (the first of Android's steps,
    "light") is no longer held to 30 frames a second;
  - a game nobody touches goes to 15 frames a second after thirty
    seconds again, not after twelve;
  - a game left alone for forty seconds is no longer shown as a still
    picture: a round in view is always drawn;
  - a land's own events (a meteor, a ship's gun) bring the full rate
    back for a second, as they did before.

  What is left is what every version up to 19 did (see *Graphics and
  battery*): 30 frames a second while nothing at all moves and no finger
  is down, 15 after half a minute of that - any touch ends it at once;
  30 and 20 on a phone that Android reports as hot (the second and third
  of its steps); 30 under Battery Saver.  And behind a card the game is
  still one picture (version 20): that is what took the lag out of the
  list of lands, and nothing moves there that a card does not cover.
* **The land in a handful of draw calls.**  The land is drawn in patches
  of 32 by 32 squares, each at the detail its distance asks for, and
  every patch was a draw call of its own - in the view, again in the
  picture in the water, again in the shadows: fifty to a hundred calls a
  frame on an ordinary land, two hundred and more on the biggest, each
  with its own setting-up in the layer that translates the game's old
  OpenGL for a phone.  The patches of a pass are now put together: their
  triangle strips, as they are, in one list, joined by triangles without
  any area, and drawn with one call - or a few: as many rows of patches
  go together as sixteen-bit numbers can tell the corners of apart
  (seven rows on a land 256 wide, so two calls for all of it; six calls
  for the land 512 wide).  The list is kept in a buffer on the graphics
  chip while the pass is made of the same patches at the same detail,
  and put together again when that changes.  The same triangles from
  the same corners, so the picture is the same; `option TestSwitch10 1`
  draws patch by patch again for the comparison, and
  `S3D_TEST_LAND_MERGE=1` makes the test build check every list it puts
  together, triangle for triangle, against the patches' own.

  Draw calls a frame on the test build (the tour of
  `scripts/run_load.sh`, a phone on its side, High detail):

  | | version 20 | version 21 |
  |---|---|---|
  | the main menu | 253 | 72 |
  | a round, nothing happening | 322 | 197 |
  | a round, the gun being turned | 398 | 212 |
  | a round, a shot in the air | 585 | 247 |
  | a round, the others' turn | 306 | 183 |

  What that is worth on a phone was not measured: the test build draws
  in software, where a draw call costs next to nothing beside the
  corners it sends (the game's own thread took as long a frame either
  way).  On a phone every call goes through the translating layer and
  the driver; fewer of them is less work for the processor, how much
  less is for a phone to tell.
* **What the eye sees of the land, nearest first.**  The order of the
  patches is free now, and the land's shader - its shadows, the mix of
  its pictures - is the costliest thing in the picture.  The patches
  the eye sees are drawn from the nearest outward (they came in the
  order of the map's squares), so that a graphics chip can throw away
  the land behind a hill before it works its colours out.  The picture
  cannot change by that: the nearest thing wins either way.  On the test
  build, looking low across hills, a frame took 12 and 22 percent less
  to draw in two of three back-to-back comparisons and no less in the
  third; from the usual place behind the gun the difference was too
  small to measure.  What a phone's chip makes of it - some sort the
  picture themselves - was not measured.  (`option TestSwitch11 1`: the
  map's order again.)
* **The posts round the arena** - thirty-two of one small model - were a
  draw call each; they are drawn together, as the things that stand on
  the land are.
* **The lands that are thrown anew come first.**  "Put all the
  randomized maps at the top of their list, and organize all by
  alphabetical."  In each of the list's two groups the lands with a die
  - a new shape every round - come first, then the maps, both by their
  names: *Any land, Big Hill, Cavern, Donut Hills, Halved, Highlands,
  Hills, Icebergs, Islands, Mountains, Old Style, Ridge, Valley*, then
  *2 Forts, Airfield, Airfield 2, Alcatraz ...* to *World Map*; and
  under *For 4 or more tanks*: *Big, Titan*, then *Castle, Hex Isle,
  Maze, Moon, Pillars, Ruffles, Ship*.
* **North America without its landmarks.**  "Yes remove the landmarks."
  The White House, the Canadian Parliament and the CN Tower, which
  Scavenger Hunt stood on its map of North America to be shot at, are
  taken off; their models are not in the game any more (twenty files).
  The Great Lakes stay: the mod painted them on the land as the picture
  under the tower, and a placed thing that is nothing but that picture
  paints them now (the engine has one: an object of type "shadow").
  The zeppelin over Titan, which the mod called "WhiteHouse" and turned
  into that building's ruin when it was shot down, is called Zeppelin
  and stays a zeppelin.  `tools/import_mod_lands.py` does all of this as
  a rule of its own (`landmarks`), so a mod converted again comes out
  the same; `check` reads the twenty-nine lands as whole.
* **"Delete the leftover folders."**  The two scratch folders of the
  mods' first conversions on the build machine are deleted; nothing of
  them was ever in the game or in this archive.
* **"The land pictures was good though."**  They are as they were: read
  a few at a time, one a frame beforehand from the *Play* screen.

**New in version 20** - six aim marks to try; the people back, with faces that are nobody's; an ocean in the icon; behind a card the game is a picture, and much less work

This version is the answer to five wishes: "Leave those people in but
replace their faces with fake people.  The new normal aiming line is still
too long and easy. Maybe it needs a new graphic? New approach? Give me
several options to try in the game.  You gotta put an ocean in the app icon
too.  I think the map selection menu lags me out? Check out how to optimize
it.  Maybe the overall game needs more cache too? Check that out.  Optimize
this game even more please, it runs too hot".

* **Six aim marks to try.**  *Settings > Aim mark* says what a *Standard*
  game shows of a shot before it is fired.  The choice is taken at once -
  also in the middle of a round, from the game's menu - so the six can be
  tried against the same target:

  | Mark | What is drawn |
  |---|---|
  | *Line* | version 19's: the first 19 units of the flight the shot will take |
  | *Stub* | the first 7 of them - a little more than a giant tank is wide.  What a profile starts with |
  | *Dots* | three dots: where the shot is after 3.5, 7 and 10.5 units of its way |
  | *Tick* | 3.5 units straight out of the muzzle: where the barrel points, and nothing of power or wind |
  | *Ground* | a line on the land from the tank in the direction the gun is turned: nothing of how high it points |
  | *None* | nothing |

  *Easy* games, the Spotter Drone and the campaign's rules are as they
  were (the campaign is played with the mark chosen); the lesson's
  sentence about power names the mark that is on.  The profile keeps it
  (`aimMark`).  Which of the six stays - and whether the others go - is
  for the phone to say.
* **The people are back, with faces that are nobody's.**  Version 19 left
  the figures of people out of the lands it took from Scavenger Hunt and
  Operation: Scorched, because the textures of their heads were
  photographs of real people.  The figures stand again - guards and
  prisoners on Alcatraz, soldiers and mechanics on the two airfields -
  and the photographs are gone: `tools/import_mod_lands.py` paints a
  drawn face over that part of each texture when it converts a mod (five
  textures: a guard's, a prisoner's, an infiltrator's, and the soldier's
  of either mod).  They are plain drawn faces - two eyes and a mouth on a
  head with hair; under a soldier's helmet hardly more than skin - not
  portraits of anybody.  Like everything else that stands on those lands
  the figures can be shot away, and nothing follows when one goes.
  `data/modlands/README.txt` says what was done to which file.  (The
  figures make the APK 0.4 MB bigger: 54.9 MB, the unpacked data 121 MB.)
* **An ocean in the icon.**  The tank's island now lies in a sea that
  runs to the horizon: surf and shallows round the shore, the low sun
  over the water with its path of light on it.  (`tools/make_icons.py`;
  the background layer of the adaptive icon is the sky and the sea, the
  foreground the island with its ring of surf.)
* **Behind a card the game is a picture.**  "I think the map selection
  menu lags me out?" - it did, and not because of the list.  The cards of
  the phone's screens (*Play*, the list of lands, the shop, *Settings*,
  the game's menu, a round's results...) dim the game behind them, and
  the game went on drawing all of it for every frame: the land, the
  water with its reflection, the shadows - behind the main menu's cards
  an island with two thousand palms, drawn up to three times a frame
  (the view, its picture in the water, the shadows).  A
  finger on a list asks for the full frame rate, so rolling the list of
  lands was the heaviest thing the game ever did.  Now the world is
  drawn once when such a card opens, that frame is copied into a texture
  (`touch/StillWorld`), and the picture is what the next frames show
  behind the card - until something happens in the world (a shot, land
  falling), the state of the game changes, a setting is changed, or the
  card closes.  The land behind the menu stops turning while it is a
  picture and goes on from where it was.  What a frame costs, measured
  on the Linux test build (which draws in software, so its "whole
  process" time stands for the graphics chip's work; `scripts/run_load.sh`):

  | | game thread, ms a frame | whole process, ms a frame | draw calls | corners sent |
  |---|---|---|---|---|
  | *Play* screen, as version 19 drew it | 25.9 | 172 | 357 | 669,000 |
  | *Play* screen, now | 2.1 | 36 | 123 | 3,000 |
  | list of lands being rolled, as version 19 drew it | 30.1 | 194 | 461 | 689,000 |
  | list of lands being rolled, now | 2.8 | 48 | 222 | 6,300 |
  | the shop, as version 19 drew it | 12.1 | 171 | 302 | 110,000 |
  | the shop, now | 1.5 | 28 | 98 | 4,400 |

  (High detail, 1600x720.  The first of each pair is this version's code
  before the picture was built in; the land behind the menu is the same,
  the shop's round a game of its own.)
  The picture is the frame itself, so nothing looks different
  (`scripts/run_keep_compare.sh` compares the picture kept with the world
  drawn behind the same card).  A GPU on which the copy fails is found
  out at the first try, and the world is drawn there as before.
* **The list of lands reads its pictures a few at a time.**  A land's
  picture is read from its file, unpacked and handed to the graphics chip
  when it is first shown.  The list asked for all that came into view at
  once: fourteen in the frame it opened, a row of five in one frame while
  it rolled.  Now a list gets two a frame (a tile shows an empty plate
  for that moment), and the *Play* screen reads one a frame beforehand,
  so the list usually finds them all there (the 73 pictures of the
  Classic game: 73 to 83 ms for all of them on the test machine).
* **A game left alone rests.**  After forty seconds in which no finger
  touched it and nothing happened in it, the world is a picture as it is
  behind a card, until a finger comes back or something happens - a
  phone put down in the middle of a game drew the sea for the five
  minutes its screen stays on.  A resting round on the test build: 1.5 ms
  of the game's thread a frame, 89 draw calls, 3,900 corners - against
  12 ms, 250 and 240,000 for the same round a moment before.  And the
  lower frame rate of a game nobody touches (15 frames a second) now
  begins after twelve seconds, not thirty.
* **Only what the game waits for counts as movement.**  The frame
  governor gives the full frame rate while "actions" run - shots,
  explosions, falling land.  It also took every action nobody waits for
  (a land's own events: a meteor, a ship's gun) for movement in the frame
  it was handed in: each brought the full rate back for a second, and
  started the wait for the lower rates again.  Those now play at the
  rate the game is at.
* **Trees are worked out once.**  Trees are drawn in batches: every
  tree's corners moved to where it stands, a few thousand trees in a
  handful of draw calls.  That moving was done for every frame and every
  pass (the view, the picture in the water, the shadows) - behind the
  menu 98,000 corners three times a frame - for trees that stand where
  they stood.  A pass now notes its trees first, and when they are the
  ones of the frame before it draws that frame's batches again, kept in
  vertex buffers; the corners are worked out only when the trees in view
  change.  Same corners, same batches, same order: the picture does not
  change (`option TestSwitch8 1` brings the old way back, for the
  comparison).
* **The frame governor no longer takes the menu's slow turn for a
  glide.**  It gives the full frame rate while the camera glides, and
  judged that from one frame's step.  Where frames do not come evenly -
  a phone that cannot keep the rate - a step belongs to the frame before
  it, and the slow turn behind the menu looked like a glide every other
  second: the menu ran at the full rate.  The speed is now taken over
  the last eighth of a second.
* **A phone that says it is getting warm is believed sooner.**  Android
  reports how warm a phone is in steps.  The game held back to 30 frames
  a second at the second step ("moderate": the phone is throttling
  itself already) and to 20 at the third; it now holds back to 30 at the
  first ("light") as well.  And as before: *Settings > Graphics >
  Battery* is the plain picture at 30 frames a second all the time.
* **"More cache?"** - looked at.  What the game reads it reads once:
  nothing big is read or unpacked twice while one plays a game.
  Starting a game is mostly working out what is new every time: of its
  CPU time on the test machine about a third goes into the waves (they
  are made for the round's own wind), a sixth into the land's shape.
  What is read again at every start - the weapons, the tanks' shapes,
  the explosions' pictures - is an eighth to a fifth of it; keeping those from
  one game to the next would take a fraction of a second off the start
  and nothing off the play, and was left.  What is kept now that was
  not: the picture of the world behind a card, the trees' batches, the
  lands' pictures read ahead of the list.
* For the tests: `scripts/run_load.sh` plays `tests/headless_load.txt` - a
  tour of the menu, the cards, the list of lands, the shop and a round -
  and prints for each part the frames drawn, the rate asked for, the CPU
  time of the game's thread and of the process, and (with
  `tests/tools/glcount.c`, which learnt to count by the second, to count
  the textures sent and to say who sends corners and textures) the draw
  calls and corners: `tests/tools/load_report.py`.
  `scripts/run_keep_compare.sh` compares the pictures of the two things
  kept with the plain way (`option TestSwitch8 1`: trees worked out every
  frame; `option TestSwitch9 1`: the world drawn behind a card).
  `S3D_PACING_DEBUG=1` now says why the full frame rate came back
  ("actions", "the camera", "a new state", a finger).  `option TestView`
  takes a place on the land to look at (`200 30 14 118 96`), and `option
  TestSmall 2.5` lists where the small things of a land stand - both to
  look at one figure.

None of it was measured on a phone.  Whether the game stays cooler in the
hand, and by how much, only a phone can say: what was measured is the work
the game does, on the Linux test build.

**New in version 19** - a short line that is the shot's own; less small print; Classic's land back at *Any*; twenty-nine lands from three old mods; the menu's land turns round its middle again; a new icon in three dimensions

This version is the answer to four wishes, and to three more that came
while it was made: "Ok for standard, make the aim line functional as it
was before but just very very short as it is now.  We don't need
descriptions that you added like in mode, and the maps, get rid of the
subtext.  Default classic mode land to Any.  Remember all those mods I
imported before? Add those lands to the classic mode too. All of them.
You don't have to do redundant testing, just make sure it's fine."
Then: "Before you put in anything from toybox of jdog, tell me what's in
there. The other two open ones you can put in then."  And: "Also when the
game goes from a match back to the main menu, the camera is off set from
the center of the map sometimes so make it go back to spinning in the
center like the default is when you open the game".  And: "Also remake the
app's icon to be more coherently without mistakes, and 3D".

* **The short line is the shot's own.**  In a *Standard* game version 18
  drew a short straight line along the barrel.  The line is as short as
  it was, and it is now the first steps of the flight the shot will
  really take - the gun as it stands, this power, this wind - cut off
  after 19 units of way.  It leaves the gun as the shot will, bends over
  sooner with little power and later with much, and leans with the wind;
  where the shot comes down it still does not show.  (With so little
  power that the shot comes down within those few steps, all of its
  flight is there - it ends beside one's own tank.)  The Spotter Drone
  and the *Easy* game are as they were: the line to just past the top of
  the flight, the whole flight.
* **Less small print.**  Gone: the line under *Mode* on the *Play* screen
  and on the host's page that said what the chosen mode is; in the list
  of lands the line that explained the dice, the one under *For 4 or more
  tanks* and the note beside *Any land*; the sentence at the top of the
  campaign's map.  The two headings of the list and the dice themselves
  stay.  A game with friends still says in its first round which mode
  the host chose - by its name.
* **Classic's land is *Any* again** - once.  A profile that had a land
  chosen for the Classic game, on *Play* or for hosting, starts version
  19 with *Any*; a land chosen after that stays chosen (the profile
  remembers that it has been asked: `landsOf=19`).  What was chosen for
  Apocalypse is left alone.
* **Twenty-nine lands more in the Classic game** - 73 now - from three
  mods made for Scorched3D 40.x and 41, each under its own licence:

  | Mod | Lands | Licence |
  |---|---|---|
  | **ShockMod** (ShockWave - Michael Carwile - and others) | 12: Foot Hills, Island Chain, Hill Mounds, Wilderness, Sandbar, Flooded Hills, Mole Hills, River, High Tide, Trench Hills, High Peaks, Ruins - maps, each in several of the game's looks | Creative Commons Attribution-ShareAlike 2.0 |
  | **Scavenger Hunt** (cbx550f - Paul Vint) | 14: Highlands, Big and Titan, shaped anew every round, and the maps Crackle, North America, British Isles, Ship, Gronk, Me, CBX550F (a motorcycle), Airfield, Night Airfield, Alcatraz, Spyrograph | GNU GPL |
  | **Operation: Scorched** | 3: Rifle Range, 2 Forts, Airfield 2 - maps | GNU GPL |

  In the list they stand with the others: Big, Ship and Titan under
  *For 4 or more tanks* (Big was made for eight), the rest under *For
  any number of tanks*; the three that are shaped anew carry the die.

  They lie in a folder of their own in the Classic game's data
  (`data/modlands/<mod>/`, 320 files, 23 MB) with the mods' own licence
  and credit files, and the *Credits* screen names them.  The APK is
  8 MB bigger for them (54.5 MB), the unpacked data 119 MB.  The mods were
  written for an older engine and for games of their own, so
  `tools/import_mod_lands.py` converts them, and tries every land - in
  every shape and look of the mod's own - in a round of the Classic
  game before it counts:
  * what the engine reads differently today is rewritten: the names of
    the files, the water of the looks, the list of a placement file
    (40.x wrapped it in `<placements>`); a handful of tags 44.3 no longer
    knows go (flocks and a fleet written the old way among them);
  * **what stands on the lands stays**: buildings, hangars, parked
    aircraft, a zeppelin, vehicles, fences, sandbags, shooting targets,
    crates, the lighthouse of Alcatraz - and North America's White House,
    Canadian Parliament and CN Tower.  All of it can be shot away.  But
    what the mods made happen then - a crate that hands out fuel, a
    building that goes up in its own explosion - used weapons of the
    mods' own games; those lines are taken out, and nothing follows
    when a thing goes;
  * **the events that fired the mods' own weapons are taken out** -
    supply drops, paratroopers and tanks from the sky, the scoring of
    Operation: Scorched's missions.  This is not tidiness: the engine
    looks for an event's weapon only when the event comes up, and stops
    the game there if it has not got it;
  * **figures of people are left out** - guards and prisoners on
    Alcatraz, soldiers and mechanics on the airfields.  Their faces are
    photographs of real people, nobody can tell from the mod whose, and
    they stood there to be shot; the Classic game has no people in it;
  * two lands in Scavenger Hunt's list, "icebergs1" and "icebergs2",
    are the game's own Icebergs under the names an older version had
    for it: the game has them, they are not counted.

  `tools/import_mod_lands.py check game` reads the imported lands
  without the game - every file they name is there as it is named,
  every weapon an event fires is one the Classic game has - and
  `data/modlands/README.txt` says all this beside the lands.  Their
  pictures in the list were taken from the game like the others.  The
  Apocalypse game's list is as it was.
* **Toy Box and Jdog are converted, and not in the game.**  They are the
  other two mods that were imported, and the wish was to be told what is
  in them first: ten lands (30 files, 0.4 MB) and seventeen (123 files,
  5.5 MB).  Toy Box's credits put everything its lands use under
  Creative Commons Attribution-ShareAlike 2.0 (its non-commercial part
  is six weapon models and sounds); Jdog has no licence at all, and its
  readme names "the internet" for some of its textures.  One run of
  `tools/import_mod_lands.py apply` and of `tools/land_pictures.py`
  puts either in.
* **The land behind the menu turns round its middle again.**  When the
  game is opened the land behind the menu turns round its middle.  After
  a match it turned round wherever the camera had looked last - a tank
  in a corner, a place the free view had been slid to - and stood off
  to one side.  The menu now brings the camera back to the middle of
  the land, gliding, and turns there (`AnimatedBackdropDialog`).
* **A new icon, in three dimensions.**  The old icon was a flat drawing
  in which the tank hung in the air above the hills and its shot came
  down beside itself.  The new one is not drawn but worked out
  (`tools/make_icons.py`, numpy and PIL): a tank on an island of its own,
  the gun raised and firing - a burst of flame at the muzzle.  (A first
  version had the shot itself on its way, a bright ball with a thin
  glowing trail; it reminded of something else altogether, and went.)
  The scene is made of distance functions; every picture point sends a
  ray into it, and what the ray meets is lit by the low sun that stands
  in the icon's background, by the sky, by the bright sky behind the
  viewer and by the flash - the shadows fall away from the sun that is
  seen.  The picture frames itself into the part of an adaptive icon
  that every launcher shows (the round safe zone), so nothing is cut
  off under a round, a squarish or a square mask.  The background layer
  is the dusk sky with that sun; the one-colour layer for themed icons
  is the tank and its flash alone.
* **Credits** has an entry more: the three mods, their makers and
  licences.
* For the tests: `S3D_TEST_LANDSCAPE=name,look,number,shape` can now name
  the shape file as well, and the game says which shape and look it took.

**New in version 18** - two modes: giant tanks aimed by eye, or big tanks with an aim line; a free view; every land's picture taken from the game; fewer choices

This version is the answer to eight wishes, and to three more that came
while it was made (they are quoted where they were met): "Some of the
landscape images don't have color, you need to fix that.  If you fix it
and they are high definition, then you need to remake all of the
landscape icons.  Maybe we should remove the aiming line because I
realize it's way too useful.  The item that finishes the aiming line
should instead just make it what it is like now.  Instead for the new one
maybe something similar to what it was like before where we can't see the
trajectory.  1 round or 3 rounds option, no more.  Giant models default,
no other option.  Remove tight money option.  We could have another mode
with the half trajectory line, large instead of giant models, and that
item I mentioned shows the full trajectory.  Could be like, easy mode or
something.  Don't lock tank models behind the campaign.  Separate the
landscapes in the list between the ones that require 4 players or more
and the ones that dont".

* **Two modes.**  *Mode* on the *Play* screen and on the host's page of
  *Play with Friends*:

  | | Tanks | What you are shown of your shot | With a Spotter Drone |
  |---|---|---|---|
  | **Standard** | giants: three times the game's models | a short line where the barrel points - not where the shot goes | the line of *Easy* |
  | **Easy** | big: one and a half times | a line to just past the top of the flight (what version 17 had) | the whole flight, and a ring where it comes down |

  *Standard* is what a new profile starts with.  The row *Tank size* is
  gone: the size comes with the mode (*Normal* and *Huge* are no longer to
  be had).  In both modes the orange ring still marks where your last
  shot came down, the white line on the power bar the power it had, and
  the spotter still says how it missed ("12 short, 4 left of Ted") - in a
  *Standard* game that is all there is to go by; the dotted trail of the
  last shot belongs to the line and is only drawn where there is one.
  The lesson (*How to play*) is given in the mode *Play* is set to, and
  says what the short line is in a *Standard* game.  In a game with
  friends the mode is the host's choice for everybody, and the first
  round says which it is.
* **The Spotter Drone** is what it was (6,000, one, for the whole game) and
  does one thing more or less depending on the mode: a step more than the
  game gives everybody.  Its text in the shop says which.
* **Rounds: 1 or 3.**  Five and ten are gone, on the *Play* screen and on
  the host's page.  A profile that had 5 or 10 chosen now has 3.
* **Money: Normal or Rich.**  *Tight* is gone; a profile that had it has
  *Normal*.
* **Every tank is yours again.**  Version 17 kept fourteen tanks back as
  prizes of the campaign.  They are in the profile's chooser from the
  start again, without locks; the campaign's stars open its chapters and
  pay prize money, nothing else.
* **The list of lands in two groups**: *For any number of tanks* - "Any
  land" first - and after it *For 4 or more tanks* ("made for a crowd, but
  playable with fewer"): Maze, Pillars, Ruffles, Castle, Moon and Hex Isle.
  The note on each of those tiles went with it.
* **Which lands are thrown anew.**  "make it somehow clean but known to
  the player which map is randomly generated and which one is premade":
  in the list a small die sits in the corner of the picture of every
  land whose shape is worked out anew each round - Old Style, Hills,
  Ridge, Islands, Halved, Valley, Icebergs, Mountains, Big Hill, Donut
  Hills, and the Cavern (of whose two shapes in the Classic game one is)
  - and one line under the first heading says what it means: "a new
  shape every round.  No mark: always the same map."  (The list reads it
  from the lands' own files: a height map that is generated, or one read
  from a picture.)  The picture of such a land shows one of its shapes,
  not the one to come.
* **FREE, a third view.**  "make another camera mode called free": the
  eye over ZOOM now goes *AIM* - *LOOK* - *FREE*.  In the free view one
  finger slides the view over the land, two fingers turn it, and it
  stays where it is left - while the shots fly and into the next turn.
  See *The view*.
* **The lands' pictures.**  The list showed the game's own 64 x 64
  pictures, and for the classic game's eighteen lands and the two on the
  moon those were grey height maps: twenty of the forty-four.  All of
  them are made anew, from the game itself: for every land a round is
  started on it, everything that is not the land is taken out of the
  picture (a test's switch: no controls, no tanks), the view is put 48
  degrees above the level at the distance it takes to see all of the land
  that stands out of the water, and the middle of that picture is the
  land's new one - 256 x 256, sixteen times the points.  `tools/land_pictures.py` does it (it needs the Linux test
  build) and says which look of the land it took: where a land has
  several, one was chosen by hand so that the list is not forty green
  islands in a blue sea.  The two lands that are maps are looked at from
  the south, north at the top; the two under a roof from inside.  Three
  pictures are still without colour because the land is: the Moon, Moon
  Craters, and - but for its water - the cavern.  A picture with hardly
  any colour in it has what there is made stronger, as one would a
  photograph.  The 45 old `.bmp` files are gone (and are removed from a
  phone that had them: `tools/removed_files.txt`); the 45 new ones are
  under a megabyte together.
* **The campaign** is played the standard way - giant tanks, no aim line -
  whatever *Play* is set to ("i figure the campaign can just use the
  default rules. classic, giant, no aiming").  Its two giants are bigger
  again than everybody's giants (four times the game's models), Attila's
  riders and Napoleon smaller in proportion, and a Spotter Drone is
  among the supplies: for one stop it shows the line.  Every stop was
  played again by the scripted player with giant tanks: all 54 stars were
  won with the plans of version 17, and no goal had to be changed (see
  *Tests*).

What was found on the way:

* **Where a tank is put when there is no room.**  A land looks for a
  place for each tank a hundred times - flat enough, far enough from the
  others - and with bigger tanks "far enough" is further.  When the
  hundred tries ran out, the game took the last place it had tried,
  whatever was wrong with it.  It now tries three hundred times more with
  the least distance two tanks of that size need, and failing that takes
  the best place it has seen (`LandscapeDefnTankStart.cpp`).  The
  tightest lands did not need it with eight giants (see *Tests*).
* **The Wind-up Mouse and a giant's shelf.**  A tank stands on level
  ground, and under a giant that is a shelf nine squares wide: on a slope
  it has a step at its lower edge.  The Mouse gives up at "a rise too
  steep for it" - and gave up at that step, short of the tank: in the
  test it took 18 of the giant's 150 where it now takes 55.  It takes the
  last step up to the tank it is going for (no higher than the tank
  itself: a cliff still stops it, and a Pillar), and "there" is two from
  the tank's side whatever its size (`PhoneActions.cpp`, `Walker`).
* **Sudden death said twice.**  In a round whose twist is *Sudden death*
  the chip at the top read "Sudden death - Sudden death", and two notes
  said the same thing one after the other.  Once now.

Phones that play together both need version 18 (the game's version is now
`ew-m18`), and a game saved by version 17 is not continued.

**New in version 17** - Apocalypse's lands in the Classic game; the land and the length of a game to choose; a campaign; every weapon through the checking build

Version 16 has not come back from a phone yet.  This version is the answer
to four wishes: "go through the lands from apocalypse, and implement them
into classic.  Add an option to let the player choose the land and match
length.  check every weapon in the crash check you mentioned earlier.
implement that campaign you mentioned earlier."

* **Apocalypse's lands in the Classic game.**  The Classic game had 18
  lands, the mod 40, of which 14 by the same names.  The 26 that only the
  mod had are now in both: Mountains, Big Hill, Donut Hills, Apoc City,
  World Map, USA, Maze, Volcano, Pillars, Colosseum, Ruffles, Bullseye,
  Plateau, Castle, Moon, Pyramids, Weathered, Hex Isle, Two Towers, Moon
  Craters (the mod's "Craters": Classic has a land of that name), Pyramids
  2, Desert Mesa, Terraces, Steppes, Nexus Canyon and Arizona Islands -
  with what stands on them (bars, shops, farms, factories, a hospital, a
  stadium, skyscrapers, a port, igloos, a nuclear plant that leaves
  fallout when it goes) and what happens on them (meteors, lightning, an
  aeroplane, crates that come down on parachutes, pods that spit acid),
  in all their looks.  44 lands, then, in the Classic game.
  How: a land is a few small files that name others (height maps,
  textures, models, sounds) - 283 files in all that only the mod's folder
  had.  They were **moved** to the folder both games read (the game looks
  in the mod's folder first and then in the shared one, so the mod finds
  them as before; 15 MB that are in the APK once, as they were).  Five files
  that both games have under one name with different contents (the looks
  *hell* and *ice*, the shape *plateau* with its height map, the picture
  of the mod's Craters) came over under names of their own (`..._apoc`).  And what a building does when it is shot down, or what
  a supply drop hands out, is an *accessory* of the mod's list: the 61 of
  those that the lands need were added to the Classic game's list, hidden -
  nobody can buy or fire them.  Where one of them gives a weapon that the
  Classic game does not have, it gives a Classic weapon of the same kind
  (Napalm for Acid Splash, a Hornet Nest for Fire Ants, Hot Napalm for a
  Napalm Blast, a Thunder Cloud for a Gas Grenade, a Laser for the Flame
  Thrower, a Sat. Strike for the Laser Cannon, Rocket Fuel for Nitro, an
  EMP Grenade for the EMP Missile, a Shotgun for the M2 Machinegun, a Leap
  Frog for the Bunny Bomb, Popcorn for a Frag Grenade).
  A phone that had version 16 still has the 283 files in their old place;
  the first start of version 17 removes them (`tools/removed_files.txt`
  goes into the APK; only what is on that list, only inside the game's own
  data folder).
* **Land and Rounds.**  *Play* has two more things to choose, and so has the
  host's page of *Play with Friends*: the **land** - *Any* (another one
  every round, as before) or one from a list with their pictures - and how
  many **rounds** a game is: 1, 3 (as before), 5 or 10.  A land that was
  made for a crowd says so on its tile ("for 4 or more tanks") and can be
  chosen all the same.  The game that is saved by itself remembers both.
* **The campaign** - a third way to play, under *Play* on the menu.  See
  *The campaign* below: a tour of the Classic game's own eighteen lands in
  three chapters, one round a stop, with a kit in place of the shop, three
  stars to win at every stop, prize money for supplies, and tanks for the
  profile as prizes.
* **Every weapon through the checking build.**  See *Tests*: every weapon
  of both games fired, every accessory that nobody can fire set off, at the
  normal tank size and at *Giant*, in the build that checks every read and
  write of memory and every draw call.

What the checking build found, and what was found on the way to it:

* **Two faults in the game's own code**, both only reachable through
  accessories that nobody can get (the original's own test entries):
  `WeaponPosition` never set its flag "on the ground" when the data did
  not say - whatever the memory held decided (the undefined-behaviour
  check: "load of value 190, which is not a valid value for type
  'bool'"); and a number written as `DISTRIBUTION(...)` - "one of these
  values" - stepped one past the value it had picked: never the first,
  and one time in as many as there are values past the end of the list
  (the C++ library's debug mode: "attempt to dereference a past-the-end
  iterator").  Both are mended.  Nothing else: no line of the address
  sanitizer, none of the array check, in any weapon of either game at
  either size.
* **A tap on the land that did nothing.**  A weapon that wants a place -
  Fuel, the mod's Transporter - takes it from a tap on the land, and a
  tap was "a finger that goes down and up within 350 ms".  Measured by
  the clock at the two moments the game got round to the finger: on a
  machine that draws three pictures a second (the checking build) no tap
  is ever that short, and on a phone one long picture at the wrong moment
  - a land being worked out - did the same.  A finger that is down for no
  more than three pictures is a tap now, whatever the clock says
  (`TouchControls::quickTap`).
* **The model reader.**  Found before this version, when mods were tried
  that are not in it: a model file (`.txt`, MilkShape) whose numbers are
  written with more than 19 characters overran a buffer on the stack
  (`MSModelFactory`), and the number parser of the game's fixed-point
  type wrote digits into two buffers of fifteen for as long as the text
  went.  Both have room now and stop where it ends; a number written
  with an exponent ("4e-05" - one of the game's own models has one, and
  it was read as minus four) is read as what it says.
  The new parser gives the same value as the old one for two million
  numbers drawn by lot.
* **An older tip** ("Playing with a friend nearby: ...") showed a stray
  ".:" - its title had a colon of its own.  Four tips are new.

Phones that play together both need version 17 (the game's version is now
`ew-m17`), and a game saved by version 16 is not continued.

**New in version 16** - the crash on the phone found and mended; the winners' tanks whole; tanks of another size

Version 15 was played on a phone.  It stopped once, and the note it left was
sent back with two wishes; this version is the answer to the three.

* **The crash.**  The note of version 15's last run said: a fault
  (`SIGSEGV`, "memory that is not there", at an address that is the first
  byte of a page) in the game's thread, in the graphics driver's copy of
  memory, called from the game - 272 seconds after the start, in the first
  picture of a round whose land had just been loaded.  The unstripped copy
  of that build's library is kept (`symbols/`, by the build's number, which
  the note has), so its addresses could be read:

      memcpy <- the Adreno driver <- glDrawElements (gl4es) <-
      HeightMapVisibilityPatch::draw <- VisibilityPatchGrid::drawHeightMap
      <- VisibilityPatchGrid::drawRoof <- SkyRoof::draw
      <- Landscape::drawWater (the water's mirror image) <- GameState::draw

  A **cavern** - the one land with a roof - has that roof drawn twice a
  frame: as it is, and upside down for its picture in the water.  The
  second time the original game's code switches on the arrays of normals
  and of texture places, as for any land, and then draws the roof's patches
  "the simple way", which points only the array of corners at the roof's
  data.  The other arrays still point at whatever was drawn last.  A
  driver reads every enabled array for every corner the draw call names;
  the roof's patches name corners up to number 8256, so it read 8257
  entries of something else - in this port often a small batch of models
  (since version 7 models, trees and letters are drawn from arrays of
  their own, the models just before the water): a few thousand bytes
  asked for some four hundred thousand.  On
  the phone the driver copies those arrays, and the copy ran off the end of
  the memory there is.  So: only in the cavern (Classic and Apocalypse both
  have it), only with water reflections on, in any picture of such a round -
  an old fault of the game's own, there in every cavern round of this port
  since version 7; whether it ended the game depended on what happened to
  lie behind that small array in memory.  It is probably what stopped
  version 13 that once too ("when I won and got to the third round"); that
  cannot be shown now.
  `VisibilityPatchGrid::drawHeightMap` now has every patch point at its
  data all the arrays that are switched on.
* **It could not be seen on Linux; now it can.**  The same wrong read
  happens there - in the graphics library's own generated code, where no
  sanitizer looks, and into memory that happens to be there.  So gl4es, in
  builds with AddressSanitizer, now looks at every draw call just before it
  goes to the driver (`patches/gl4es-array-check.patch`): the indices, and
  for every array the program uses the stretch from the lowest to the
  highest corner named, must be memory that may be read - or lie inside
  their buffer object.  `tests/headless_cavern.txt` plays a round in the
  cavern with a Spotter Drone over the tank (a small model drawn just
  before the water).  Without the fix the check reports the phone's crash,
  with the phone's call stack: "array 8 (size 2, stride 48) for vertices 0
  to 8256: 396296 bytes ... are not readable ... (5160 bytes in)", 10,176
  times in the round.  With it: none.  The check now runs with every test
  of the checking build (see *Tests*); nothing else of the kind was found.
* **The note says more.**  Beside the four registers it had, a note now
  has all the others (what the code at the top of the stack was given: for
  a copy, from where, to where, how much) and the lines of the system's
  memory map round the address of the fault - which says "just past the
  end of what".  Its line about the game names every state (version 15's
  said "state 5": a land was being loaded), is written anew the moment
  the game goes from one thing to the next - that note still said what
  was a second before - and ends with the land's name ("...; land
  cavern").
* **The winners' tanks, whole.**  "I don't like the models cut off on the
  score screen": the tanks over the score table were drawn at one size and
  cut at the edge of their place - tall models at the top, long ones at
  the sides.  A model is now measured as it is drawn - every corner, the
  gun raised - for how far it reaches from an upright axis through its
  middle and how low and high, and made as big as fits its place whichever
  way it is turned.  Nothing is cut.  Two or three winners on an upright
  phone have bigger places than before.  The tank chooser of the profile
  draws its 99 tanks the same way.
* **Tank size.**  "Add options for the match for player sizes, so we can
  play with bigger player models and see how it is": *Tank size* on the
  set-up screen and on the host's page - *Normal*, *Big* (half as big
  again), *Huge* (twice), *Giant* (three times).  It is the size of
  every tank in the game, and a bigger tank is bigger in every way: the
  model; what a shot has to hit (the ball round its middle, one across
  each way in the original, is as much bigger and as much higher up); its
  turret and the end of its gun, where its shots start; the shield round
  it; its parachute; the level ground it stands on (three squares each way
  instead of two for *Big* and *Huge*, four for *Giant*); the room kept
  between tanks when they are put down, shoved or pulled.  Blasts, the
  land and everything that is not a tank stay as they are - so bigger
  tanks are easier to see and easier to hit, and a round is shorter.  The
  first round says so ("Tank size: Huge").  In a game with friends the
  host chooses for everybody; nothing new is sent for it (a tank's size
  always went with the tank, the option goes with the game's options).
  The option is `TankSize`, in per cent (`OptionsGame`, `HouseRules::tankScale`,
  `TargetLife::setTankScale`).

* **A gun under water has its aim line.**  Found while testing: a
  whirlwind of the *Twisters* twist set the test's tank down in the
  shallows, and its aim line was gone.  The aim guide ended every flight
  where it met the water - also one that began under it - though real
  shots do not mind water at all.  A flight is now ended by the water only
  once it has been above it.  (`tests/headless_sunk.txt`: the player's own
  Sinkhole, twice, puts the tank in a pit below the sea; the line and the
  landing mark are there.)

Phones that play together both need version 16 (the game's version was
`ew-m16`), and a game saved by version 15 is not continued.

**New in version 15** - thirteen more things, six of Apocalypse's weapons in Classic, eight more twists, a clock for turns, and Bluetooth with Wi-Fi Direct behind it

Version 14 was played on a phone; this is what was asked for after it.

* **The logo.**  "Touching the logo brings it down": on the menu a finger
  on the burning logo made it drop out of its place.  The game's touch
  layer was laying out the top row of buttons of a game while the menu
  was on the screen, and the menu made room for them.  They are only laid
  out in a game now.
* **The winner.**  When a round is over the winner's tank turns above the
  score table with the name by it; after the last round it is the game's
  winner (several, when they are level).
* **A clock on the turn.**  *Turn time* on the set-up screen and on the
  host's page: *No limit*, 20, 40 or 60 seconds.  The seconds stand over
  the FIRE button with a ring that runs down.  When a second is left the
  tank **fires the way it is aimed** - a turn is not lost to the clock.
  (*Play with Friends* had a minute before, and still has by default.)
* **The twist says what it is.**  The round's twist is a chip at the top
  of the screen; a tap on it says in full what is different this round.
* **Eight more twists**: *Powder kegs* (kegs stand about the land),
  *Musical chairs* (every other turn everybody changes places),
  *Thunderstorm* (lightning strikes one of the tanks as every turn
  begins), *Heavy shells* (everything falls faster), *Twisters* (a
  whirlwind crosses the land every turn and carries off what it finds),
  *Supply drop* (a crate lands every turn: whoever hits it first gets the
  weapon in it), *Most wanted* (a price of $10,000 on the leader's head)
  and *Sudden death* (everything hurts double from the first shot).
* **"Even on rich mode, I find myself having to resort to baby
  missiles."**  Three things were behind that.  A round's shop was drawn
  from everything there is at random, and could come up without one plain
  shell to lob; now **every shop has something of every kind** - always a
  Missile, always a Baby Nuke or a Nuke, two small, two middling and two
  big weapons, an earth mover, two tricks, something to move with, a
  shield, something for safety and two pieces of gear, and one round in
  three a monster (sixteen or seventeen things; `HouseRules::shopOffer`).
  Bundles are small - what was bought was fired off in a turn or two;
  that is as it was.  And the gun began every round with the Baby Missile
  loaded whatever the tank owned: it now begins with **what you fired
  last**, or the plain weapon you have most of.
* **Six of the Apocalypse mod's weapons in the classic game**: the
  *Shotgun* ($2,000 for 5), the *EMP Grenade* ($5,000 for 2), the *Wall Of
  Dirt* ($4,000 for 2), the *Hornet Nest* ($30,000), the *Volcano*
  ($36,000) and the *Sat. Strike* ($45,000) - the last three among the
  monsters.  They are the mod's authors' work and stay under the mod's
  licence (Creative Commons Attribution-ShareAlike 3.0): what was copied,
  from where and by which tool is in
  `game/data/globalmods/none/data/apoc-weapons.txt`, the copies are marked
  in the classic game's `accessories.xml` and `textureset.xml`, and the
  credits say so (`tools/import_apoc_weapons.py`).
* **Thirteen more things** (classic price, Apocalypse's in brackets):
  * **Time Bomb** - $9,000 for 2 ($5,000).  Sits where it lands, ticks
    for a turn and then goes off like a Nuke.  It can be shoved, pulled,
    knocked along or swapped away before it does.
  * **Wind-up Mouse** - $5,000 for 3 ($2,500).  Runs from where it lands
    to the nearest tank and goes off like a Missile.  Water and steep
    walls stop it.
  * **Snowball** - $4,000 for 3 ($2,000).  Rolls downhill and grows: a
    stage for every ten units of way, from a Baby Missile's bang up to a
    Nuke's.
  * **Bowling Ball** - $3,000 for 3 ($1,500).  Rolls on the way it was
    thrown and does not go off: it knocks every tank in its way 18 units
    along (and takes 20 of its life) - over an edge, if there is one.
  * **Fireworks** - $5,000 for 3 ($2,500).  Bursts over the place it
    comes down on into a dozen coloured stars that rain small bangs all
    round it.
  * **Thunder Cloud** - $8,000 for 2 ($5,000).  Stays for three turns,
    drifts with the wind and takes 30 a turn from what is under it.
  * **Tornado** - $7,000 for 2 ($4,000).  Travels with the wind from
    where it lands (the way the shot went when the round is calm), picks
    up the tanks in its path and drops them further on.
  * **Freeze Bomb** - $5,000 for 2 ($3,000).  Hurts nobody: the tanks in
    its blast miss their next shot, and take half of everything until
    the ice melts.
  * **Pillar** - $3,000 for 3 ($1,500).  A column of rock rises under
    the place it hits, and what stands there with it.
  * **Supply Flare** - $3,000 for 2 ($2,000).  Calls a crate: whoever
    hits it first gets a weapon out of it.
  * **Bounty** - $3,000 for 2 ($2,000).  A price of $10,000 ($7,000) on
    the head of the tank it lands by, for whoever destroys that tank
    this round.
  * **Anchor** (gear) - $5,000 ($3,000).  The tank cannot be shoved,
    pulled, knocked along, swapped by somebody else or carried off.
  * **Repair Bot** (gear) - $8,000 ($5,000).  Mends 10 life as each of
    your turns begins, for the round it was bought in.

  The computer players buy and fire the ones that are lobbed, and buy a
  Repair Bot when it costs a quarter of their money at most.  Models,
  icons and sounds are made by `tools/make_v15_assets.py`, the things
  themselves by `tools/add_v15_items.py` out of the game's building
  blocks and nine new ones of the phone game's own
  (`common/weapons/WeaponPhone.hpp`).
* **Bluetooth + Wi-Fi Direct.**  "I thought Bluetooth can also be used to
  make the connection better on top of wifi direct" - it can.  The host's
  page has one choice now, *Connect over*: **Wi-Fi**, **Bluetooth** or
  **Bluetooth + Wi-Fi Direct**; the Join page has a tick with that name.
  With it a phone comes by Bluetooth - found and connected as ever, in
  the game at once - and behind the game's back the host says over
  Bluetooth where it can be reached over Wi-Fi: its addresses, and the
  name and passphrase of the Wi-Fi Direct group it has made.  The joining
  phone joins that group by its name (Android 10 and later; nobody has an
  invitation to accept), the two phones open a second connection over
  Wi-Fi, and the game **moves onto it without a break**, with Bluetooth
  standing by.  If the Wi-Fi way fails the game goes on over Bluetooth
  and moves back when Wi-Fi returns; the players are told each time.  Two
  phones on the same Wi-Fi network are moved onto that network the same
  way, with no Wi-Fi Direct at all.  *Bluetooth* alone is version 14's
  Bluetooth, untouched: a host that chose it has no service for the new
  kind, and a phone that comes with the tick is joined the plain way.
  See *Bluetooth with Wi-Fi behind it* under *How the port works* for how
  it is made and what could and could not be tested.
* **The look-around's taps** (the "camera issue" of version 14's notes).
  While looking around, a tap on your own tank brings the view home -
  but from far off and low the line through that tap comes down on the
  land *behind* the tank, and the view went there instead.  The tank is
  now told by where it is in the picture (as big as it is drawn, never
  smaller than a fingertip).  And a tap that met no land - the sea round
  the island - went nowhere: the view now goes to that place on the
  water, as near as the land's edges let it.  The test of the look-around,
  which passed once in three runs in landscape and never in portrait
  because of these, passes every time.
* Smaller things.  The game's own rollers hop, stop in every dent and
  stick on a steep slope; the Snowball and the Bowling Ball are held on
  the land instead (`<rolls>` of `WeaponRoller`).  A cloud's strike and a
  thunderstorm's bolt take a set part of a life in a round of glass tanks
  as well (a cloud took three quarters of a tank a turn there).  The line
  that shows where a shot will fall follows the Fireworks to where they
  burst.
* **A game saved by version 14 is not continued** by version 15 (the
  things in the shop have changed); profile, settings and scores stay.

**New in version 14** - eleven more things in the shop; every weapon looks like itself; a note when the game stops

Version 13 was played on a phone, and two things came back.  It crashed -
"when I won and got to the third round".  And eleven of the fifteen things
that were on offer for the shop were wanted, with a wish for all of the
weapons, old and new: where one has nothing to tell it by at a glance, it
should get something - an effect, a model, or both.

* **The crash.**  It did not happen again here: a whole game won round by
  round with real hits, games played by scripts that buy and fire whatever
  there is, the same under AddressSanitizer and the undefined-behaviour
  checks, with the C++ library's own checks on, built with the phone's
  compiler and its optimisation, and on the mocked Android at a phone's
  size - nothing.  What differs on a phone (its graphics driver, its
  sound, how much memory the system leaves an app) cannot be run here.
  So instead of a guess the game now keeps **a note of every run**: where
  it is, how much memory it uses, whether it is on the screen - and, when
  a fault stops it, where in the program that was.  The next start shows
  the note on the menu, **"The game stopped last time"**, with *Send the
  note* (the phone's share sheet) and *Put it away*.  Nothing leaves the
  phone unless you send it.  A picture of that card, or the text, says
  what to mend.  (See *What happened last time* under *How the port
  works*.)
* **Three weapons**: the **Air Strike** (a marker, then a bomber that
  lets six bombs go in a row along the way your shot went), **Powder
  Kegs** (three kegs that sit where they land until something sets them
  off) and **Chain Lightning** (jumps from tank to tank, weaker every
  time, and leaves you alone).
* **Five tricks that hurt nobody**: the **Sinkhole** (a deep, narrow
  shaft - the fall hurts, getting out is the hard part), the **Big
  Shove** (a boxing glove: tanks near where it lands are pushed away,
  over an edge if there is one), the **Magnet** (pulls them together),
  the **Swapper** (you change places with the tank nearest to where it
  lands) and the **Weather Rocket** (windy turns calm, calm windy).
* **Gear** - bought like a defence, and works by being owned: the
  **Spotter Drone** (hovers over your tank; your aim line shows the whole
  flight; stays for the game), the **Lucky Charm** (the hit that would
  destroy you leaves you 1 life, once) and **Insurance** (pays if you are
  destroyed this round; unused, it is gone when the round is over).
  Everybody can see who has what: the drone is there over the tank, a
  charm and a policy are small pictures beside the tank's name.
* **The shop** has three tools and four of the defences and the gear on
  sale now (it was two and three), so the new things turn up without
  crowding the old ones out.  Computer players buy and fire the three
  weapons, and buy a Lucky Charm when their shop has one.
* **Every weapon looks like itself.**  The classic game's weapons mostly
  flew as the same grey rocket or a plain black shape, trailed the same
  grey smoke and went off in the same orange.  Now: a red and white dart
  for the Baby Missile, a winged missile for the Missile, an olive bomb
  with a yellow nose for the Baby Nuke and a fat yellow one with a box
  tail for the Nuke, dark red warheads for the Death's Head, a mirror
  ball for the Funky Bomb, a frog for the Leap Frog, a flat stone for the
  Skipper, a tub of popcorn and its kernels, a wrapped present for the
  Lucky Dip, a red can for Napalm and a blue one for Hot Napalm, spiked
  balls for the Rollers (a glowing one for the heavy), yellow drills for
  the Sandhogs - and for the new things a boxing glove, a horseshoe
  magnet, a keg, a marker and the bomber itself, a ball of sparks, a
  weather rocket with a cloud round it.  **Smoke in the weapon's colour**
  (yellow-green behind what is nuclear, dark red behind the Death's Head,
  green behind the frog, blue behind the MIRVs, brown behind what digs),
  **blasts in its colour**, and **a ring that runs out over the land**
  from every blast as big as a Baby Nuke's - with the sky lit up for a
  moment by the biggest.  The Apocalypse mod looks after its own things;
  what it shares with the classic game got the same new look, and a few
  of its own that had none got one (a mirror ball for The Travolta).
  (`tools/make_v14_assets.py` makes the models, icons and sounds,
  `tools/add_v14_items.py` and `tools/restyle_weapons.py` write the
  game's data.)

Phones that play together must both have version 14, and a game saved by
version 13 is not taken up again.

**New in version 13** - one way to play; a shop that is never the same twice

Version 12 was played on a phone too, and what came back was a list.  The
shop should be open from the first round and sell something else every
round - nobody should be handed weapons.  The original rules, the quick
match and pass and play can go, and with them the choices of how many
rounds, of whose turn and of the wind.  Twists from the first round.  No
words under the menu's buttons, and smaller menus that leave more of the
picture.  No experience and ranks: every tank there for everybody.  Tanks
should last about two hits, not one.  Credits for the game and its music
in the settings instead of the two logos on the menu, a new burning logo
there, and the eye near the ZOOM buttons.

* **One way to play.**  Every game goes by the phone's rules (see *The
  rules*): **three rounds**, **everybody aims at once**, and a round is
  **calm or windy as it comes** - as likely the one as the other.  *Play*
  asks five things: *Classic* or *Apocalypse*, how many computer players,
  their skill (or *Targets*), how much money, twists or none.  The *Quick
  match*, *Pass and play* and the original rules are gone.
* **The shop is open from the first round, and never the same twice.**
  Before every round each player's shop has a selection of its own, drawn
  anew: three small weapons, two middling, two big - one round in three a
  monster as well - two tools and three defences.  Nothing is handed out
  any more (version 12 dealt everybody a hand of weapons): what you want
  you buy, when your shop has it.  The shop is two lists, *Buy* and
  *Sell*.  The computer players shop from selections of their own.
* **Tanks have 150 life**, half as much again, and **no shot takes more
  than 125** off one tank - whatever the shot is made of, and with the
  drop into the crater it digs counted in.  (More life alone was not it: a
  Nuke takes 100, and the drop into a Nuke's crater took the other 50.)
  So everything takes at least two hits - the Nuke, the Death's Head, the
  Apocalypse mod's doomsday machines - and the small weapon that never
  runs out three.
* **Twists from the first round**, with *Twists* on.
* **The menu is a small panel**: *Continue* when there is a game to go on
  with, *Play*, *Play with Friends*, and under them *Help*, *Profile* and
  *Settings* - a word each, nothing under it.  The set-up of a game and the
  scores are cards as high as what is on them.  The rest of the screen is
  the picture.
* **No experience, no ranks.**  Every one of the game's 99 tanks is in the
  profile to choose from; the profile keeps your name and a few numbers.
* **Credits** - a button on the Settings screen: the game this is a port
  of and where its source is kept, the licence, the music, the Apocalypse
  mod, what the app is built with.  The desktop game's logo and the logo
  of its music's maker are there now, not on the menu.
* **The game's name burns** on the menu and while a game is loaded: clear
  letters, hot at the top and scorched at the bottom, with flames that
  are worked out as they go and never repeat (`tools/make_logo.py` made
  the letters; `game/src/client/touch/BurningLogo.cpp` burns them).
* **The eye sits over the ZOOM row**, bottom left with the rest of what
  has to do with the view - not in the far corner.

Phones that play together must both have version 13, and a game saved by
version 12 is not taken up again: the rules are part of the game.

**New in version 12** - look around with one finger; a new hand of weapons every round

Version 11 was played on a phone as well.  What came back: the line should
not be dotted at all (its length was right); the side view zoomed out by
itself, did not come near enough, showed one side only, and a finger on it
still turned the gun; nothing to do with the view should need two fingers;
a computer player that had been buried sat out the rest of the round; and
weapons should not wait for later rounds - every round should bring
everybody different ones.

* **The aim line is a line**, not dots - as long as it was: to the top of
  the flight and a quarter of the way down.  (The trail of your last shot
  stays small orange dots, so the two can be told apart.)
* **The eye is LOOK.**  A tap on it swings the view round to your tank's
  side *from as far away as it was* - nothing zooms - and from there **one
  finger turns the view** round the tank: behind it, on to the other side,
  to the front, up and down.  The gun stays as it is while you look; the
  arrows still turn and raise it.  **A tap on the land** sends the view to
  that place - an enemy, the valley in between - and a tap on your own
  tank brings it home.  The eye again: *AIM*, back behind the gun, where a
  finger aims.  Your shot is watched from where you look.
* **ZOOM - and +** above TURN and BARREL: a tap is a step, holding goes
  on.  The view comes right up to the tank now.  **Nothing needs two
  fingers** (they still zoom and tilt).
* **Nobody stays buried.**  A computer player under a heap of dirt had
  nothing on its list to dig with, and skipped every turn that was left
  of the round.  Every tank now has Riot Bombs that never run out - they
  hurt nobody and blast dirt away - and a buried computer player fires
  them until it is out.  When *you* are buried the game says so and loads
  the Riot Bomb for you (anything else would go off at your own gun), and
  loads your weapon again when you are out.
* **Weapons are dealt.**  No starter kit, and nothing waits for a later
  round: as every round begins each tank gets three or so of a small
  weapon, two of a middling one and a big one - one time in eight a
  monster in its place - and the people two of a tool on top (dirt, a
  digger, a teleport, a repair).  No two tanks get the same thing while
  there are things enough.  The feed says what you were dealt, your gun is
  loaded with the small weapon, and what you do not fire you keep.  The
  computer players fire what they are dealt.  **The shop** still opens in
  the second round - and sells everything from then on.
* Phones that play together both need version 12, and a game left
  unfinished in version 11 cannot be taken up.

**New in version 11** - a quicker first round, and aiming you can read

Version 10's rules made a hit take a part of a tank's life.  Played on a
phone, the first round then dragged: the weapon everyone has took three
hits to finish a tank, the short dotted line said too little about where a
shot would go, and a quick match gave nobody anything else to fire until
the second round's shop.

* **Small weapons hit harder.**  A Baby Missile takes 48 of a tank's 100
  and a Missile 60: two hits, not three.  The big ones are what they were
  (a Baby Nuke 77, a Nuke kills).
* **Everyone starts with a few weapons** - five Missiles, two Skippers, two
  Lucky Dips and a Repair Kit - and the gun loaded with the Missiles.  The
  first round is played with those; **the shop opens in the second round**
  in every game by the new rules.  (Version 12 deals weapons every round
  in the kit's place.)
* **A longer dotted line**: up to the top of the flight and a quarter of
  the way down from there.  It still does not say where the shot lands.
  (Version 12: a line, not dots.)
* **The trail of your last shot** stays on the screen (small orange dots
  down to its ring), to hold the new line against.
* **A spotter** calls every miss - "12 short, 4 left of Ted.  A bit more
  power.  Turn right a touch." - as the shot comes down, and the short
  form stays above your weapon for the next turn.  A shot that sails far
  over a tank is called against that tank; one that flies off the map
  into the wall at its edge is told so, and so is one that met a hill on
  its way up ("raise the barrel").  (The walls are plain ones now in
  every game by the new rules, unless a round's twist says otherwise:
  the original game's silent pick of bouncing or wrap-around walls is
  gone from them.)
* **Numbers rise from a tank that is hit**: what the hit took.
* **A side view.**  A tap on the eye swings the view round to the side of
  your tank: the shot flies across the picture, as in the artillery games
  drawn side-on, and its arc is easy to read.  Fired from there, your
  shot is watched from there: the picture stays as it is, and opens up
  when the shot would fly out of it.  A tap again: back behind the gun.
  (The free look around is still there - hold the eye - and no longer
  jumps away from the tank first.)  (Version 12 made the two one: the
  eye is a look around with one finger, from either side.)
* **The music of the shots** comes in at once and plays on for a while into
  the next turn; both pieces carry on from where they were instead of
  starting from their first bar every few seconds.
* Phones that play together both need version 11, and a game left
  unfinished in version 10 cannot be taken up.

**New in version 10** - new rules: a game again, not a shooting gallery

Up to version 9 a game on the phone was the desktop game's rules with an
aiming line added that showed where the shot would land.  By those rules
every weapon that hurts at all kills with a direct hit - weapons differ in
how wide their blast is - so with the line every turn was a kill, by the
smallest weapon there is.  Version 10 changes how the game is played.  (The
old way is still there: *Rules: Original* when you set a game up.)

* **A hit takes a chunk, not a life.**  A blast takes off as much as it is
  big: a Baby Missile 37 of a tank's 100, a Missile 50, a Baby Nuke 75; a
  Nuke still kills (version 11 raised the small ones: 48, 60, 77).  The
  shop says what each plain weapon takes.  The
  parts of a weapon of many - eight rollers, five warheads - do not add
  up on one tank: one shot, one chunk.
* **The dotted line shows how a shot sets off**, not where it lands - in
  every game, no setting.  The rest is your eye, the orange ring where
  your last shot came down, and the tracers in the shop.  (Version 11
  made the line longer and added the last shot's trail and a spotter.)
* **Sudden death**: from the tenth turn of a round everything hurts double,
  so a round between careful players ends.
* **The shop opens round by round**: a game begins with the small things
  and builds up to its biggest weapons.  The shop says what the next rounds
  bring.  (Version 12 took that back: weapons of every size are dealt
  from the first round, and the shop sells everything.)
* **Twists**: every round after a game's first gets a surprise - bouncy
  walls, a world that goes round, bigger bangs, low gravity, a storm, glass
  tanks, a gold rush, a care package or a meteor shower.
* **Four new things in the Classic shop**: the *Repair Kit* (mends your
  tank instead of firing), the *Skipper* (skips along like a flat stone, a
  bang at every hop), *Popcorn* (pops, and ten little bombs hop out) and the
  *Lucky Dip* (a dud, a mound of dirt, a river of fire - or a nuke).
* **Computer players** worth fighting by these rules: all of them find
  their range now, and the classic game's easy and normal ones leave the
  Nukes alone.
* **Prize money goes by the damage done**: a scratch pays a little, a solid
  hit well, the blow that finishes a tank best.
* *How to play* teaches the game as it is now.
* **Settings > Graphics > Quality** is everything at its highest: every
  detail option, the screen's own resolution, 4x anti-aliasing, no frame
  limit - whatever the phone makes of it.  (*Balanced* is still what was
  picked for your phone.  The change needs the app started again.)
* Phones that play together need the **same version** of the app.  (They
  always should have had; now a phone with another version is told so and
  turned away.)  A game left unfinished in version 9 cannot be taken up
  with *Continue* after the update.

See *The rules* below for all of it.

**Version 9** brought Apocalypse back and fixed a crash:

* The **Apocalypse mod** that comes with Scorched3D can be played again.
  Version 8's new menu had replaced the start screen that offered it and had
  no way to start it.  *Play*, *Pass and play* and *Play with Friends* now
  begin with **Game: Classic / Apocalypse**; see *One game* (called *Classic and Apocalypse* up to version 23)
  below.
* The phone's screens know the mod: each of its some ninety weapons and
  defences has its line in the shop and in the list of weapons, the quick
  buys are put together from its things, and the defences that go up by
  themselves take the strongest shield (not the dearest).
* Computer players for it at every skill: the mod's own - Cyborg, Pyro,
  Chemist, Shocker, Sniper - are all sharpshooters and are the *Hard* ones;
  *Easy* and *Normal* are new: they aim like the classic game's players and
  use the mod's weapons.
* **Target practice**: *Targets* under *Their skill*.  They never fire
  back, and every weapon is yours to try, as often as you like - in either
  game.  (The old start screen's "Target practice" games, which version 8
  had dropped as well.)  Nothing is earned.
* The shop has a fourth list, **Tools**: what moves earth, shows the way or
  moves your tank.  *Weapons* is what hurts.  The list of weapons on your
  turn follows the same order.
* **Fixed: a game taken up with *Continue* crashed** as soon as you destroyed
  a tank.  (Version 8.  An old fault of the game's saved games - the server's
  record of kills had no entry for tanks that came out of a save - which
  *Continue* made easy to reach.  The tests of version 8 ended rounds with a
  test command and never made a real kill in a continued game; they do now.)
* Smaller things: the list behind your health scrolls when a tank has many
  kinds of shield; *Play with Friends*' host page scrolls on a low screen;
  computer players with random names no longer share one ("India(1)").
  When the game has to choose your weapon - a game begins (also a continued
  one), the last of a weapon was fired, fuel or a teleport was used - it
  takes the small one that never runs out, not the first thing it finds (a
  tracer, or something dear).  The hint for fuel and the like says *Tap the
  land*, not *Click ground*.  The game's menu keeps the game's own logo
  after an Apocalypse game.

**Version 8** made the game a phone game:

* A menu of its own: **Quick match** (one tap: three rounds against
  opponents that get tougher as you win), **Play**, **Pass and play**,
  **Play with Friends**, **How to play**, your profile, Settings - and
  **Continue** when a game was left unfinished.
* **How to play**: a practice round of about a minute against targets that
  never fire back; a card says what to do next and goes on when you did it.
* **New controls**: swipe on the picture to turn the gun and raise the
  barrel, tap the land to point the gun there, arrows for single degrees, a
  power bar, FIRE.  (The aim pad of the earlier versions is a setting.)
* **New camera**: it sits behind your tank and looks along the gun while
  you aim (two fingers zoom and tilt it), follows the shots once they fly
  and comes back for your next turn.  The eye button changes to a free look
  around (since version 12: a look around with one finger, with ZOOM
  buttons beside it).
* **Aiming help**: an orange ring where your last shot came down, a mark on
  the power bar for the power it had, and in easier games a dotted line
  that shows how the shot will fly.
* A **clean screen**: the game's dials, gauges, menu icons, chat windows and
  score tables are gone.  What you need sits in one row at the top (menu,
  your tank's state, the wind, the view) and at your thumbs at the bottom;
  tanks carry name tags you can read from any distance.
* A **shop** for fingers: ready-made kits to buy with one tap, what every
  weapon does in a line, your own things with a Sell button.
* **Scores** after every round with what you earned: experience, **ranks**
  and the **tanks** they unlock (99 to choose from in your profile).
* **Pass and play**: 2 to 4 people on one phone.
* The game **saves itself**: close the app whenever you like.
* The round's **last hit plays in slow motion**.
* **Quick chat** in games with other phones: one tap sends a line (the
  game's own taunts and some new ones), a reply is offered when somebody
  says something, or type your own.  *Play again* for the host, **two
  teams** or **friends against the computer** as kinds of game.
* Settings start with **one page** - three kinds of graphics (Battery,
  Balanced, Quality) instead of dozens of switches, which are still there
  under *All settings*.
* The phone **vibrates** when your tank is hit (and ticks under the
  buttons); a switch in Settings.

Version 7 made *Play with Friends*' Wi-Fi a switch, removed the online play
that no longer has servers, and cut the draw calls of a frame to a fraction
(see *Graphics and battery*).

## Installing

1. Copy the APK to the phone (or download it there) and open it.
2. Allow your browser / file manager to "install unknown apps" when asked.
3. Play Protect may warn about an app from an unknown developer: choose
   *More details > Install anyway*.  The app has no Java code of its own and
   collects nothing.  It asks for permissions only when you use them:
   "Nearby devices" (Android 12+) or location (Android 6-12, which Android
   requires for finding Bluetooth / Wi-Fi Direct devices) for *Play with
   Friends*.  The rest (network and Wi-Fi state for those games, vibration)
   Android grants without asking.
4. The first start unpacks ~121 MB of game data (a progress bar is shown).
   Later starts skip this.

Updates: an APK signed with the same key (`signing/key.pem`, kept in this
archive) installs over the old one and keeps your settings.  An APK signed with
another key has to be installed after uninstalling the old one.  Phones that
play together should have the same version.

## Playing on a phone

The game runs full screen in **landscape or portrait**: it turns with the phone
when auto-rotate is on, also in the middle of a game (Settings > *Screen
orientation*: Auto / Landscape / Portrait).  The picture uses the whole
screen, including the area around a camera cutout, but the controls and the
game's screens stay clear of the cutout and of the screen's rounded corners.
The screen stays on while you play (after 5 minutes without a touch the
phone's normal screen timeout applies again, unless computer players are
still fighting; then after 30 minutes).

### The menu

A small panel - at the side of a wide screen, at the bottom of an upright
one - under the game's burning name:

* **How to play** - the practice round.  On top until you have played;
  *Help* in the bottom row afterwards.
* **Continue** - there when a game was left unfinished: it goes on in the
  round it was left in.
* **Play** - a game against the computer.  Eight things to choose: the
  **mode** (*Standard*: giant tanks, and
  of a shot's flight only a hoop by the gun to aim through - or *Easy*: big
  tanks and an aim line; see *The rules*), the land (*Any* - another every round - or one
  from a list with their pictures: a small die on a picture marks a land
  whose shape is worked out anew every round, a picture without one is a
  map that is always the same; the lands made for four tanks or more are
  in a group of their own at the list's end, and in each group the lands
  with a die come first, then the maps, both by their names), how many
  rounds (1 or 3),
  how many
  computer players (1-7), their skill - or *Targets* for practice -, how
  much money (*Normal* or *Rich*), twists or none, and how long a turn
  may take.  Two of the rows say in a line of small print what they
  choose (version 25) - *Mode*: "Standard: giant tanks, an aim hoop.
  Easy: smaller tanks, an aim line."; *Twists*: "A random event changes
  the rules each round."
  The rest is the same for every game: everybody aims at once, the wind
  as it comes.
* **Campaign** - a tour of eighteen lands, one round a stop: see *The
  campaign* below.
* **Play with Friends** - phones and tablets nearby, see below.
* **Profile** - your name, a few numbers, your tank.
* **Settings**.  The phone's Back button asks whether to quit.

### One game

Scorched3D comes with a mod, **Apocalypse** (version 4.1, by the people
named in `game/data/globalmods/none/data/apoc-authors.txt`).  Up to
version 23 the app had it whole, as a second game: *Play* and hosting a
*Play with Friends* game started with the choice of *Classic* or
*Apocalypse*.  Since version 24 there is one game, the one that was called
Classic - and it has what was taken over from the mod on the way: its
twenty-six lands (version 17), twelve of its weapons (versions 15 and 23),
and two twists made of what else its game had, *Doomsday* and *Reactive
deaths* (version 24).  What went with the mod's own game is in *New in
version 24*.  *How to play* is the same game.

**The lands.**  The game has 83 lands: its own eighteen; since version
17 the 26 of the Apocalypse mod - towns with buildings
to knock down, a maze, pyramids, the Moon; since version 19
twenty-nine from three mods for older versions of the game - ShockMod's
twelve kinds of hills and islands, Scavenger Hunt's maps (North America,
the British Isles, a ship, an airfield, Alcatraz ...), Operation:
Scorched's rifle range, two forts and airfield (see *New in version 19*
for what was done to them); and since version 26 ten from a fourth, Toy
Box - a map of Europe, a Maya pyramid, an atoll, the Alps, a swamp, a
cave in hell.  *Land* on the set-up screen chooses one
for the whole game; otherwise every round draws its own.

**Their skill.**  *Easy*, *Normal* and *Hard* are the game's computer
players from worst to best (who they are is in *The rules*); *Mixed*
takes some of each.

**Targets** is practice: the computer's tanks never fire,
every weapon is in your list and never runs out, there is no shop, and a
round lasts until the targets are gone or you have fired 25 shots.  It
leaves your profile's numbers alone.

In *Play with Friends* the host sets the game up, and the list of who is
in says whether its rounds have twists.

### The campaign

*Campaign* on the menu is a tour of the Classic game's own eighteen lands
(new in version 17).  The story is one line long: the afterlife has an
artillery league, and you are the new arrival.  Who waits at the stops are
names from the game's own list of computer players - the long dead and the
mythical among them (the list spells two of them "Atilla" and "Napolean") -
with a few of their kin where a stop needs a crowd; each says a line before
and another after.

* **A stop is one round on one land** - always the same land, in the same
  look and shape, with everybody in the same place: a stop can be learnt.
  Each has something of its own: a rule (a gale, low gravity, musical
  chairs, glass tanks ...), an opponent with a habit (one fires only
  rollers, one freezes you, one comes with five small friends), or a
  **puzzle**: targets that never fire back and a handful of shots.  Every
  sixth stop is a **boss**: Ajax, a third bigger again than everybody
  else's giants, with three times a tank's life, who heaps earth on
  himself every third turn; Napoleon, the smallest tank there is, with
  two marshals; Persephone, as big as Ajax, under the cavern's roof, who
  mends a little every turn.
* **Played the standard way** (version 18), whatever *Play* is set to:
  giant tanks, and of a shot only its first steps shown.  Everybody is three times the game's
  models, the two giants four times, Attila 2.4, his riders 1.8, Napoleon
  1.5.
* **A kit in place of the shop.**  What you have to fire is the stop's own
  kit; there is no shop and no money in the round.  The stop's card says
  what is in it before you start.
* **Three stars a stop**: one for winning it, one for winning it well (in
  few shots or turns, or with most of your tank left), one for a feat of
  its own (finish Ted with a Baby Roller; let Bach fall before Mozart; never
  be frozen; two riders with one shot ...).  They need not be won in one
  go.  Every one of the 54 was won by a scripted player before this version
  was given out (see *Tests*).
* **No lives, no clock.**  A stop that is lost is simply tried again
  (*Again* on its card); nothing is taken away.  Winning is being the only
  one left standing: a round that runs out of turns, or ends with both
  sides gone, is lost.
* **Chapters.**  Three chapters of six stops: *Arrivals*, *The Old Masters*,
  *The Way Down*.  A chapter's stops open one after the other; the next
  chapter opens when the boss is beaten and you have 8 stars (the third: 18)
  - every stop before it won, and two (six) stars more.
* **Prize money and supplies.**  A stop pays when it is first won ($500 in
  the first chapter, $1,000 in the second, $1,500 in the third; a boss
  twice as much) and for each of its other two stars ($250, $500, $750).
  The money buys **supplies** - Missiles, a Baby Nuke, a MIRV, a Heavy
  Roller, a Funky Bomb, a Nuke, a Shield, Batteries, a Death's Head, and
  since version 18 a Spotter Drone ($800: for one stop a line shows how
  your shot sets off, to just past the top of its flight) - that go along
  to every battle, on top of its kit (not to the puzzles: those are played with
  their kit alone).  What you fire of them is only used up when you win
  the stop, and the kit's own is used first: trying costs nothing.  (The
  drone is used up by the stop it helped to win.)
* **No tank is a prize.**  Version 17 kept the fourteen fanciest tanks of
  the game's list back, to be won with stars; version 18 gave them back:
  every tank is in the profile's chooser from the start.  Stars open the
  chapters and pay prize money, nothing else.
* **How a stop differs from another game.**  Everybody aims at once, as
  always.  The computer's players are one side and never give up.  A tank
  that is hurt fires as far as a whole one (in every game since version
  22; until then only here - with a kit and no shop there would have
  been no getting at a far opponent again).  Everything hurts double from the fifteenth turn,
  not the tenth.  The stop's card over the scores takes the place of the
  winners' table.  A stop is not saved half way, and it leaves the game
  that waits under *Continue* alone.
* The beginners among the opponents are slower to find the range than any
  computer player of the ordinary game: two kinds were added for the
  campaign (`Recruit`, `Regular` in `tankais.xml`; see *How the port
  works*).

| | Stop | Land | What is special | Second star | Third star |
|---|---|---|---|---|---|
| 1 | Fred | Hills | A plain duel on snowy hills, without wind. | Win with 8 shots or fewer | Win within 5 turns |
| 2 | Ted | Valley | A breeze in the valley: look at the wind before you fire. | Win with 100 life or more left | Finish Ted with a Baby Roller |
| 3 | Three for three | Canyon | A puzzle: three targets that never fire back, five Missiles. | Do it with 4 shots | Three targets, three shots |
| 4 | Galileo | Craters | Rollers only, for both of you. They run downhill - into craters. | Win with 8 shots or fewer | Finish Galileo with the Heavy Roller |
| 5 | Mozart and Bach | Ring | Musical chairs: every other turn everybody changes places. | Win with 100 life or more left | Bach falls before Mozart |
| 6 (boss) | Ajax | Denali | A boss: bigger than anybody, with three lives' worth of armour, and he digs himself in. | Win within 12 turns | Win without firing the Nuke |
| 7 | Newton | Peak | Heavy shells: everything falls faster here, and nothing flies far. | Win with 8 shots or fewer | Win within 4 turns |
| 8 | Elizabeth | Ridge | A gale over the ridge, and it turns every turn. Light takes no notice of wind. | Win within 8 turns | Finish her with a Laser |
| 9 | Over the top | Spike | A puzzle: one target beyond the spike, three Missiles, low gravity. | Do it with 2 shots | Do it with the first shot |
| 10 | Medusa | Glaciation | She fires Freeze Bombs: a tank in ice misses its next shot. | Win with 100 life or more left | Never be frozen |
| 11 | Attila's horde | Arizona | Outnumbered six to one: small, quick to fall, and all aiming at you. | Win within 12 turns | Two riders with one shot |
| 12 (boss) | Napoleon | Old Style | A boss: the smallest tank in the league - hard to hit - and two marshals. | Win with 100 life or more left | Napoleon falls before his marshals |
| 13 | Helen's fleet | Islands | Outnumbered four to one, island to island. | Win within 14 turns | Win with 100 life or more left |
| 14 | Newton's rematch | Ascension | Low gravity: shells fly far and fall slowly. | Win with 7 shots or fewer | Win within 4 turns |
| 15 | The other half | Halved | A puzzle: four targets, four Missiles and one Nuke. | Do it with 4 shots | Do it with 3 shots |
| 16 | Cleopatra | Dunes | Sudden death: everything hurts double from the first shot. | Win within 5 turns | Win without a scratch |
| 17 | Godiva | Icebergs | Glass tanks under a roof of ice: one good hit ends it, for either of you. | Win with 4 shots or fewer | Win with 2 shots or fewer |
| 18 (boss) | Persephone | Cavern | The last boss, under the cavern's roof: as big as Ajax, and she mends a little every turn. | Win within 16 turns | Win with 100 life or more left |

Beating Persephone ends the tour.

### The rules

One set for every game (the desktop game's own - any direct hit kills -
were a choice up to version 12).

* **Two modes** (version 18; *Mode* on the set-up screen).  *Standard*:
  the tanks are **giants**, three times the game's models in every way -
  the model, what a shot has to hit, the shield round it, the level
  ground it stands on, where its gun ends - and **of a shot's flight only
  the first steps are shown**: a hoop - the gate - set six along them, for
  the shot to fly through (since version 22, and the only mark there is
  since version 23; version 19 drew a short line that set off as the
  shot would, version 18 a straight one along the barrel).  *Easy*:
  the tanks are **big**, one and a half times the models, and a **line**
  shows how the shot sets off (below).  Everything else is the same in
  both.
* **Rounds, everybody at once.**  A game is three rounds, or one:
  *Rounds* on the set-up screen.  In a turn everybody aims, then all the
  shots fly and are watched; then the next turn.
* **The wind** is drawn for every round: as likely none at all (*Calm*, at
  the top right) as a wind of force 1 to 5.
* **Damage.**  A blast on a tank takes off 30 % of what it does in the
  desktop game, plus 5 % for every unit of its size up to the size of a
  Missile, and from there evenly up to all of it at the size of a Nuke.
  Tanks have **150 life** (the desktop game's: 100; versions 10 to 12
  kept that, and the big weapons went on killing with one hit):

  | | size of the blast | a direct hit takes | and with the drop into its crater, about | direct hits to finish a tank |
  |---|---|---|---|---|
  | Baby Missile | 3.5 | 47.5 (shown as 48) | 57 | 3 |
  | Missile | 6 | 60 | 80 | 2 |
  | Baby Nuke | 11 | 77 | 108 | 2 |
  | Nuke | 18 | 100 | 125 - the most a shot takes | 2 |

  As it always was, a blast does all of that up to a third of its size
  away from the tank and less and less out to its edge: a near miss counts
  with a big weapon and hardly with a small one.
  Fire and lightning take two fifths of what they did; lasers what they
  always did (they never killed outright).  A fall costs 3 for every unit
  dropped instead of 20: every hit digs a crater and the tank drops into
  it, which comes on top (about 10 with a Baby Missile, 20 with a
  Missile, 30 with a Baby Nuke - by how the land lies) unless a parachute
  is up.  A battery gives back 5, a Repair Kit 50.  Shields work
  as they did - they take the damage first - and so last longer than they
  used to: small weapons hardly dent one.  Trees, buildings and whatever
  else stands on the land break as they always did.
* **One shot, one chunk.**  Many weapons are made of parts that each hurt
  like a weapon of their own: a Baby Roller lets eight rollers go, the
  Leap Frog has three warheads, a Sandhog six, a MIRV five.  That was for
  reach - whichever part got to a tank killed it, and what the others did
  to the same tank was lost.  Counted part by part they would be the
  surest killers there are (a Baby Roller dropped on a tank: eight times
  40).  So the parts of one shot do not add up on one tank.  A part counts
  in full until the shot has done what a direct hit does in the desktop
  game (100), a third as much from there to twice that, a ninth to three
  times, and so on:

  | dropped on a tank | its parts | takes |
  |---|---|---|
  | Baby Roller | 8 x 40 | 60 |
  | Roller | 6 x 55 | 82 |
  | Heavy Roller | 6 x 70 | 105 |
  | Leap Frog | 67, 63, 60 | 94 |
  | Baby Sandhog, Sandhog | 2 or 6 x 50 | 67, 75 |
  | MIRV, all five warheads | 5 x 60 | 90 |

  (and the drop into the craters on top: 5 with the Baby Roller, 10 to 15
  and more with the bigger ones).  A gun's many small bullets count in
  full until together they are one direct hit; and the first blast of a
  shot to reach a tank is never made less.
* **No shot takes a whole tank.**  Whatever one shot does to one tank -
  its blasts, its fire, lightning and lasers, and the drop into the
  crater it digs - ends at **125**, five sixths of a whole tank.  Without
  that a Nuke was still the end of a tank nobody had touched: 100 for the
  hit, and the drop into its crater for the rest.  So was a Death's Head
  (warheads the size of a Nuke: the count of parts above goes by the
  parts *before* a part, so two that both come down close by - the first
  not quite a direct hit - both count in full), and so were the
  Apocalypse mod's doomsday machines (in its own game, up to version 23),
  whose blasts did up to a quarter more than a direct hit of the desktop
  game.  Now a tank that was whole has
  25 left after the worst that one shot can do.  The first thing of a
  shot to reach a tank is never made less, and what a tank does to itself
  is not held back (the mod's Self Destruct still is one).  A tank that
  is destroyed blows up as one of the things it had, and so do things
  that stand on the land - the petrol stations and factories of the
  lands that came from the Apocalypse mod: what those do to their
  neighbours are blasts of their own,
  not the shot's.  From the tenth turn the limit is doubled with
  everything else, and a round of glass tanks has its own rule.
* **The shop** opens before every round, the first included, and what it
  sells is drawn anew each time - for every tank a selection of its own:

  | shelf | from | how many are on sale |
  |---|---|---|
  | small weapons | Missile, Lucky Dip, Laser, Skipper, Baby Roller, Roller, Baby Sandhog | 3 |
  | middling ones | Baby Nuke, MIRV, Spread MIRV, Heavy Laser, Popcorn, Powder Kegs | 2 |
  | big ones | Nuke, Funky Bomb, Hot Napalm, Sandhog, Heavy Sandhog, Heavy Roller, Leap Frog, Napalm, Air Strike, Chain Lightning | 2 |
  | a monster, one round in three | Death's Head | 1 |
  | tools | dirt, riot charges and blasts, diggers, tracers, fuel, teleports, the Repair Kit, the tricks (Sinkhole, Big Shove, Magnet, Swapper, Weather Rocket) | 3 |
  | defences and gear | shields, mag deflectors, parachutes, batteries, Spotter Drone, Lucky Charm, Insurance | 4 |

  The shelves are made from the game's data by its own measure of a
  weapon, the "arms level" of everything it sells: 8 and up is small, 6
  and 7 middling, 3 to 5 big, 2 and below a monster.  Nobody is handed
  anything: a game begins with the Baby Missile and the Riot Bomb, which
  never run out, and the money - and what was bought and not fired is
  kept.  What you do not want any more the shop buys back.
  One number a round, drawn by the phone that runs the game, makes the
  shops, and every phone of a game works out the same ones; the game's own
  side checks whatever is bought against the buyer's shop.  (Not sold at
  all: *Auto Defense* - with everybody aiming at once there is no "before
  the others fire" for it to raise a shield in.  Target practice has every
  weapon and no shop; *How to play* stays as plain as it was.)
* **Under the dirt.**  Every tank has **Riot Bombs that never run out**:
  they hurt nobody and blast away the earth where they go off.  A tank
  under a Ton Of Dirt cannot fire out of it - every shot goes off at its
  own gun - and digs itself out with them, two or three to a heap.  The
  computer players do; your own gun is loaded with one when your turn
  begins under the dirt, and with what it held before once you are out.
* **The line** of an *Easy* game runs to the top of the flight and a
  quarter of the way down from there, wind and all (a shot that never
  rises: its first half).  Where the shot comes down is yours to judge -
  with the orange ring where the last one did, the small orange dots of
  the way it flew, and the spotter's word on how it missed.  A *Standard*
  game has no such line and no dots: the ring and the spotter are what
  there is to go by.
* **Sudden death.**  From the tenth turn of a round all damage is
  doubled; the banner says so.  A round has twenty turns at most.
* **Full power to the last life** (version 22).  A tank that is hurt
  fires as far as a whole one.  The original game gives a tank only as
  much of its power as it has of its life - and a shot's reach goes by
  the square of its power, so a tank with half its life reached a quarter
  as far and a tank with the one life its Lucky Charm left it nowhere.
* **Prize money** goes by the damage done (the game's own
  `MoneyPerHealthPoint`): a hit pays in proportion to what it took, the
  blow that finishes a tank at least twice as well, point for point.
* **Computer players.**  They find their range the way people do - every
  shot at the same tank lands a little nearer - and the easy ones did so
  slowly or (the classic "Moron") never; here they start nearer and all of
  them learn.  *Easy* and *Normal* use two players added for the phone,
  the *Gunner* (aims like the classic Shooter, with Missiles on its list)
  and the *Lobber* (aims like the Tosser, up to Baby Nukes) beside the
  Moron and the Chooser; *Hard* is the Shark and the Cyborg.  A computer
  player shops from its own selection: what is on its list when the shop
  has it, and beyond that what it can fire (shells to lob, lasers) - the
  biggest first, but nothing bigger than the biggest thing on its own
  list.  So the easy ones stay easy whatever is on sale, and the hard
  ones bring what you would.

**Twists.**  With *Twists* on, every round gets one, picked at random
(never the same twice running).  The loading card, the shop, the banner
and the game's menu say which:

| | |
|---|---|
| Bouncy walls | Shots bounce back off the edges of the land. |
| Round the world | A shot that leaves one side comes back in from the other. |
| Big bangs | Every blast is half as big again, and reaches and hurts to match.  (The shop's figures stay the ordinary ones.) |
| Low gravity | Half the gravity: shots fly twice as far. |
| Storm | A gale, and it turns with every turn. |
| Glass tanks | One good hit kills, as in the desktop game. |
| Gold rush | Hits and kills pay double. |
| Care package | Everyone gets the same present: a few shots of something from the shop. |
| Meteor shower | Meteors come down through the round and go for the tanks, with a poor aim.  (They wait until the shopping is done.) |
| Doomsday | Meteors and lightning come down all over the land, all round long - while everybody aims, too - and they hurt: five meteors together every 10 to 25 seconds (a blast of 4 each: up to 25 from a tank), a bolt every 3 to 15 (10 for every piece of it that passes a tank).  On a land that has meteors or lightning of its own - a show otherwise - those are the ones that hurt.  The Apocalypse mod's events (version 24). |
| Reactive deaths | A destroyed tank goes off as one of the thirteen things the Apocalypse mod's tanks went off as - acid, a crater and nine fire bombs, gas, quicksand, an EMP, a Landscaper, a Fatman ... - and whoever destroyed it is credited with what that does (version 24). |

(Eight more came with version 15 - *Powder kegs*, *Musical chairs*,
*Thunderstorm*, *Heavy shells*, *Twisters*, *Supply drop*, *Most wanted*
and *Sudden death*: see *New in version 15*.)

In rounds without one of the first two the walls are plain: a shot that
flies into the wall round the land goes off there (the spotter says "off
the map").  (The desktop game picks one of its kinds of wall for every
round without a word.)

**The Classic shop's own things** (since version 10)

* **Repair Kit** (2 for 5,000) - used instead of a shot: 50 life back.
* **Skipper** (3 for 5,000) - skips along the ground like a flat stone on
  water: five small bangs in a row (50 apiece), on along the way it was
  flying, six to twelve units apart - closer up a slope, wider down one.
  Whatever stands in the row takes about one of them: a square hit is one
  bang and the rest go on.  It is for when the range is a guess, or the
  enemies stand in a line.  (The game's own Leap Frog sets off all its
  parts on the spot when it hits a tank, because each part starts where
  the last one landed.  The Skipper is meant to travel: its hops start
  clear of what was hit, all at one speed, and the wind leaves them
  alone.)
* **Popcorn** (3 for 6,000) - pops where it lands (45), and ten little
  bombs hop out one after the other and come down all round (31 each
  where they are the first thing of the shot to reach a tank).
* **Lucky Dip** (3 for 5,000) - nobody knows what is inside until it
  lands: a dud, a mound of dirt, a river of fire, a Missile's or a Baby
  Nuke's bang, or - one time in eighteen - a Nuke's.

They are made of the game's own building blocks
(`tools/add_wacky_weapons.py` wrote them into the game's data, with their
four icons).

**... and since version 14**

* **Air Strike** (2 for 9,000) - a marker with red smoke.  Where it comes
  down a bomber crosses the way the shot was going and lets six bombs go,
  six units apart, the marker in the middle of the row: 55 at the middle
  of each, and a tank in the row is in reach of two or three of them: a
  tank the marker landed on took 95 to 106 in the tests - a Nuke's worth,
  in a strip ten wide - and one that the row only brushed, 35.  For
  enemies in a line - and the line is yours to choose, by where you fire
  from.
* **Powder Kegs** (2 for 4,000) - three kegs set down within a few units
  of where it lands.  They do nothing until something hits them - any
  blast, yours or anybody's - and then each goes up like a small nuke (63
  at its middle), setting off its neighbours.  Whoever sets them off gets
  the credit.
* **Chain Lightning** (2 for 9,000) - comes down out of the sky where the
  shell lands, jumps to the nearest tank within 30 units (44), from it to
  the nearest it has not been to within 70 (31), and on (22, 15): four
  tanks at most.  Never to the tank that fired it, nor to its team.  Like
  all lightning it goes past a shield's strength only as far as any hit.
* **Sinkhole** (3 for 3,000) - five blasts that dig and hurt nobody, each
  three units under the last: a shaft some fourteen deep and eight wide.
  A tank that stood there drops in (3 a unit, like every fall - a
  parachute saves that) and has to shoot its way out or leave by
  teleport, fuel or a Swapper - unless somebody's Big Shove or Magnet
  moves it out.
* **Big Shove** (3 for 4,000) - every tank within 28 units of where the
  glove lands slides away from there: 22 units if it stood right on the
  spot, less the further off it was, 3 at least.  Not off the land, not
  into the sea, not into another tank (out of a pit, yes - also one that
  goes below the level of the sea).  Up a slope with the land, down
  one no steeper than it is long - past an edge the tank is in the air
  and falls from there.
* **Magnet** (3 for 4,000) - every tank within 40 units is pulled toward
  where it lands, 30 units at most, and stops five short of the spot - or
  where another tank stands.  Then send them something big.
* **Swapper** (2 for 5,000) - you and the tank nearest to where it lands
  (within 18 units) change places.  Nobody there: a puff, and the shot is
  gone.
* **Weather Rocket** (2 for 2,500) - bursts at the top of its flight.  A
  windy round turns calm; a calm one gets a wind of 3 to 5 from anywhere.
  For everybody, until the round is over or the next rocket.
* **Spotter Drone** (6,000, one at most) - while you own it you are shown
  one step more of your shot's way than the game's mode gives everybody:
  in a *Standard* game the line of an *Easy* one (to just past the top of
  the flight), in an *Easy* game the whole flight to where the shot comes
  down, with the ring there.  It is yours until the game is over.
* **Lucky Charm** (8,000, one at most) - when a hit would take all the
  life you have left, it takes all but 1 instead, the charm is gone, and
  the rest of that same shot - its other parts, the drop into its crater
  - passes you by.  The next hit is the end; until it comes the gun has
  all its power (version 22: a tank's power no longer goes down with its
  life).
* **Insurance** (3,000, one at most) - if your tank is destroyed in the
  round, 12,000 is yours at once (it shows in the next shop).  A policy
  that is not needed is gone when the next round's shopping begins.

The tricks are tools on the shop's shelf, the gear is on the defences'.
A shove, a pull and a swap leave alone a tank that is falling or driving
at that moment.  The weapons and tricks are made of the game's building
blocks and five new ones (`common/weapons/WeaponPhone.cpp`: a shove, a
swap, the weather, the chain, the air strike; what they do and look like
is in `common/actions/PhoneActions.cpp`), and gear is a new kind of
accessory beside weapons, shields, parachutes and batteries.  All of it
runs inside the simulation, so every phone of a game sees the same.
Target practice has every weapon and trick, and no gear.

**... and since version 23** six weapons after three old mods, in both
games (prices in a Classic game): the **RPG** (3 for 9,000; on the
middling shelf), the **Roller MIRV** (2 for 12,000), the **Roller Pit**
(2 for 14,000), the **Inferno Cage** (24,000) and the **Infiltrator**
(12,000) among the big ones, and the **Angry Mole** (2 for 5,000) among
the tricks.  And the shop sells twelve of the Apocalypse mod's
own: Sat. Strike, Volcano, Hornet Nest, Shotgun, EMP Grenade and Wall
Of Dirt since version 15; since version 23 the **Mirror Shield** (with
the gear), the **Lightning Strike** (a big one) and four monsters -
**Self Destruct**, **Earthquake**, **Meteor Shower**, **Lightning
Storm**.  What each of them does is in *New in version 23* (and *15*);
whose work they are, in `mod-weapons.txt` and `apoc-weapons.txt` in the
classic game's data.  The last three and the Lightning Strike cannot be
aimed.

### Your turn

| | Where | How |
|---|---|---|
| Turn the gun, raise the barrel | anywhere on the picture | **swipe** sideways to turn, up / down to raise or lower; slowly for small changes, quickly for big ones.  A swipe that is clearly one or the other changes only that. |
| Point the gun somewhere | on the land | **tap** it (while the eye says *AIM*) |
| One degree at a time | TURN and BARREL, bottom left | tap an arrow (it goes to the next whole degree), hold it to keep going |
| Power | the bar next to FIRE | drag it, or tap **+** / **-** for 5 more or less (hold to repeat).  The white line is the power of your last shot. |
| Weapon | bottom centre (portrait: above the other controls) | the arrows take the next / previous one; a tap on the name lists what you have, with a line on what each thing does |
| Fire | FIRE, bottom right | tap |

Along the top: the **menu** (resume, skip the turn, give up the round,
settings, leave - the Back button opens it too), your tank's **health**
(with its shield and parachutes when it has them: a tap lists what the tank
can use - shields, parachutes, batteries - and has the switch for raising
defences by themselves), the **wind** (the arrow points where it blows as
you look at the land, with its strength from 1 to 5, or *Calm*) and, in
games with other phones, the **chat**.  Bottom left, over TURN and BARREL:
**ZOOM - / +** and the **eye** that changes the view.  In a game with
timed turns the time left is shown at the top; the last ten seconds in
amber, the last five in red.

What the numbers mean: *TURN* is the direction of the gun in degrees (as
the desktop game counts it), *BARREL* its elevation, *POWER* up to 1000.
What is changing lights up.  A round starts with the gun turned to the
nearest opponent, the barrel half way up and a middling power.

**The aiming help.**  In a *Standard* game a hoop by the gun - the
**gate** - shows how the shot sets off.  It stands on the shot's real
flight - the gun as it stands, this power, this wind - six along it, for
the shot to fly through.  It leaves the barrel's line sooner with little
power and later with much, and leans with the wind; where the shot comes
down it does not show.  (Version 19 drew a short line there, versions 20
to 22 had marks to choose from; since version 23 the gate is the one
there is.)  What cannot be aimed - an Earthquake, a Meteor Shower,
lightning - has no hoop.  In an *Easy* game - and in a *Standard*
one for the tank with a Spotter Drone - a line shows the shot with the gun
as it is now - wind and all - up to the top of its flight and a quarter of
the way down; it fades toward its end.  (The drone in an *Easy* game: the
whole flight, and a ring where it ends.)  An orange ring (with a post, so
that it shows behind a hill) marks where each shot of your last turn came
down - in every game - and, where there is a line, small orange dots the
way the shot flew to get there: the new line can be held against the old
one.  The **spotter** says how the last shot
missed the enemy nearest to where it came down, seen from your gun -
"Spotter: 12 short, 4 left of Ted.  A bit more power.  Turn right a
touch." among the lines at the top left as it lands, and "Last shot: 12
short, 4 left of Ted" above your weapon while you set up the next one.
(A shot that came down next to nobody is called against the tank that
stood on its line - "84 long" of the tank it flew over, not "left" of
another out where it landed; a shot that never came down, because it flew
into the wall round the land, is "off the map"; a shot that met the
ground while it was still climbing - a hill in its way - is told "raise
the barrel", not "more power"; and after a shot that bounced off a wall,
or came in at the other side, the spotter says that instead of asking for
more or less power.  The advice knows the barrel as well: short from a
barrel that points nearly straight up, or nearly flat, it is "more power,
or lower (raise) the barrel", and short at full power only the barrel is
left to change.  A shot that went off at your own gun because the tank is
under dirt is called that, with the Riot Bombs as the way out.  Of a gun
- an RPG, a Shotgun: what leaves at a speed of its own whatever the
power - the advice is about the barrel and the turn only: "Power does
not count here: raise the barrel."  Of what cannot be aimed the spotter
says nothing.  The line above the weapon goes when the tank it speaks of
is gone.)
A **number** rises from a tank that is hit: what the hit took (a hit and
the drop into its crater as one number; a repair in green).

### The view

While you aim the view sits **behind your tank and looks along the gun**:
it turns with the gun, so what you aim at is ahead of you.  The eye -
bottom left, over the ZOOM row - says *AIM*: a finger on the picture aims.

**ZOOM - and +**, above TURN and BARREL, bring the view nearer or take it
further off: a tap is a step, holding goes on to the end - right up to
the tank, or out to where the whole land shows.

A tap on the **eye** is ***LOOK***: now a finger on the picture moves the
view, and the gun stays as it is.

* The view swings round to the **side of your tank** - the camera to the
  right of the gun, looking across the line of fire - from as far away as
  it was: nothing zooms.  From the side the arc of the line, the trail of
  the last shot and the land between you and what you aim at show as they
  do in the artillery games drawn side-on; the barrel and the power are
  best set from here, the direction from behind.
* **One finger turns the view** round the tank - on behind it, to the
  other side, to the front - and tilts it between looking across the land
  and down on it.  The land goes with the finger.
* **A tap on the land** sends the view to that place: it stays in the
  middle of the picture and the finger turns the view round it - an enemy
  up close, the hill a shot has to clear.  A tap on your own tank brings
  the view home (zoom out if the tank is not in the picture), and so does
  the eye.
* The arrows still turn and raise the gun, the power bar and FIRE work as
  ever, and a weapon that is sent somewhere by a tap (fuel, a teleport)
  still is.

The eye again is ***FREE*** (version 18): the view is yours to move.

* **One finger slides the view over the land** - the land goes with the
  finger, like a map on a table - from where the look was, turned and
  tilted as it was.
* **Two fingers that move sideways together turn it**; as in every view
  they also tilt it (moving up or down together) and zoom (pinching).
  ZOOM - and + work as ever, and a tap on the land puts that place in the
  middle.
* It **stays where you leave it**: while the shots fly - yours and the
  others' - and when the next turn comes.  The gun stays as it is; the
  arrows, the power bar and FIRE work.

The eye once more: back behind the gun (*AIM*).  The next look begins on the
side you last looked from.  What you chose stays for the turns that
follow; on a new round's land the look begins beside your gun again (and
a look that was sent to a place is back at your tank).

When you fire, the view **follows the shot** to where it lands and comes
back for your next turn (*Follow shots* in Settings).  Between your turns it
follows the others' shots.

A shot fired while you look from the side is **watched from there**: the
camera does not swing round after it.  While the shot is well inside the
picture nothing moves - it draws its arc across the screen; where it
would leave the picture, ahead or upwards, the camera moves back and
looks further along, so that your tank and the shot are both still in it.
(Looking from behind or from in front, the camera goes with the shot as
it does from *AIM*.)  The others' shots are then looked at from the same
direction, the camera sliding over to them.  A look that was sent to a
place stays on that place, whatever flies.  The eye is on the screen
all through a round, and the ZOOM row for as long as you look.

**Two fingers** still zoom and tilt, but nothing needs them - except
turning the free view where it is: without them, turn the view in *LOOK*
and then go on to *FREE*, which keeps the direction.  (With the
*Aim pad* of Settings there is a VIEW button at the top right instead,
which steps through the desktop game's cameras as it always did.)

The small **map** in the corner shows the island from above (a switch in
Settings).  Above the tanks: their names in their colours and their health
(and shield).  Lines at the top left tell what happens - who destroyed
whom, what the others say - and go away again.

### The shop

Before every round the shop opens:

* **Buy** - what your shop has this round: a selection of your own, drawn
  anew every round (see *The rules*).  Weapons first, from small to big,
  then tools, then defences; each with a line on what it does (and what a
  plain weapon takes off a tank), its price and how many you get for it.
* **Sell** - what your tank has, each with a *Sell* button: the shop buys
  back what you do not want any more.
* Beside **Play**: the round's twist.
* **Play** goes on.  Shields and parachutes go up by themselves when a
  round begins (a switch in Settings and in the list behind your health);
  batteries, fuel and the rest are used from that list on your turn.

Your gun begins a round with the small weapon that never runs out; the
arrows beside the weapon's name, or a tap on it, load what you bought.

### Scores and tanks

After every round the scores are shown: who took it - the tank itself,
turning, the whole of it whatever its shape, with the name under it - and
the table.  After the last round the game is over - *Play again* starts the next one, *Menu*
leaves.

All of the game's 99 **tanks** are in your profile, and a tap on one
makes it yours (version 17 kept fourteen of them back as prizes of the
campaign; version 18 gave them back).  The profile also counts games and
rounds won, tanks destroyed and shots fired.

### Leaving and coming back

A game on this phone is saved whenever a round begins.  Close the app, take
a call, leave from the menu: **Continue** on the game's menu takes it up at
the start of the round it was left in (the shop, if the round began with
one).  Games with other phones cannot be continued.

### Typing

A tap on a text field (your name in the profile, a chat message, the
host's address) brings up the phone's
keyboard; what you type goes straight into the field, and the keyboard goes
away with its Done key, with Back, or with a tap elsewhere.  The keyboard
is asked for its plain letters and digits (a Japanese keyboard opens in its
alphabet mode): the game's font has Latin, Greek and Cyrillic letters only.

A USB/Bluetooth keyboard, mouse or game controller works too (controller:
A = fire, X = next weapon, B/Start = menu, D-pad = arrow keys).

### Play with Friends

*Play with Friends* plays with phones and tablets nearby; one hosts, the
others join.  Everybody plays as the name and with the tank of their profile.

* **Host a game**: the land and the number of rounds, twists or none,
  how many devices play (2-4; the row was called *Phones playing* up to
  version 23), computer players (0-3) and their skill, the
  **sides** - *Free for all*, *Two teams* (the people are shared out between the two, computer
  players fill the sides up) or *Us vs computer* - how long a turn may
  take, the **mode** (*Standard* or *Easy*, as on the *Play* screen - the
  host's choice is everybody's; the first round says which it is; the
  row has the same line of small print as on the *Play* screen, and so
  has the twists' - version 25), and
  what the others **connect over**: *Wi-Fi*, *Bluetooth* or
  *Bluetooth + Wi-Fi Direct* (one of the three; the game remembers it).
  *Start hosting* starts the game's server on this phone and
  joins it; a list shows who is in and how many are still awaited, and the
  game begins once everybody is there.
* **Join a game** lists what it finds: games on the Wi-Fi and phones over
  Bluetooth (paired ones, and phones a search finds - the host asks to be
  visible for 5 minutes).  Tap one to join.  The tick **Bluetooth + Wi-Fi
  Direct** at the bottom makes a join over Bluetooth go on to Wi-Fi when
  the host offers that.
  The field at the top takes the host's address (the host's screen shows
  it) for a Wi-Fi game that is not listed: type it, then *Join* or Enter.

In the game turns and the shop are timed (a minute for everybody's shot, a
minute and a half to shop; the time left is on the screen), the scores
stay for a quarter of a minute, and the host's choice of *Rounds* (1 or
3; three unless it is changed) makes a game.  The host also chooses the
*Land*, as on the *Play* screen.
Every phone's player has a shop of their own.  After the last round the
host has **Play again**; the others see the next game coming.

**Chat.**  The speech bubble at the top (and on the shop and the scores)
opens a list of lines: a tap says one.  They are a mix of friendly ones,
cheeky ones and the game's own taunts (the computer players' lines), a
new mix every time; *Other lines* deals again.  A field at the top takes a
message of your own.  When somebody says something, or a tank goes up, a
reply is offered under the top row for a few seconds: one tap sends it.

Which connection:

* **Wi-Fi** (the same network, or one phone's hotspot with the others
  connected to it): the most reliable and the fastest.  The host's screen
  shows its address.  A game not listed (some routers block the search) can
  be joined by typing that address on the *Join a game* page.
  With **Bluetooth** or **Bluetooth + Wi-Fi Direct** chosen the game is
  closed to the network: it does not answer the other phones' search and
  turns away connections that do not come from a phone that joined over
  Bluetooth.
* **Bluetooth**: no network needed.  Pairing first (*Pair (Bluetooth)* opens
  Android's Bluetooth screen) makes it easiest; otherwise the host must be
  visible.  Bluetooth carries the game's own connection between the phones.
* **Bluetooth + Wi-Fi Direct**: no router either.  The phones find each
  other and connect over Bluetooth as above, and the game starts at once;
  the host makes a Wi-Fi Direct group, tells the joining phone its name
  and passphrase over Bluetooth, and the game moves onto Wi-Fi by itself -
  faster, and steadier with more than two phones - while Bluetooth stays
  connected underneath and takes over whenever Wi-Fi fails.  A line in the
  game says when the connection changes its way.  Wi-Fi must be switched
  on on both phones (connected or not), the joining phone needs Android
  10 or later for the Wi-Fi Direct part and the tick on its Join page, and
  both need to allow the game to find nearby devices.  Where any of that
  is missing the game simply stays on Bluetooth.

The game is the normal network game (the host phone runs what a dedicated
server does).  A game ends for everybody when the host leaves it.

## Graphics and battery

The game draws at the rate that was chosen, and does no work twice
where the picture has not changed:

* **60 fps** - or 30, or all the screen has: the *Frame rate* setting
  (30 / 60 / Max, where Max is the screen's own rate, e.g. 120 Hz).  It
  holds whether anything moves or not.  (Up to version 25 a picture in
  which nothing moved and that nobody touched went to 30 fps after a
  moment and to 15 after half a minute - the *Idle frame rate* setting.
  Version 26 took that out: see *New in version 26*.)
* **Behind a card the world is a picture** (version 20): the *Play*
  screen, the list of lands, the shop, *Settings*, a game's menu, the
  results dim the game behind them - it is drawn once when the card
  opens and that frame is shown until something happens in it or the
  card closes (`touch/StillWorld`).  (Version 20 also showed that
  picture after forty seconds without a finger; version 21 took that
  out: a round in view is always drawn.)
* Frames are spaced in whole screen refreshes with presentation timestamps,
  so 30 fps on a 60 Hz screen is steady, not stuttering, and on Android 11+
  the game tells the display its frame rate, so 90/120 Hz screens can drop
  to 60 Hz (only where that switch is seamless).
* **Battery Saver** is followed: with it on - or with Android's battery
  mode for this one game (the Game Dashboard's) - the game draws 30
  frames a second at most.  Nothing else lowers the rate by itself.
  (Up to version 25 a phone that Android reported as hot was held to
  30, a hotter one to 20; version 26 took that out.)
* The **shadow map** (a 2048x2048 picture of the land from the sun) and the
  **water reflection** are reused while nothing they show has changed,
  instead of being drawn again every frame.
* The **trees' batches** are kept in vertex buffers and drawn again while
  the same trees are in view (version 20), instead of every corner being
  worked out anew for every frame and pass.
* The **land** is drawn in a handful of calls (version 21): the patches of
  a pass - 32 by 32 squares each, a draw call each until then - are put
  together into one list of triangles, kept while the same patches are
  in view at the same detail, and what the eye sees is drawn from the
  nearest patch outward (see *New in version 21*).
* The shaders gl4es generates are kept on disk (where the driver supports
  program binaries), so later starts and new scenes do not compile them again.

**Fewer draw calls** (version 7).  On a phone the number of draw calls in a
frame costs more CPU time than the number of triangles, and the PC game
makes a great many small ones.  Counted on the Linux test build in a forest
scene (`scripts/run_draw_compare.sh`), a frame went from about 3300 draw
calls to about 270 with the *Phone* detail and from about 5000 to about 400
with *High* (which draws the trees again for shadows and reflections); the
game thread's CPU time for a frame fell by between a fifth and a half
there (a software renderer, so a phone's numbers will differ).
What changed, with the same picture (the test compares the pictures):

* trees: every kind of tree is kept as triangles in memory and all trees
  with the same texture are drawn with one call (it was several calls for
  each of up to 2000 trees);
* the far water: the sea is a couple of hundred copies of four tiles of
  waves, each tile a draw call with its own matrices - all but the nearest
  are now one call;
* the sky layers: one call each instead of fifty;
* models: the border markers, birds, ships and buildings are collected and
  drawn with one call for each material, and the parts of a tank that share
  a material are drawn together (a tank was up to 19 calls);
* particles (smoke, sparks, spray) that follow each other with the same
  texture are drawn together;
* text is drawn a string at a time from one texture of letters (it was one
  texture and one call for each letter);
* the land, water and roof are drawn from vertex buffers with index lists.
  gl4es reports tiny size limits for those, which made the game fall back
  to sending every corner separately; the limits do not apply on OpenGL ES.
  (*Settings > Advanced* has *Disable vertex buffers* and *Disable indexed
  drawing* in case a GPU's driver disagrees.)

Graphics: the PC version's shader effects now work on phones - land
lighting, **real-time shadows** (gl4es could not do the shadow-map compare
before; `patches/gl4es-shadow-samplers.patch` adds it) and water
reflections.  On the first start the game picks the detail for the GPU:

| GPU | First-start detail |
|---|---|
| Adreno 640-699 and 730+, Mali-G710 and newer, Immortalis, Xclipse | *High*: shaders, shadows of land, tanks and trees, reflections of objects, large textures, more effects, 4x anti-aliasing, 1080 lines |
| Adreno 618-630 and 700-725, Mali-G76/G77/G78, G610-G625, Tegra | *Normal* (the PC defaults: shaders, land shadows, water reflections), 2x anti-aliasing, 1080 lines |
| older or unknown GPUs | *Phone*: no shaders or shadow maps, less land detail, 900 lines |

If a GPU driver cannot compile the shaders, the game switches them off and
carries on; if a start ends while the shaders are being set up (a driver
crash), the next start runs without them.  Either way Settings > Effects turns
them back on.

## Settings

**Settings** (on the menu, and in a game's menu) opens with one page of what
most players ever change.  **Credits**, beside *Done*, says whose work this
is: Scorched 3D and where its source is kept, the licence, the music, the
Apocalypse mod, what the app is built with.

* **Graphics** - *Battery* (the plain picture at 30 frames a second),
  *Balanced* (the detail the first start picked for this phone's GPU, at 60)
  or *Quality*: everything at its highest - every option of the *Detail*,
  *Water & Sky* and *Effects* pages at its best position (shaders, shadow
  maps with tanks and trees in them, all the reflections, the finest land,
  large textures, the most effects), things on the land drawn twice as far
  out, the screen's own resolution, 4x anti-aliasing and no limit on the
  frame rate.  It does not ask what the phone
  can do: on most phones it will run slower and warmer than *Balanced*,
  which is why it is not the default.  Resolution, anti-aliasing and the
  shaders change when the app is started again (the page says so).  Going
  back to *Balanced* or *Battery* puts the resolution back as well.
  A phone on which *Quality* was chosen in an earlier version gets what
  the word means now at the first start of version 10.
* **Aiming** - *Swipe the view*, or the *Aim pad* of the earlier versions (a
  round pad in the bottom left corner: drag on it, tap its arrows for
  single degrees; VIEW then cycles the desktop game's camera views).
* **Follow shots**, **Slow motion**, **Automatic defences**, **Vibration**,
  the **Small map**.
* **Sound volume**, **Music**, **Screen orientation**, **Size of
  everything** (70-130 %: the game's screens and the controls).
* **All settings** - shows the rest as tabs, the options of the desktop
  game's launcher arranged for fingers:
  * **Presets** - *High*, *Normal*, *Phone* and *Ultra* (plus the launcher's
    *Faster / Fastest / Safe mode*); the one picked for your GPU is marked
    *(this phone)*.  Presets only change detail settings.
  * **Display** - UI scale, screen orientation, render resolution (the 3D
    view is drawn at most 900 or 1080 lines by default - the short side of
    the screen - and scaled to the screen: lower is faster and saves
    battery), anti-aliasing (off/2x/4x), frame rate (30/60/max), FPS
    counter.
  * **Detail** - texture size, tank detail, effects detail, landscape
    detail, detail textures, model textures and lighting.
  * **Water & Sky** - water, reflections, movement, waves, simple water,
    cloud layers, moving clouds, rain and snow, surroundings.
  * **Effects** - OpenGL shaders, shadows, object/particle reflections,
    sprite sorting, loading backdrops.
  * **Sound** - volumes, music, sound on/off, channels.
  * **Controls** - invert aim elevation, invert camera, remember camera.
  * **Advanced** - the launcher's compatibility switches (GL extensions,
    multi-texture, cube/sphere maps, mipmaps, vertex buffers, indexed
    drawing...) for when the picture is broken on a particular GPU.

Most changes apply immediately.  Options tagged *next game* apply when the
next game starts; options tagged *after restart* (shaders, shadows, sound,
resolution, anti-aliasing, compatibility switches) need the game to be
restarted, and the screen offers a *Quit game* button for that.

The render resolution, anti-aliasing and screen orientation are also stored in
`Android/data/io.github.scorched3d.mobile/files/s3d_android.cfg` (reachable over
USB), in case a setting makes the game unusable.  The profile (name, tank,
the choices of the first page) is `mobileprofile.txt` in the game's
settings folder next to it.

## How the port works

* **Platform layer** (`platform/`): a small backend API (`s3d_platform.h`)
  with three implementations:
  * `android/android_backend.c` - NativeActivity without any Java: lifecycle,
    EGL/GLES2 context, touch/key/mouse input, asset extraction, immersive mode
    and display cutout (its safe insets) through JNI, logcat output, pausing
    audio in the background, frame pacing (refresh-rate votes, presentation
    times, waits that end on input), the power state (Battery Saver, game
    mode) read through JNI, and rotation: the requested
    orientation (`Activity.setRequestedOrientation`), and a new window size
    noticed from the configuration change, the content layout or the window
    itself (NativeActivity's own resize callback is unreliable once the app
    sets a buffer size) - the render surface is made again at the new shape
    and the game gets a resize event.  The rounded screen corners
    (`WindowInsets.getRoundedCorner`, Android 12+).
    **What happened last time** (version 14).  A phone does not say why
    an app went away.  The backend keeps a journal of the run
    (`lastrun.txt` in the app's own storage, rewritten every few seconds
    by a small thread of its own and whenever the activity changes
    state): where the game is, frames drawn, memory used and memory the
    phone has left, whether the game is on screen, the last forty lines
    of the log - and, when the process ends on purpose, why.  When a
    signal ends it (a wild pointer, `abort()`), a handler first writes
    `crash.txt`: the signal, the thread, the registers and the call stack
    as offsets into the library - walked along the frame records, each
    read through a pipe so that a broken stack is an error and not a
    second fault - then hands the signal on to the system's own reporter.
    The same thread notices a game that draws no frame for eight seconds
    while on screen and asks the game's thread, with a signal, where it
    is.  The next start makes a note of what it finds - a crash; a journal
    that ends while the game was on screen; an end the game chose but
    should not have had to - and the game shows it on the menu.  The note
    is written and the last run's files are put away before anything else
    happens; only then, with the handlers in place, is the system asked
    why a process that went away without a word died
    (`ActivityManager.getHistoricalProcessExitReasons`, Android 11+), and
    its answer added to the note - so that nothing in this, which no test
    here can run on a real phone, can stop the game from starting a
    second time.  The offsets are turned into function
    names and lines with the unstripped library of the same build
    (`symbols/libscorched3d.so` in this archive; the note has the build
    id): `llvm-addr2line -f -C -e symbols/libscorched3d.so 0x347494`.
  * `android/android_net.c` - playing with phones nearby: the runtime
    permissions (`requestPermissions`, polled), Bluetooth (bonded devices,
    search, RFCOMM): the host listens and passes every connection to its
    game server on 127.0.0.1, a joining phone gives its game a local TCP
    port; two threads per connection copy the bytes between the
    BluetoothSocket's streams and the TCP socket.  Wi-Fi Direct
    (`WifiP2pManager`: the host creates the group; since version 15 a
    phone joins it by its name and passphrase, which come over Bluetooth -
    see *Bluetooth with Wi-Fi behind it* below).  Those APIs answer
    through Java listener objects, and the APK has no Java code: two tiny
    DEX files (written by `tools/make_dex.py`, 956 and 1380 bytes, checked by
    `tools/check_dex.py`) loaded with `InMemoryDexClassLoader` (Android 7:
    `DexClassLoader`) have classes whose callbacks are native methods.  The
    first: `NativeHandler` (an `InvocationHandler`; `java.lang.reflect.Proxy`
    makes any listener interface, and the `Runnable`s posted to the UI
    thread, out of it) and `NativeReceiver` (a `BroadcastReceiver`, for the
    Bluetooth search).  The second, for the keyboard: `NativeTextView` (a 1x1
    `View` added to the activity that says it is a text editor) with its
    `NativeInputConnection` (a `BaseInputConnection`): NativeActivity's own
    `showSoftInput` brings up no keyboard on current Android, and keyboards
    type through an InputConnection, not key events.  (Two files so that a
    phone that will not take the keyboard's classes keeps the networking;
    the keyboard then falls back to NativeActivity's request.)  The window's
    soft input mode is set to *adjust nothing*: NativeActivity's default
    would resize the game's surface to what the keyboard leaves.  What the keyboard commits, composes
    (a word being typed is typed and corrected as it changes), deletes or
    sends as keys goes through a queue to the game thread as key presses;
    its Done key is reported too (`s3dp_keyboard_dismissed`).
    Wi-Fi counts as on when `isWifiEnabled()`, the Wi-Fi state, the sticky
    Wi-Fi Direct state or a `wlan` address says so (one phone answered
    `isWifiEnabled()` wrongly).
    **Bluetooth with Wi-Fi behind it** (version 15, *Bluetooth + Wi-Fi
    Direct*).  The game's network code talks TCP and knows nothing of
    any of this.  On each phone its connection - to 127.0.0.1, as with
    plain Bluetooth - ends in a *tunnel* (`android/s3d_tunnel.c`, which
    knows nothing of Android: its carriers and the game's side are
    stream sockets).  The two tunnels talk over *carriers*: the
    Bluetooth connection, there from the start (the old byte bridge now
    copies between the BluetoothSocket and one end of a socket pair),
    and a TCP connection between the phones that is made when they have
    a way to each other over Wi-Fi.  Each tunnel numbers the bytes the
    game gives it and keeps them until the other end has said - in every
    frame it sends - how far it has got.  Frames go out on one carrier at
    a time: Wi-Fi while it is up and has been heard from in the last four
    seconds (each end says something on every carrier every second),
    Bluetooth otherwise.  **Whenever the carrier changes, sending starts
    again at the first byte not known to have arrived**, and the other
    end takes of every frame only the bytes that are new.  A carrier is a
    stream - what goes in arrives in order or not at all - so what comes
    over any one carrier never leaves a gap behind what the other end
    already has; it can only repeat.  Nothing arrives twice, nothing out
    of order, and the game sees one unbroken connection whatever the
    carriers do.  A lost Wi-Fi way is tried again every ten seconds; if
    Bluetooth is the one that goes, the game carries on over Wi-Fi alone.
    The host has a second Bluetooth service for phones that come this
    way (only when *Bluetooth + Wi-Fi Direct* was chosen) and a TCP port
    for the Wi-Fi carriers; a carrier says first which connection it
    belongs to, by a random number the joining phone made up and sent
    over Bluetooth.  Over Bluetooth the host also says where it is: its
    addresses, that port, and the network name and passphrase of its
    Wi-Fi Direct group (`WifiP2pManager.requestGroupInfo`; only the owner
    of a group is told its passphrase).  The joining phone tries the
    addresses - that is all two phones on one Wi-Fi network need - and
    joins the group with a `WifiP2pConfig` built from name and passphrase
    (`WifiP2pConfig.Builder`, Android 10), which needs no search and no
    invitation; once in the group it reaches the host at the group
    owner's address.
    *What was tested, and what could not be.*  `tests/tunnel_test.c` runs
    two tunnels against each other with something in the middle of both
    carriers that can cut either or stop it carrying anything, and checks
    every byte that arrives: over Bluetooth alone; moving onto Wi-Fi
    while data flows; 300 MB each way with the Wi-Fi way cut about a
    hundred times at random moments, by either end or in the middle; a
    Wi-Fi way that goes silent without closing (given up after four
    seconds, the data goes on over Bluetooth); Bluetooth going while
    Wi-Fi is up, then Wi-Fi too; and one game closing its connection (the
    other sees the end after the last byte, not before).  All of it also
    under AddressSanitizer and the undefined-behaviour checks.  On the
    mocked Android two phones play a game that way
    (`tests/tools/mocknet15.sh`): the host makes its group, the joining
    phone is told its name over Bluetooth and joins by it, the game moves
    onto Wi-Fi, the test takes the Wi-Fi way away every twenty seconds
    and the game goes on over Bluetooth and back, both players being told
    each time; the same without any Wi-Fi Direct over a shared network; a
    phone with the tick joining a host with plain Bluetooth; and plain
    Bluetooth on both, as in version 14.  **The mocked Android's Wi-Fi
    Direct is a few lines that do what the documentation says a phone
    does.  No real phone has run this**: whether a phone's Wi-Fi Direct
    hands out the group's passphrase, lets another phone join by it
    without a question, and routes the connection once joined is for
    phones to show.  Where any step fails the tunnels stay on Bluetooth -
    that part is not a guess.
  * `headless/` - Linux test runner that plays scripted touch input and saves
    screenshots (used to develop and test the controls).
  * `androidmock/` - a mocked Android (NativeActivity, looper, input queue,
    window, asset manager reading the real APK, JNI) to run the unmodified
    Android backend on Linux, including background/foreground, window
    resizing, turning the phone (with or without the resize callback, with
    a display cutout and rounded corners that turn along), orientation
    requests, Back key and quitting, Bluetooth between two mocked phones
    (their RFCOMM sockets are Unix sockets; the helper DEX is checked and
    its native methods recorded), a Wi-Fi Direct that can make a group
    and join one by name and passphrase (version 15), and the keyboard: the UI thread runs the
    posted `Runnable`s, the input method asks the text view for its
    connection and a script types through it (`ime_commit`, `ime_compose`,
    `ime_delete`, `ime_key`, `ime_done`, `expect_keyboard`).
* `sdl_s3d/` - an SDL 1.2 video driver on top of that API (Scorched3D uses SDL 1.2).
* OpenGL: the game uses desktop OpenGL 1.x/2.x; [gl4es](https://github.com/ptitSeb/gl4es)
  translates it to OpenGL ES 2.0.  `patches/` has four gl4es fixes found while
  testing (texture combiner defaults, mipmap upload alignment, two
  vertex-list overflows; one of them drew stray triangles and could take
  seconds per frame) and one addition: `GL_ARB_shadow` (depth compare,
  `sampler2DShadow`, `shadow2D*()`) on top of `GL_EXT_shadow_samplers`.
  `patches/gl4es-array-check.patch` is for testing: in builds with
  AddressSanitizer every draw call is looked at before it goes to the
  driver - is what the driver will read of every array there to be read?
  (see *New in version 16*; in the phone's build it compiles to nothing).
* Audio: OpenAL Soft with its OpenSL ES backend.
* Game changes (`scorched3d-android.patch`, against upstream commit 061629b):
  `src/client/touch/` (touch controls, the Settings screen, mobile and
  per-GPU defaults, the frame rate governor `FramePacing`, the shadow
  map/reflection reuse `RenderCache`), Settings entries in the title and
  in-game menus, touch-aware tooltips, small hooks in the window manager and
  tank controls, HUD windows moved out of the thumb zones, rotation and UI
  scale (the 2D canvas is 600 units on the short side at 100 %, windows.xml
  can give windows portrait positions, edge-anchored windows are placed
  again when the screen changes, the window manager draws windows that do
  not fit scaled down and maps the input to match, the camera widens its
  view in portrait), the touch-friendly UI (finger-sized menu icons laid
  out by `MobileLayout` around the cutout and the rounded corners, bigger
  menu rows with sub-menus opened by a tap, dialogs zoomed to the phone's
  physical size, touch slop around small widgets, drag-scrolled lists
  through `GLWTouchScroll` with flicks, pointer capture in the window
  manager so a finger keeps scrolling outside its list, portrait layouts for
  the player dialog and the weapon shop, the aim pad's arrows and the power
  bar's + / -, the wind panel's *Wind n/5*),
  *Play with Friends* (`MobileNet`, `MobileNetDialog`: a server inside the
  app that listens on the network, a quick LAN search, the links; a hosted
  game skips the single-player spectator and the mod file exchange - all
  phones have the same files; `NetSourceFilter` is the list of networks the
  server answers and accepts, which is what the Wi-Fi switch sets), the
  batched drawing of version 7 (`GLShape`: a shape recorded like a display
  list but drawn with one call, and added to others moved by a matrix; the
  tree batches in `ModelRendererTree`, the model batches and joined meshes
  in `ModelRendererMesh`, the far water in `VisibilityPatchGrid::drawWater`,
  the particle batch in `ParticleRendererQuads`, the letter atlas of
  `GLFont2d`), shader failures
  that fall back instead of quitting, a double-buffered wave normal map,
  the phone game of version 8 (all in `src/client/touch/`: `MobileUi` - the
  game's window look drawn by hand in finger sizes, and `MobileScreen`, a
  window that lays itself out in the safe area in either orientation;
  `MobileHome`, `MobileProfile(Screen)`, `MobileGame` - what kind of game
  is being played, its options file, the players of this phone put into
  the game without the player dialog, the automatic save;
  `MobileShop`, `MobileResults`, `MobileGamePanel` - menu, tank, weapons,
  chat; `MobileLobby`, `MobileFeed`, `TouchTutorial`, `AimAssist`
  - the shot's path worked out with the simulation's own steps; the
  rewritten `TouchControls`; the camera behind the gun is a new
  `TargetCamera` type; the desktop HUD windows, menus, sight, timer and
  name tags are not set up on a phone),
  version 9's practice and choice of game (`MobileGame::Setup::practice`,
  `MobileGame::botType` / `moneyStarting`; `MobileShop`'s `shelf()` /
  `order()`, the order of weapons everywhere.  The choice - the classic
  game or the Apocalypse mod's - was taken out again in version 24, and
  with it `Setup::mod`, `modOptions`, the shop's second table of lines
  and the profile's lines for it),
  version 10's rules (`common/common/HouseRules.cpp`: graded damage -
  hooked into `TargetDamageCalc::explosion`, the napalm, lightning, laser
  and falling actions and the battery -, sudden death, the round's twist
  with the options it changes, its present and its meteors; six new game
  options, `DamageRules`,
  `SuddenDeathTurn`, `AimGuide`, `Twists`, `RoundTwist` and
  `RoundTwistParam`, whose defaults are the original game - the server of
  a game says which apply, picks each round's twist in
  `ServerStateNewGame` and every client works out the same round options
  in `OptionsScorched::updateLevelOptions`; the computer players' ranging
  in `TankAICurrentMove`; `MobileGame::rulesOptions` for what the phone's
  rules are in a game's options file; a game version of the port's own,
  `S3D::ScorchedGameVersion`, for the connection handshake and saved
  games, while the mods' data keep the desktop game's protocol version;
  the count of what a shot's blasts have done to each tank, kept with
  the shot in `WeaponFireContextInternal`, for the rule that its parts do
  not add up; the new weapons, the twist's meteor, the later arms level
  of two weapons and the two new computer players in the game's data,
  written by `tools/add_wacky_weapons.py` and `tools/add_phone_ais.py`),
  version 13's shop (`HouseRules::chooseShop` / `shopOffer` / `shopSells`:
  the server draws a number as a round begins - `RoundShop`, sent with the
  round's other options -, every phone works each tank's selection out
  from it and the tank's number, `ServerBuyAccessoryHandler` refuses what
  a tank's shop does not sell, and the computer players buy from theirs
  in `TankAIWeaponSets`; two more game options, `RandomShop` and
  `TankLife`, and a wind setting, `WindCalmOrWindy`), the burning name
  (`BurningLogo`: a small grid of heat, stepped thirty times a second on
  the processor - every cell takes the heat of the cells under it, less a
  little, and the letters' shapes feed it, with hot spots that come and
  go along them -, coloured through a palette, sent to a texture and
  drawn behind the letters; `tools/make_logo.py` draws the two pictures
  it starts from), `MobileCredits`, the limit on what one shot takes off
  a tank (`shotMost` in `HouseRules.cpp`, counted with the shot beside
  the count of its parts; lasers, fire, lightning and falls now say
  which shot they come from),
  and upstream bug fixes (the crash at the first kill by a tank that came
  out of a saved game - `EventHandlerAchievementNumberRank::incrementCount`
  read far outside its list of ranks for a tank without an entry, and
  `ComsLoadLevelMessage::loadTanks` never announced the tanks it made -,
  a race in the server's tank loading that could
  leave a player stuck at "Loading", a use-after-free when looking up weapon
  models, the shadow map left enabled on texture unit 2 after drawing the
  land - invisible on desktop GL - a texture name passed as a
  renderbuffer when the shadow frame buffer is made, and the check box dot
  read one entry past its circle table).

* **A land of one's choice, a game with a cast and kits** (version 17,
  `common/common/HouseRules.cpp`, `landscapedef/LandscapeDefinitions.cpp`).
  Everything the land picker and the campaign need is a handful of game
  options, read by the game's side and by every phone like the other house
  rules: `Landscapes` (the game's own: the lands a game may draw from - one
  name when a land was chosen), `LandscapeShape`, `LandscapeLook` and
  `LandscapeSeed` (one of the shapes and looks a land lists, and the
  number it is made from: the same hills, and - the places of the tanks
  come from the same run of random numbers - everybody in the same place,
  every time), `FixedTwist` (this twist every round, not one drawn by
  lot), `Cast`, `Kit` and `Campaign`.
  `Cast` names the computer's players in their order:
  `name|tank model|size|life|kit|trick ; ...` - size and life in per cent
  of everybody's (a tank's size was already its own since version 16; its
  life, the ground flattened under it and the room it is given when the
  tanks are put down go by it too), a kit of its own, and a trick: `dig:3`
  heaps earth on the tank as every third turn begins (the collision part
  of the game's own Ton Of Dirt, fired at where it stands), `mend:10`
  mends ten of its life a turn.  `Kit` is what the people have
  (`Baby Missile:-1,Missile:6`; -1 is without end): it replaces everything
  a tank would own as a round begins.  A computer player fires what its
  kit has in place of what its kind would buy (`HouseRules::kitUse`; an
  item marked `!` is what it fires where it would fire its big weapon:
  Medusa's Freeze Bombs).  With `Campaign` set the computer's players do
  not resign, the round is over as soon as no person is left in it, and
  the end-of-game banner ("... team is the overall winner!") is left to
  the stop's own card.  None of this is new traffic between phones: the
  options go with the game's options.
  The campaign itself is client code and a table
  (`client/touch/MobileCampaign.cpp`: eighteen `Stop`s - land, shape,
  look, number, the cast, the kit, the twist, the wind, the turns, two
  goals, three lines of text), a screen (`MobileCampaignScreen.cpp`: map,
  stop card, supplies) and a branch of the results card.  What is kept -
  the stars of each stop, the purse, the supplies - is in the profile.
  `MobileCampaign` is told what happens in a stop as the game's rounds
  tell the feed (a shot fired, a tank down, the player's life after a hit,
  ice) and decides at the scores: by then the game has put every tank
  away, so "who stood at the end" is "whose count of rounds won went up".
  Two kinds of computer player were added to the Classic game's
  `tankais.xml` for it: `Recruit` (about fifteen shots to find the range,
  never a straight shot at a tank that is near) and `Regular` (about ten);
  the game's own Gunner and Lobber take six.  Nobody gets them in an
  ordinary game.
  **The lands' files.**  `S3D::getModFile` looks in the current mod's
  folder and then in `globalmods/none`: a file that both games used - there
  were two up to version 23 - lived in the second.  Models are the exception - a MilkShape model's textures
  are opened beside the model file - so models moved together with their
  textures.  `tools/removed_files.txt` lists what version 17 moved away
  from the mod's folder (and, since version 24, the 200 files that were
  left in it: the folder is not packed any more); `tools/build_apk.py`
  puts the list into the APK
  (and refuses to build if a listed file is still among the assets), and
  the first start after an update deletes exactly those files from the
  unpacked data (`extract_assets` in the Android backend).
* **Two modes, a third view, the land list** (version 18).  A mode is two
  of the game's options and nothing else: `TankSize` (300 or 150) and
  `AimGuide` (0 or 1) - `MobileGame::modeSize`, `modeGuide`.  The *Play*
  screen and the host's page write them for the mode that was chosen
  (`MobileGame::writeOptions`, `MobileNet`), the campaign always the
  standard pair (`MobileCampaign::writeOptions`; `castFor` gives its cast
  their sizes).  What a player is shown of a shot is
  `MobileGame::aimHelp()` - the game's `AimGuide`, and one more for the
  tank with a Spotter Drone; `AimAssist` sets the gate on the first
  steps of the flight (a hoop six along the same worked-out flight as
  the other two - `drawGate`; versions 19 to 22 drew those steps as a
  line or as one of a choice of marks), or draws the line to past the
  top of the flight, or the whole flight by it.
  The free view is the look around with a place of its own that a finger
  moves: `TargetCamera::lookPan` slides the place looked at by the
  finger's way across the picture (`TouchControls::cameraMove`,
  `ViewFree`); two fingers turn it with `lookDrag`.
  The list of lands (`MobileLands.cpp`) reads from each land's shape
  files whom it is for (`<minplayers>`: the two groups) and whether its
  height map is generated (the die).  Its pictures are
  `data/globalmods/*/data/landscapes/*.jpg`, made by
  `tools/land_pictures.py` with two switches of the test build:
  `TestAnchors::bare()` - nothing is drawn but the land - and
  `TargetCamera::testView`, a fixed place to look from, at a distance it
  works out from the land that stands out of the water.

## Building

Requirements: Linux, CMake 3.16+, Ninja, Python 3 with `cryptography` and
`Pillow`, clang/lld, git.

With the official Android NDK (versions 27 and 28 use r27d):

```sh
export ANDROID_NDK=/path/to/android-ndk-r27d
export PATH="$ANDROID_NDK/toolchains/llvm/prebuilt/linux-x86_64/bin:$PATH"
EXT=~/ext scripts/fetch_sources.sh                 # third-party sources + Scorched3D
git -C ~/ext/scorched3d apply $PWD/scorched3d-android.patch
ln -s ~/ext/scorched3d game                        # the port builds ./game
EXT=~/ext WORK=~/work ./build_deps.sh android-arm64
cmake -S . -B ~/work/build-android-arm64/game -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=$ANDROID_NDK/build/cmake/android.toolchain.cmake \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=24 -DANDROID_STL=c++_static \
  -DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON \
  -DCMAKE_BUILD_TYPE=Release -DS3D_BACKEND=android \
  -DS3D_PREFIX=$HOME/work/prefix-android-arm64 -DS3D_EXT=$HOME/ext
ninja -C ~/work/build-android-arm64/game
llvm-strip --strip-unneeded -o libscorched3d.so ~/work/build-android-arm64/game/libscorched3d.so
python3 tools/build_apk.py --lib libscorched3d.so --game game \
  --keydir signing --out Scorched3D.apk
```

For a build without an NDK, as used through version 26, `tools/make_sysroot.py` builds
a sysroot from bionic's headers and symbol lists (stub libraries, CRT objects),
libc++/libunwind/compiler-rt are built from LLVM sources, and
`cmake/android-homemade.toolchain.cmake` drives the system clang.

`tools/build_apk.py` packages the APK in pure Python: binary
AndroidManifest.xml, resources.arsc with an adaptive launcher icon (worked out
by `tools/make_icons.py` as a small scene in three dimensions - numpy and PIL;
see *New in version 19* - in which, since version 26, one of the game's own
tank models stands, read and drawn by `tools/icon_model.py`), 4-byte aligned
zip, v1 (JAR) + v2 signatures.  If
you have the Android SDK, `apksigner verify -v` and `aapt2 dump badging` are
an independent double-check of the result.

`scripts/make_dist.sh <outdir>` does the final steps (check, strip, APK,
source archive with the unstripped library in `symbols/` for crash reports).

### Tests

(Up to version 23 the tests included those of the Apocalypse mod's own
game: every name below with `apoc` in it but `headless_classic_apoc6` and
`headless_classic_apoc23`.  Version 24 took that game out of the app and
its thirty-one scripts out of `tests/`.  What the lists below say was run
for an earlier version was run then.)

* `tools/check_elf.py` - the library only needs symbols that exist in
  Android 7.0's system libraries and exports only `ANativeActivity_onCreate`.
* `tools/validate/` - builds Android 9's resource parsers (ResXMLTree,
  ResTable, LoadedArsc) for Linux and checks the APK's manifest, resource table
  and icon selection on several API levels/densities.
* `scripts/run_headless_test.sh` / `tests/headless_*.txt` - the game with
  scripted touch input on Linux (`-DS3D_BACKEND=headless`); also built with
  AddressSanitizer for long sessions.  Any size works (e.g. `720x1600` for
  portrait); `resize W H` in a script turns the "phone",
  `S3D_TEST_INSETS=left,top,right,bottom` adds a display cutout and
  `S3D_TEST_CORNERS=tl,tr,br,bl` rounded corners (radii in pixels).
  The scripts find what they tap by name: every button, tab and control
  reports where it was drawn (`TestAnchors`), and `tapa <name>` waits for
  it and taps it, `waita` / `gonea` wait for it to be there / gone, `trya`
  taps it if it is there, `draga dx dy frames <name>` drags from it,
  `seeka dx dy frames <place> | <name>` rolls a list on until `<name>`
  shows, wherever in it that is (a drag from `<place>` again and again,
  the finger resting before it lifts so that the list stays where it was
  put),
  `waitr period <name> | <first> | <second>` waits for it and meanwhile
  taps two other places every so many frames (how one of two instances
  tells the other that it is there) - so a
  script says `tapa Start game`, `waita FIRE`, `tapa Next round` and works
  at any size and in either orientation.  `option TestKillAll 1` ends a
  round at once, `option TestWeak 1` + `option TestAim 1` set up a real
  winning shot (the computer's tanks weakened, the gun aimed as the aiming
  guide works the flight out), `pause` is the app going to the background.
  What there is: `headless_menu` (the menu, the player's page, the set-up
  card, the settings and the credits), `headless_tutorial` (the practice
  round, step by step), `headless_look` and `headless_camera` (a turn:
  controls, views, gestures), `headless_flow` (a whole game: the shop
  before every round, the scores, the next game, leaving),
  `headless_win` (rounds won by real hits: the feed, slow motion),
  `headless_continue_a` + `_b` (the automatic save: run them one after the
  other with the same home directory - the fourth argument),
  `headless_settings`, `headless_long_game` (a soak run that does whatever
  the game wants next, for AddressSanitizer).
  `headless_continue_kill_b` is a part two with real hits - the player
  destroys tanks in the continued game (what crashed in version 8) -, and
  `headless_continue_ids_a` a part one that plays another game first, so
  that the saved tanks have other numbers than a fresh start gives.
  For version 9: `headless_apoc` (an Apocalypse game from the set-up screen
  through its shop, turns and scores to the end), `headless_apoc_practice`
  (target practice with the mod, then a classic game: the game's
  data goes back), `headless_practice` (classic target practice; nothing
  at stake), `headless_apoc_continue_a` + `_b`,
  `headless_apoc_friends_host` + `_join` (two instances, the joining one
  gets the mod's shop), and three soak runs for AddressSanitizer written
  by `tests/tools/gen_apoc_soak.py`: `headless_apoc_long` + `_long_b`
  (seven computer players of every kind, part two out of the automatic
  save) and `headless_apoc_arsenal` + `_arsenal_b` + `_arsenal_c` (every
  weapon of the mod fired in turn in target practice; part three is the
  tools and what is sent to a place on the land - fuel, the transporter).  A run is ten minutes at most here,
  hence the parts; the long ones are run at `1334x600` / `600x1334` with
  `S3D_TEST_DPI=333` (the canvas is 600 units on the short side: smaller
  windows change the layout).
  For version 10: `headless_rules` (a game by the phone's rules from the
  set-up screen: hits that take a chunk - with the test backend the log
  says what every hit took and left, "Ted takes 47.5, 102.5 left (turn 1)"
  -, sudden death, the shop's notes, two rounds with a twist),
  `headless_twist` (a round with the twist `S3D_TEST_TWIST=<1..9>` asks
  for: loading card, shop, banner, feed, menu, four turns),
  `headless_meteor_wait` (with `S3D_TEST_TWIST=9`: a long while in the
  shop of a meteor shower round - no meteor may fall before somebody is
  on the land), `headless_friends_meteor_host` and `_join` (two phones in
  a meteor shower: the "Explosion: Twist Meteor" lines of the two logs
  have to be the same),
  `headless_new_weapons` (the Skipper, Popcorn, Lucky Dips and a Repair
  Kit fired in target practice; `option TestWeapon <name>` chooses a
  weapon by name, and the log has a line for every blast - "Explosion:
  Skipper size 4.0 hurt 1.00 at 184,112 up 0" (where, and how far above
  the land) - so a weapon's parts can be counted), `headless_skipper` (six Skippers: a square hit has to be one
  bang on the target and four further along), `headless_many_parts`
  (rollers, a Baby Sandhog, a MIRV and Leap Frogs dropped on the targets:
  what the first part of a shot takes and what the later ones add),
  `headless_quality_a`
  (chooses *Quality* and leaves: the home directory's `display.xml` then
  holds every detail option at its best; a second run with the same home
  directory plays at full detail).
  For version 11: `headless_aids`
  (a miss, the spotter's line and the last shot's trail; a hit and its
  number), `headless_sideshot` (a
  shot watched from the side: one that stays in the picture, and one
  at full power that the picture opens up for and that flies off the map;
  on a land with a roof - the caverns - such a shot goes off up there,
  which the spotter has no word for yet, and the script's wait for the
  "Last shot" line fails: the land is drawn anew for every run),
  `headless_walls` (a full-power shot in a round with bouncy or
  wrap-around walls, and what the spotter says of it), `headless_advice`
  (the spotter's advice for short shots from a steep barrel, at full power
  and from a flat barrel) and `headless_music`
  (which piece of music the game asks for through two slow turns - the
  log has a line whenever it changes; the tests have no sound).
  For version 12: `headless_views` (written anew: *AIM*; *LOOK* and its
  swing to the side from as far away as the view was; one finger turning
  the view behind the tank and on to the other side, and tilting it; ZOOM
  by taps and held, to both ends; a shot watched from the look; a tap on
  the land that sends the view to a place, and a tap on the tank that
  brings it home; the side the next look begins on.  The game says what
  its view is - `ViewAim` / `ViewLook`, `LookFromBehind` / `LookFromRight`
  / `LookFromLeft`, `LookAway`, `ZoomNearest` / `ZoomFurthest`, `MyTank`
  where the player's tank is in the picture - and the script waits for
  each, so a wrong view fails it), `headless_bury` (the player drops Tons Of
  Dirt on a computer player, which digs itself out with its Riot Bombs:
  with `option TestAILog 1` the log says what the computer players
  consider - "tank burried", "no shot found: digging ...", "setting
  weapon Riot Bomb" - and has no "skipping") and `headless_bury_me` (the
  player's own tank under a Ton Of Dirt fired straight up: "is buried
  (Hvy Riot Bomb)", the spotter's "It went off at your own gun", "is dug
  out").  `option TestGive <name>` hands the player three of a thing,
  `option TestGun <turn> <barrel> <power>` sets the gun.  The practice
  games' logs must not have a "Player takes" line that the player did
  not cause: the targets never fire (`headless_practice`,
  `headless_sideshot`, `headless_tutorial`).
  For version 13: `headless_shop` and `headless_apoc_shop` (the shop
  before every round and what it sells: "HouseRules: round 1 shop 7" is
  the number the server drew - `S3D_TEST_SHOP=<number>` asks for one, the
  next round has the next -, "MobileShop: player 1's shop (round 1): ..."
  what the phone shows its player, "TankAI - Fred's shop (round 1): ..."
  and "TankAI - Fred buys: ..." what a computer player was offered and
  took; `option TestBuy <name>` asks the game's side for a thing behind
  the shop's back, and the log has "... which its shop does not sell this
  round: refused" for what the selection has not; nothing is handed out),
  `headless_apoc_meteor` (the twist's meteors in an Apocalypse game, with
  `S3D_TEST_TWIST=9`) and `headless_menu` and `headless_flow` written
  anew.  Gone with what they tested: `headless_quick_flow`,
  `headless_rank`, `headless_pass`, `headless_apoc_pass`,
  `headless_continue_pass_a` + `_b`, `headless_deal` and
  `headless_apoc_deal`; `headless_quick_look` is `headless_look` now.
  Every game has three rounds, a shop before each (the scripts buy the
  first thing on the list - `tapa BuyFirst` - or leave with `tapa Play`),
  and a twist from the first round: `S3D_TEST_TWIST` now names the twist
  of every round, and the scripts that take a round to be plain turn the
  twists off on the set-up card (`tapa Off`).  The wind of a round is
  drawn - "MobileGame: round 1 wind 3" in the log, 0 for a calm one -
  and `S3D_TEST_WIND=<0..5>` says what it is to be, for the scripts that
  count on where a shot comes down.  `headless_one_shot` and
  `headless_apoc_one_shot` drop the biggest things on the targets of
  target practice - a Nuke, a Death's Head, the mod's Tsar Bomba and
  Strangelove - and the log has to show that a target nobody had touched
  is still there afterwards: "takes 100.0, 50.0 left" and, for the drop
  into the Nuke's crater, "takes 25.0, 25.0 left".  `headless_sudden`
  is sudden death where a hit can be counted on: `S3D_TEST_SUDDEN=3`
  brings it forward to the third turn, and into target practice - two
  Baby Missiles of "takes 47.5", "TouchControls: sudden death (round 1,
  turn 3)", then "takes 95.0", and a Nuke that is the end of a whole
  target at one go.  Two aids for the scripts: a row of choices marks
  each of its segments under the row's name too - `tapa Their
  skill:Normal`, for a screen with a "Normal" in two rows - and a word
  that does not fit its button is reported, once, in the log of any run:
  "[ui] the label "Settings" is cut short: ..." (that is how the menu of
  somebody who is past the tutorial, which no script had looked at, was
  found to cut its third small button short; `headless_menu` is now also
  run with such a profile).  It reports one more thing, left as it is for
  now: the quick-chat line "Aim, then fire. In that order." is a little
  too long for its button on a wide screen, and ends in dots there.
  `tests/tools/gen_watch.py` writes scripts in which the
  player fires blind or aimed every turn of a game against computer
  players of a skill, and `tests/tools/summ.py` sums a run's log up round
  by round (turns, hits, damage, who killed whom): how the numbers of the
  new rules were looked at.
  `headless_friends_host.txt` + `headless_friends_join.txt` (started ~25 s
  apart, 1600x720) play a *Play with Friends* game with two teams between
  two instances over the network: the joining one finds the host's game on
  the LAN, they meet in the shop before the first round - each with a
  selection of its own, and each buys -, chat (ready lines, the offered
  reply, a typed message), play the three rounds and start the next
  game.  (Everybody aims at once.  The joining phone says something
  every few seconds from when it is in the round, and the host waits for
  that before the round is played and ended.)  The two logs can be held
  against each other: what a phone's shop showed ("MobileShop: player
  ...'s shop") has to be what the host worked out for that player
  ("HouseRules: player ...'s shop"), and nothing may be "refused".
  (Under AddressSanitizer set `LIBGL_DEEPBIND=0`.)
  For comparing runs: `S3D_TEST_LANDSCAPE=name[,texture file[,seed]]`
  (e.g. `oldstyle,data/landscapes/texdefault.xml,4321`) gives every run the
  same landscape, `S3D_GPU_CLASS=0|1|2` picks the first-start detail
  (*Phone*, *Normal*, *High*), `S3D_TEST_CPU_FRAMES=1100-1300,1320-1520`
  prints the game thread's CPU time per frame between frames,
  `S3D_TEST_PROFILE=<file>` (with `S3D_TEST_PROFILE_FROM` / `_TO` frames)
  samples its call stacks for `tests/tools/profile_report.py` and
  `profile_owners.py`, and the script command `option <Name> <value>` sets
  a display option while the game runs.
* `scripts/run_draw_compare.sh [0|1|2]` - draws the same scene with each
  drawing shortcut of version 7 on, off and on again (`option TestSwitch<n>
  1`, see `game/src/client/graph/TestSwitches.hpp`) and checks that the
  picture drawn the old way differs from the new one no more than two
  pictures of the new way do; with `tests/tools/glcount.c` built it also
  counts the OpenGL ES draw calls of a frame both ways (it stands in for
  libGLESv2 through gl4es's `LIBGL_GLES`).
* `scripts/run_load.sh [0|1|2]` - what the game does per second, part by
  part: plays `tests/headless_load.txt` (the menu, the *Play* screen, the
  list of lands opened and rolled, the shop, a round idle, aimed, fired
  and left alone) with `S3D_TEST_LOAD=1` (a line a second from the test
  backend: frames drawn, the rate asked for, CPU time of the game's
  thread and of the process) and `tests/tools/glcount.c` counting by the
  second (`GLCOUNT_SECONDS=1`), and prints the table of
  `tests/tools/load_report.py`.  The test build draws in software: the
  process's CPU time stands for what a GPU would be given to do.
  `glcount.c` can also say who sends the corners
  (`GLCOUNT_VSTACKS=<file>`) and the textures (`GLCOUNT_TSTACKS`,
  `GLCOUNT_SSTACKS`), as stacks for `tests/tools/profile_report.py`.
* `scripts/run_keep_compare.sh [0|1|2]` - the two things version 20 keeps
  from frame to frame against the plain way of drawing: the trees' kept
  batches (`option TestSwitch8 1` works them out every frame) and the
  world as a picture behind a card (`option TestSwitch9 1` draws it every
  frame); compares the pictures as `run_draw_compare.sh` does and looks
  in the log for proof that both were in use.
* `tests/tools/probe_host.py <this machine's address>` - asks a hosted
  *Play with Friends* game what a phone on the Wi-Fi would (is it listed,
  may I connect), over loopback and over the network address: with Wi-Fi
  unticked on the host only loopback gets an answer.
* `scripts/run_mock_test.sh` / `tests/mock_*.txt` - the Android backend on the
  mocked Android, from first start (data extraction) to quitting.  The mock
  emulates the display (refresh modes, vsync, a triple-buffered queue,
  presentation times, frame rate votes) and the power state, and
  `mock_pacing_*.txt` check the frame rates and their steadiness (at a small
  size like `320x144`, which the software renderer keeps up with; since
  version 26 they are `mock_pacing_caps26.txt` and `mock_pacing_idle26.txt` -
  the two before them looked for the idle rates and a hot phone's limits,
  which are gone).
  `mock_rotation.txt` turns the phone in the menus, in the shop and during
  a game,
  `mock_orientation_setting.txt` uses the orientation setting
  (`MOCK_ENV="S3D_TEST_INSETS=96,0,0,0 S3D_TEST_NO_WINDOW_RESIZED=1"`).
  `mock_keyboard.txt` (portrait, `1080x2400`) types the player's name in
  the profile with the on-screen keyboard.  `mock_gameplay_lifecycle.txt`
  sets a game up, buys in its first shop, plays a turn, resizes the
  window, sends the app to the background (the game is saved) and back,
  leaves the game and quits.
  `scripts/run_mock_suite.sh <apk> <dir>` runs all of them (first start,
  then copies of that home).
  `mock_apoc_upgrade.txt` is an update: it runs on a home directory left
  by an older version (its unpacked game data, settings, profile, a saved
  game) and checks that the new data is unpacked, that the old version's
  game is not offered, and that an Apocalypse game - which needs the new
  data - plays, goes to the background and comes back.
  `mock_bt_host.txt` + `mock_bt_join.txt` play a game over (mocked)
  Bluetooth between two mocked phones - through the shop of the first
  round into the round -, the host with Wi-Fi unticked: host
  `MOCK_ENV="S3D_TEST_BT=1 S3D_TEST_BT_ADDRESS=AA:00:00:00:00:01"`, joiner
  (~20 s later) `MOCK_ENV="S3D_TEST_BT=1 S3D_TEST_BT_ADDRESS=AA:00:00:00:00:02
  S3D_TEST_BT_PAIRED=Host_phone=AA:00:00:00:00:01 S3D_TEST_NO_LAN=1"`, each
  with its own home directory.
* For version 14 (in `tests/`): `headless_items` and `headless_apoc_items` fire the new
  weapons and tricks in target practice (`S3D_TEST_WIND=0`) - the log has
  a line for what each did ("TankShove: Big Shove moves player ... by
  19.0", "TankSwap: player A now at ..., player B at ...", "ChainBolt:
  jump 1 to player ... takes 44.0", "WeatherChange: the wind is 4 now",
  six "Explosion: Air Strike size 5.0" in a row).  `headless_gear` buys a
  charm, a policy and a drone in a real game
  (`S3D_TEST_OFFER="name,name,..."` says what every shop sells) and has
  the player's own Missiles come down on the player until "Gear: a Lucky
  Charm saved player ..." and then "Gear: Insurance pays player ...
  12000"; `headless_gear_lapse` wins a round with a policy that is not
  needed ("... was not needed and is gone").  `headless_looks_a/b` and
  `headless_apoc_looks_a..d` fire every weapon of the two games once for
  its model, trail and blast (`tests/tools/make_looks_tests.py` writes
  them from the list that `option TestWeaponNumber 999` prints; at most
  22 a test, since a practice round is over after 25 turns).
  `headless_friends_items_host/join` are two phones that fire the new
  things at each other; the lines above have to be the same in both
  logs, line for line.  New for the scripts: `waita Boom` (a blast has
  just gone off) and `waita Fx` (one of the new effects has begun) - the
  moment for `shot`; `option TestAim 15` (aim to land 15 short of the
  nearest tank).
  `headless_report` is the card on the menu
  (`S3D_TEST_CRASH_REPORT=tests/sample_report.txt`).  On the mocked
  Android, `mock_crash_*.txt`: a wild store on the game's thread in the
  middle of a round (script command `crash`; `abort` is `abort()`) - the
  report has the signal, the state and a stack that names the functions
  the fault came through -, the start after it (`mock_crash_report`: the
  card, *Send the note*, *Put it away*), the start after that (nothing);
  a kill while on screen (`die`; with `S3D_TEST_EXIT_REASON=3` the mocked
  system says "low memory" when asked) and one in the background (no
  note); and ten seconds without a frame (`hang 10000`: the watchdog's
  line with where the game's thread was).  One more case is for what
  cannot be tried here: the mocked system ends the process when it is
  asked about the last run (`S3D_TEST_EXIT_ABORT=1`) - the start after
  that has to be an ordinary one, with a note, and is.
  *What was run for version 14*, all on Linux: these tests on the plain
  build and on a checking build (address sanitizer, undefined-behaviour
  checks, the C++ library's debug mode) - which found two things of the
  new code, now mended (the Weather Rocket's rain was drawn with
  settings nobody had set; a tank in a pit that went below the level of
  the sea could not be shoved out of it), and one of the game's own (the
  Lightning's thunder played or not as memory happened to be); the looks
  tests, 44 weapons of the classic game and 78 of Apocalypse; two phones
  on one machine firing the new things, once with the checking build as
  the host - 20 and 23 lines the same on both; games played by script
  with the checking build (`tests/tools/gen_monkey.py ... v14`), 15
  minutes each: five whole games of the classic kind, 24 turns of an
  Apocalypse one; the tests of the earlier versions (56 of them; two-phone
  games of the classic kind, Apocalypse and the meteor twist); and with
  the APK on the mocked Android: first start, lifecycle, turning, the
  keyboard, Bluetooth between two mocked phones, frame pacing, an update
  over version 13's data, and the reporter's cases.  (The APK itself:
  zip, both signatures, the signer the same as version 13's, its files
  the tree's; its resource table is version 13's byte for byte and its
  manifest differs from that one's in two bytes, the version's, so
  Android's parsers were not run over them again.)  Memory stayed level
  from round to round (five games in a row: 1.9 to 2.1 GB under the
  address sanitizer; 0.73 to 0.75 GB without).
  *Not passing every time* in version 14: `headless_views` (version 12's
  test of the look-around), once in three runs in landscape and not in
  three in portrait.  That was the look-around itself - see *The
  look-around's taps* under *New in version 15* - and is mended.
* For version 15 (in `tests/`): `headless_items15_a` and `_b` fire the
  new things in target practice on a land that is the same every time
  (`S3D_TEST_LANDSCAPE=hilly,data/landscapes/texdefault.xml,1234`,
  `S3D_TEST_WIND=0`) - the log has a line for what each did ("Walker:
  Wind-up Mouse ends at ... (it got there)", "Roller: Snowball has rolled
  19.2 and goes off at stage 1", "Knock: Bowling Ball knocks player ...",
  "ThingTurn: Time Bomb ... ticks, 1 to go" and a turn later "... goes
  off", "ThingStrike: Thunder Cloud Turn takes 30.0 ...", "Tornado: player
  ... is picked up" / "... is let go", "Prize: player ... gets ...",
  "Bounty: a price of 10000 on player ...").  `headless_gear15` has an
  Anchor hold against a Big Shove and a Tornado and a Bounty collected;
  `headless_repairbot` buys a Repair Bot in a real game and is mended;
  `headless_frozen` freezes the player's own tank for a turn;
  `headless_classic_apoc6` fires the six weapons from Apocalypse in the
  classic game; `headless_timed` lets a turn's clock run out;
  `headless_twists15` plays three turns of a round with one of the new
  twists (`S3D_TEST_TWIST=10` ... `17`; `0` is "none").
  `headless_friends_items15_host/join` are two phones that fire ten of
  the new things at each other and at the computer players: what the
  things did has to be the same in both logs, line for line (the lines
  that begin "Explosion:", "TankShove:", "Walker:", "Roller:", "Knock:",
  "FreezeBlast:", "Ice:", "PlaceThing:", "ThingTurn:", "ThingStrike:",
  "Reseat:", "Tornado:", "Prize:" and "Bounty:").  `tests/tools/items15.py`
  has what each of the other logs must have.  New for the scripts: `option TestAim far 15` (short of the
  tank furthest off), the place `GameViewLow` (land this side of what the
  view looks at), `S3D_TEST_LOOK_SEA=1` (every tap in the look-around
  misses the land), `S3D_TEST_SHOPS=<n>` (the log gets n shops as the
  game would draw them: `tests/tools/shops15.py` counts what is in them).
  `tests/tunnel_test.c` is the test of the tunnel under *Bluetooth with
  Wi-Fi behind it*; `tests/mock_btwifi_host/join.txt` with
  `tests/tools/mocknet15.sh` are its two mocked phones.
  Version 16's tests: `tests/headless_cavern.txt` (a round in the cavern
  at full detail with a small model over the tank and the view turned:
  with the checking build the array check finds the phone's crash in the
  unmended game and nothing in this one), the tank size tests (since
  version 18 `tests/headless_mode.txt` and `headless_mode_easy.txt`,
  below) with `tests/tools/size16.py`
  (the size told by the game and by the phone; how far from a tank a
  flying shot still meets it and its shield - `option TestSize 1` asks the
  target space; every blast near a tank as far from it as from a ball of
  the tank's size - `S3D_TEST_BLASTLOG=1`), `tests/headless_winner.txt`
  (any of the game's models as the winners: `S3D_TEST_WINNERS`),
  `tests/headless_tanks.txt` (the tank chooser, down the whole list),
  the two phones' size test (since version 18
  `tests/headless_friends_mode_host/join.txt`, below) and
  `tests/headless_sunk.txt` (the aim line of a tank that stands under
  water).
  For version 17: `headless_land` (the land picker: the Castle - one of
  the lands that came over from the mod - in a classic game of one round),
  `headless_rounds` (a game of one round ends at its first scores; three
  rounds on the Maze, a land for four or more tanks, with one computer
  player), `headless_rounds_continue_a` + `_b` (a game of three rounds on
  a chosen land, left in its second and taken up again: two more rounds,
  each on that land), `headless_friends_land_host` + `_join` (two phones;
  the host chooses Apoc City and one round - buildings go down, and the
  blasts of the two logs are the same line for line).
  The campaign: `headless_campaign` (the map, a stop that is not open yet,
  a stop's card, the supplies, the first stop won by aimed shots, the next
  card, a chapter that is not open yet), `headless_campaign_lost` (a
  puzzle lost by shots that fall short, *Again*, leaving from the menu,
  the player's tank destroyed), `headless_campaign_supplies` (bought,
  taken along, kept when the stop is lost, used up when it is won),
  `headless_campaign_gates` (a boss beaten with too few stars and with
  enough), `headless_campaign_then_play` (an ordinary game and the game
  under *Continue* are untouched by a stop: with the test backend the log
  has the rules every round is played by, "rules of this round: campaign
  0, cast no, kit no, power by health off, sudden death from turn 10 ..."
  - "on" until version 22).
  `option TestCampaign play 12` starts a stop straight from the menu,
  `... set 733100...` sets the stars of each stop, `... money 2500` the
  purse.  For playing stops by script there are `option TestAim @Bach`
  (aim at the tank of that name), `option TestAim pair` (at the middle
  between the two opponents nearest each other), `option TestAim all`
  (nothing is aimed: the log gets where everybody stands and how near a
  shot from here can be put to each - how the lands of the stops were
  chosen), `option TestWeaponIf Laser 40` (that weapon only when the
  nearest opponent is down to 40) and `option TestDefend 1` (the strongest
  shield goes up if none is, a battery is used if it would not be wasted).
  **Every stop was played through by script** before this version was
  given out: once by a player who hits with every shot and goes for the
  stars - all three stars of all eighteen stops were won that way, each
  feat by doing it (the roller that finishes Ted is loaded when he is
  down to its reach, Bach is aimed at before Mozart, the Nuke goes
  between two riders) -, and once by a slow player who puts two shots
  short and the third on target: that one won thirteen of the fifteen
  battles (the puzzles are not for it) and lost two - Newton's rematch,
  where both tanks went in the same turn, and the last boss.
  The weapons: `headless_crash_movers` and `headless_apoc_crash_movers`
  (what the "looks" tests leave out because it moves the player's own
  tank - teleports are fired, Fuel and its kin are sent somewhere with a
  tap on the land, the mod's Self Destruct last; with
  `S3D_TEST_BLASTLOG=1` the log has "Shot: Player fires Rocket Fuel",
  "Movement: Player sets off at 123,212 for 133,207: 25 squares on the
  way" and where it stopped), and `headless_crash_hidden_a` ... `_e`,
  `headless_apoc_crash_hidden_a` ... `_g`: every accessory of the two
  games' data that is a weapon and that nobody can buy or fire - what a
  building does when it goes down, what an event drops, the parts other
  weapons are made of, the game's own test entries - set off one after
  the other beside a target (`option TestInvoke <name>`), 107 in the
  Classic game and 157 in the mod.  All written by
  `tests/tools/make_crash_tests.py` from the two `accessories.xml`: they
  play in the mode a new profile has (*Standard*, giant tanks); with
  `Easy` as an argument it writes the same tests for the other mode.
  For version 18: `headless_mode` and `headless_mode_easy` with
  `tests/tools/mode18.py` (a game in each mode: the rules the round is
  played by - "tank size 300 ... aim guide 0", "150 ... 1" -, what the
  player is shown of a shot ("AimAssist: aim help 0", and a step more
  once the tank is given a Spotter Drone), and everything `size16.py`
  checks for tanks of that size), `headless_friends_mode_host` + `_join`
  (two phones: the host chooses *Easy*; the other phone plays with the
  same tanks and the same line; the host's drone is the host's alone),
  `headless_profile17` (a profile left by version 17 with *Tight*, ten
  rounds, a tank size and one of the tanks that were prizes: it has
  *Normal*, three rounds, *Standard*, and its tank), `headless_dice` (the
  die on the pictures of the lands that are shaped anew, and not on the
  others), `headless_free` (the free view: where it looks after every
  slide, that two fingers turn it, that it is still there after a shot
  and in the next turn), `headless_campaign_drone` (the campaign is
  played the standard way though *Play* is set to *Easy*; a Spotter
  Drone bought with prize money shows the line for one stop and is used
  up by it).  `headless_land`, `headless_rounds` and the two
  `headless_rounds_continue` find their land in the list with `seeka`.
  For the lands' pictures: `option TestBare 1` (nothing is drawn but the
  land) and `option TestView <around> <above> <far>` (the view from a
  fixed place; a distance below nought: as far as it takes to see the
  land that stands out of the water) - `tools/land_pictures.py`,
  `tools/land_pictures_names.py`.
  For version 19: `headless_shortline` (the short line of a *Standard*
  game seen from the side, with the power as the round set it, then low,
  then high: the first steps of the shot's own flight - with little
  power it bends over beside the tank), `headless_menu_camera` (a match
  left from a corner the free view was slid to: the log has
  "AnimatedBackdropDialog: the camera looks N from the middle of the
  land - brought back" and then "... turns round the middle of the land
  (X,Y)"; neither when the game is opened), and
  `headless_friends_modland_host` (two phones on one of the lands that
  came from a mod, with all that stands on it: the same blasts on both,
  line for line).  `headless_profile17`, run with a home whose profile
  has lands chosen, is the test of *Any*: "starting Classic: ... land
  any", and the profile afterwards has `landsOf=19` and Apocalypse's land
  still; with a land chosen again, it stays.  For the lands that came
  from mods: `tools/import_mod_lands.py check game` reads them without
  the game, and `S3D_TEST_LANDSCAPE=name,look,number,shape` starts a
  round on one of them in a shape and look of one's choosing.
  For version 20: `headless_aimmark` (a round of a standard game in which
  the aim mark is changed six times through the game's menu and
  *Settings*; the log names each mark as it comes on),
  `headless_keep_compare` (the pictures `scripts/run_keep_compare.sh`
  compares) and `headless_load` (the tour `scripts/run_load.sh`
  measures - not a test that passes or fails).
  For version 21: `headless_aimmark` is now every one of the twenty-eight
  marks, once from the side and once from behind the gun, through the
  bar of the game's menu - the script waits for each name, so the order
  is tested too -, round the end both ways, and the row of *Settings*;
  `headless_dice` rolls to Arizona now that the lands with a die come
  first.  `S3D_TEST_LAND_MERGE=1` makes the test build compare every
  list of triangles it puts the land together from with the patches'
  own lists (a line `[headless] ERROR: land merge` if one differs);
  `headless_land_merge` and `headless_posts_compare` are the pictures
  `scripts/run_land_merge.sh` compares.  The three scripts that compare
  pictures share `tests/tools/picture_diff.py` now.
  For version 22: `headless_charm_power` (run as `headless_gear` is) buys
  a Lucky Charm, drops the player's own Missiles on the player's tank
  until the charm has saved it, and asks the gun for all its power at
  the beginning of every turn: the log says what it took ("MobileGame:
  test: the gun at ... power 1000.0 of 1000.0 asked - the tank has 1.0
  of 150.0 life").  `headless_aimmark` begins at the gate, which a new
  profile has, and goes round the list from there.
  For version 23: `headless_aimmark` is gone with the marks;
  `headless_gate23` (run by `scripts/run_gate23.sh` with a home whose
  profile is as version 22 wrote it, another mark chosen) is a standard
  round with the hoop, the round's menu and *Settings*, where nothing
  about marks may be left.  `headless_classic_apoc23` fires the
  five of Apocalypse's six that are fired in the classic game's target
  practice, `headless_mods23` and `headless_apoc_mods23` the six after
  the mods in either game's (on the land Pyramids, where a tank stands
  in plain sight 86 away: the RPG is fired at it, at one further off
  than it flies, and steeply up); `headless_ai23` is a round against
  three hard computer players with the twelve on sale;
  `headless_charm_selfdestruct23` a Self Destruct under a Lucky Charm;
  `headless_friends23_host` / `_join` all twelve between two phones,
  with a Laser at a Mirror Shield (`scripts/run_pair23.sh`; a game
  without twists - a round of *Big bangs* makes every blast half as big
  again, and the checks count blasts by their sizes).
  `tests/tools/items23.py <kind> <log>` reads each of them and says
  what the run showed and what not.  New switches for the tests:
  `S3D_TEST_MONEY=<dollars>` (what a game with friends starts with),
  `option TestShield <name>`, `option TestGun same <barrel> <power>`,
  `option TestKillAll 2`, `option TestAim ... @<name>`; a beam, a fall
  and the Infiltrator say in the log what they did ("Laser: ...",
  "Fall: ...", "Sentry: ...").
  For version 24: the tests of the Apocalypse game are gone, and the
  scripts that began by tapping *Classic* no longer do (there is nothing
  to tap; three of the new ones wait for *Apocalypse* to be gone from
  the page instead).  `headless_townfire24` is the report's turn - six
  Meteor Showers over Apoc City in its stormy look, a round of Twisters
  - and says for every turn how long its shots went on and for every
  fire on a thing of the land what it took; with the fires as they were
  (`S3D_TEST_OLDFIRE=1`) and a limit of 40 seconds
  (`S3D_TEST_TURNCAP=40`) the same script is the test of the stop.
  `headless_roundcap24` ends a round while the town burns.
  `headless_doomsday24` is a round of *Doomsday* (run on a land without
  events, with them ten times as often - `S3D_TEST_SKYRATE=10` -, on one
  with meteors of its own, on one with lightning of its own, and
  without the twist: the events are the show they were),
  `headless_reactive24` one of *Reactive deaths* (the six new weapons
  set off beside a tank, then five tanks destroyed with real hits; and
  without the twist: tanks go off as they always did),
  `headless_friends24_host` / `_join` a round of either twist between
  two phones (`scripts/run_pair24.sh <name> 18|19`).
  `scripts/run_tests24.sh <name>` runs the nine single ones with what
  each needs in its environment; `tests/tools/items24.py <kind> <log>`
  reads them.  `mock_upgrade24` is this version's APK over a home
  version 23 left.  The tests that set off every weapon nobody can buy
  (`headless_crash_hidden_a..f`) were written anew: 143 of them now,
  version 23's and this version's among them.  New in the log for the
  tests: "ServerTurns: the shots went on for N seconds"
  (`S3D_TEST_SHOTTIME=1`), and with `S3D_TEST_BLASTLOG=1` "Burn: ..."
  (what a fire took from a thing of the land), "Event: ..." (what a
  land's event fired), "Lightning: ... passes ..." and "Invoke: ... sets
  off ..." (what a destroyed tank went off as).
  For version 25: `headless_about25` opens the *Play* screen and the
  host's page, takes pictures of both as they open and with other
  choices, and starts a game from *Play* as it was left; its log says
  for each of the two lines of small print how it was set - "[ui] small
  print of Mode: 2 lines, the widest 298 of 544: Standard: giant tanks,
  an aim hoop. | Easy: smaller tanks, an aim line." - and names every
  word of a button that is drawn cut short.  `headless_about25_low` is
  the same on a screen too low for the pages, where their rows roll
  (run it with a home whose `display.xml` has `UIScale` 130).
  `tests/tools/about25.py lines <log> wide|narrow [nogame]` reads them:
  the words are the sentences that were chosen, no line is wider than
  its room, one line on a screen on its side, and on an upright one two
  at most that end where the sentences do.  Two phones of different
  versions are `scripts/run_pair24.sh` with `HOSTBIN` naming the one
  binary and `BIN` the other (`items24.py pair` then compares what the
  game did on both, `about25.py mixed` looks for a phone that was
  turned away); a game saved by one version and taken up by the other
  is `headless_continue_a` run by the one and `headless_continue_b` by
  the other on the same home (`about25.py continue`).  `mock_continue25`
  is this version's APK over a home version 24 left, with a game it
  saved.
  For version 26: `headless_ai_shield26` is a round against three hard
  computer players with a Heavy Shield in every shop (run it with the
  `S3D_TEST_OFFER` its head names); `tests/tools/items26.py aishield
  <log> [before]` counts what they called close and far and what they
  fired - with `before` for the log of version 25's binary, which shows
  the fault.  `headless_land_round26` is a round of target practice on
  the land and in the look that `S3D_TEST_LANDSCAPE` names (`items26.py
  land <log> <name>`); `headless_toybox26` rolls the list of lands to
  three of Toy Box's, picks *Maya Pyramid* and plays on it (`items26.py
  toybox`); `headless_tourend26` wins the campaign's last stop for the
  first time (`items26.py tourend`); `headless_settings26` opens the
  *Display* tab of *All settings*.  For the words that were cut
  `headless_about25` is run again (version 25's test, upright, with
  `UIScale` 130): its log names every word of a button that is drawn
  cut short.  On the mocked Android `mock_pacing_caps26` and
  `mock_pacing_idle26` took the place of the two older pacing tests
  (`items26.py pacecaps <log>` and `paceidle <log>`), and
  `mock_update26` is this version's APK over a home version 25 left,
  with a game it saved.  Two devices on a land of Toy Box are
  `scripts/run_pair24.sh` with `S3D_TEST_LANDSCAPE` naming the land.
  *What was run for version 26* - what this version changed or added
  and nothing else ("Refrain from unnecessary test checking, only test
  the things you change or add"): the older tests were not run again,
  and there was no checking build.  All on Linux - no phone - and all
  on the build the APK was made from:
  - *The computer players and a shield* (`headless_ai_shield26`): with
    this version's binary and, for the fault as it was, with version
    25's; the numbers are in *New in version 26*.
  - *The frame rate*, on the mocked Android with a 60/120 Hz display.
    With *Frame rate* at Max (`mock_pacing_caps26`): the phone reported
    hot, then warm - the display stays at 120 Hz and the log says
    nothing; Battery Saver on - "frame rate limited to 30: Battery
    Saver", the display at 60 Hz; off again - "frame rate no longer
    limited", 120 Hz; Android's battery mode for the game - "frame rate
    limited to 30: battery game mode", and back.  With *Frame rate* at
    12 and a `display.xml` that still has an idle rate of 10
    (`mock_pacing_idle26`): a menu nobody touches is drawn 12 times a
    second, evenly, after six seconds and after 38, and with a finger
    down.  *Settings*: the *Display* tab has no row *Idle frame rate*
    (the picture was looked at).
  - *The ten lands.*  A round of target practice on each in its first
    look and in every look that is the mod's own - 19 rounds
    (`headless_land_round26`): each came up as the land and in the look
    that were named, a Missile was fired and came down, and none of the
    1,042 lists the land was drawn from differed from its patches.  The
    19 pictures were looked at.  The list of lands on a screen on its
    side and upright (`headless_toybox26`): the ten are there under
    their names, each with its picture; *Maya Pyramid* is picked and a
    round begun on it.  Two devices in a round of *Reactive deaths* on
    *Maya Pyramid*: 23 lines of what the game did, the same on both.
  - *The campaign's end* (`headless_tourend26`): the last stop won for
    the first time - the card reads "That was the last stop of the
    tour: the league is yours." and no more (the picture was looked
    at).
  - *Words that fit* (`headless_about25`, upright, *Size of everything*
    at 130%): the log names no word that is cut short; in the pictures
    *Their skill* on the *Play* screen - Targets, Easy, Normal, Hard,
    Mixed - and *Sides* on the host's page are the rows in smaller
    letters, every word whole.
  - *The APK*: 53,459,629 bytes, 2,227 entries; 44 more than version
    25's - the 34 files of Toy Box and the ten pictures - and none
    fewer; every game file is the tree's, the seven with a blank in
    their names among them; signed with the key version 25 was signed
    with; versionCode 26; the library names the game "ew-m26" in each of the
    685 places where it says what it is, and has none of the lines
    that went ("A second tour", "Idle frame rate", "the device is
    hot").  The icons were taken out of it and looked at: the LAV-25 on
    the island in every size, its outline in the one-colour layer.  On
    the mocked Android (`mock_first_start`, `mock_update26`): a first
    start unpacks 2,199 files, Toy Box's 34 among them, and comes to
    the menu; over a home that version 25 left, with a game it saved,
    the data is unpacked again, *Continue* is not offered, and a new
    game is saved as "ew-m26".
  Two mistakes turned up in the new tests themselves and were mended
  before the runs above: the list test rolled the list the wrong way
  for *Swamp* (the list has the lands that are made anew every round
  first), and the land check looked for a line only the computer
  players' test writes.  The pictures of the ten lands were taken by
  version 25's binary, which draws a land no differently.
  *What was run for version 25*, all on Linux - no phone - and all on
  the build the APK was made from:
  - *The two lines* (`headless_about25`): the *Play* screen and the
    host's page on a phone on its side (1334x600, 1600x720) and upright
    (600x1334), on a tablet both ways (960x600, 600x960), with *Size of
    everything* at its largest both ways up (130%: 461 units on the
    short side - on its side both pages roll there, and that screen is
    `headless_about25_low`'s) and at its smallest both ways (70%, on
    screens of 1905x857 and 857x1905: the interface is never drawn with
    less than a pixel to a unit, so 70% takes that many), and with a
    cutout at the side and a bar at the bottom.  On every one the words
    are the two sentences as they were chosen, and no line is wider
    than its room.  A screen on its side has each on one line - 570 and
    388 units wide in the 720 of the *Play* card; the host's page has
    from 900 to 1,845.  An upright phone has the modes' on two,
    "Standard: giant tanks, an aim hoop." over "Easy: smaller tanks, an
    aim line.", 298 wide in 544 and 540 (in 406 and 402 at 130%), and
    the twists' on one.  Upright at 70% the *Play* card is wide enough
    for its rows side by side, and the host's page has the modes'
    sentence on one line of its 797.  With the bar at the bottom the
    *Play* card's rows stand 50 apart and all of it is in view.  The
    game each script then starts is the one the rows said: an *Easy*
    one, its first round with a twist.  The pictures were looked at.
    Nothing but two words is cut short anywhere, and those two are old:
    "Targets" and "Normal" in *Their skill* on an upright phone at 130%
    (see *New in version 25*).
  - *Versions 24 and 25 together* (version 24's binary as it was tested
    and sent, and this one's; the same game data for both, since none
    of it changed): 24 hosts and 25 joins, a round of *Doomsday* - 508
    lines of what the game did, the same on both, 136 meteors and bolts
    on each; 25 hosts and 24 joins, a round of *Reactive deaths* - 30
    lines the same; neither was turned away.  And version 24 plays a
    game into its second round and is closed, version 25 is started on
    the same home: *Continue* is on the menu, the game is taken up and
    played to its end.
  - *The older tests*, on the plain build - 78 runs, and two of them
    again: the nine screens of the two lines once more and the low
    screen (10 runs; as that script was then, its two runs for 70% were
    on screens too small for it and came out as 100% again - 70% is the
    two runs named above - and the run of the ordinary script on the
    low screen went wrong as it had to: it taps rows that are under the
    fold there); the older tests (45 runs: the menus, the look-around,
    the lesson, a whole game and a win, the camera, *Settings*, target
    practice, a game left and taken up again, the rules, the twists,
    the weapons, the views, the shop - both ways up where they have
    both); version 19's (10: the two modes, the lands' list, the dice,
    the free view, the menu's camera, the land a new profile starts
    with, the Spotter Drone in the campaign); version 22's (4: the hoop
    at three powers, the gear, a charmed tank's power both ways up);
    the gate with a profile version 22 wrote, both ways up (2); version
    23's weapons (4); two phones with version 23's twelve weapons (842
    lines the same on both); and, of version 24's own nine, the town on
    fire (six Meteor Showers: the turns' shots went on for 39, 29, 31,
    28, 29 and 29 seconds, none had to be stopped, 28 buildings were
    set alight and none more than three times).  Every list the land is
    drawn from was checked on the way (7,997 checks): none different
    from its patches.  180 turns were timed in 50 of the runs: the
    longest 39 seconds, the town's; 28 without a town.
    Two runs did not show what they are for - both because of where
    the land that was drawn put the player's tank, and both did when
    they were run again.  `headless_views` upright: on the land *Gronk*
    the tank stood on a ledge low in the middle of the picture, just
    where the script taps "the land", and the game took the tap for one
    on the tank, as it should ("the look comes home to the tank").
    `headless_charm_power` upright: on *Big Hill* in its look with a
    town a factory stood beside the tank, the tank's own first Missile
    set it off, and the tank was gone in its first turn, charm and all,
    before the gun could be asked with one life.  On those two lands,
    with their numbers, this version's binary and version 24's both
    pass.
  - *Not run again for this version*, to have it out sooner - the game's
    code is version 24's but for the two screens, and the two-phone
    rounds above have the same game on both versions line for line: the
    other eight of version 24's own tests (the two limits of a turn,
    *Doomsday*, *Reactive deaths*), the two-phone rounds of its two
    twists between two phones of this version, the frame pacing on the
    mocked Android, and two-phone rounds with the checking build as the
    host.
  - *The APK* (52,985,150 bytes): the zip, the v2 signature (the signer
    is version 24's, so it installs over it), the version numbers, every
    game file against the tree; it has the 2,183 entries version 24's
    APK has and differs from it in the library, the manifest, the stamp
    of the version and the three files of the older kind of signature -
    each of the 2,153 game files is version 24's byte for byte.  The
    library taken apart (`llvm-objdump`; a string as short as the
    game's version is put together from numbers in the code, there is
    no text to search for): the game is "ew-m24" in each of the 685
    places where it says what it is, as in version 24's library, and
    the app's own "25" is in it once.  On the mocked Android: the first
    start from the APK; a game through the app's lifecycle; this APK
    over a home left by version 24 with a game it saved (the data is
    unpacked again, nothing is deleted, *Continue* is on the menu, the
    game is taken up in its shop, a turn is played, the app is sent to
    the background and back, the game is left - and is still there);
    and a fault in the middle of a round: the note it leaves says of
    the state "ew-m25; ...".  *Credits* ends with "Scorched3D for Android, version 25
    (Scorched 3D 44.3)." (`headless_credits25`, on the plain build).
  - *The checking build* (address sanitizer, undefined-behaviour checks,
    the array check of every draw call): the two lines on a phone on
    its side, upright and on the screen too low for the pages; the menu
    with *Settings* and *Credits*; a whole game upright - 5 runs, no
    address error, no report of undefined behaviour that the PC game
    does not have, no array a draw call could not read (727,594 draw
    calls looked at), no list of the land different from its patches.
  *What was run for version 24*, all on Linux - no phone - and all on
  the build the APK was made from:
  - *The turn that did not end* (`headless_townfire24`): six Meteor Showers, the shots of the six turns went on for 32, 28, 28, 42, 28 and 28 seconds and no turn had to be stopped; 23 buildings were set alight, none more than three times, and their own fires went off 58 times in all.
    With the fires as they were and the limit at 40 seconds:
    two of the six turns were stopped at 40 seconds, on the game's side and on the phone's alike, the others ended by themselves, and the game was played through its sixth turn.  A round that is over while the town burns
    (`headless_roundcap24`, limit 20 seconds): 20 seconds after the last tank was gone what still burnt was taken away and the scores came; with the game's own limit, in a run of its own, 90 seconds after.
    And the game as it was, once, with no limit at all: the shots of the
    first turn went on for 254.9 seconds, those of the second for 217.0,
    and the fourth turn was not over when the script gave up.
  - *Doomsday* (`headless_doomsday24`): on a land without events, ten times as often: 78 showers (375 blasts of 4, hurt by half) and 161 bolts in a round of eight turns; bolts passed tanks ten times and took 10 or 20 each time, three meteors reached a tank (a quarter, four fifths and half of the 25 a direct hit takes).  At the mod's own pace on the Moon, which has meteors: 6 showers - every one of them the land's own event, now hurting - and 17 bolts in the round, one meteor on a tank (25), no bolt near one.  On a stormy ridge, which has lightning: 16 bolts, the land's own, and 9 showers; nobody hit.  Without the twist on the Moon: five showers of the harmless kind, nothing of the twist's.
  - *Reactive deaths* (`headless_reactive24`): the six set off beside a tank - Landscaper (the fall into its crater took 75), Quicksand (35, a fall too), EMP Missile (25), Acid Blast, Fatman (110, and 15 for the fall), Gas Grenade - and then five tanks destroyed, which went off as a Dirt Charge, three Heavy Riot Bombs and the Tank Explosion (in other runs of the same script: Quicksand, a Ton Of Dirt, an EMP Missile, a Nuke, a Funky Bomb).  Looked at in pictures as well: the crater, the ring of the EMP, the green cloud.  Without the twist the same five went off as two Baby Nukes, a Heavy Riot Bomb, a Dirt Charge and a Ton Of Dirt.
  - *Two phones on one machine* (`headless_friends24_host` / `_join`),
    a round of each twist: *Doomsday* (ten times as often): 604 lines of what the game's things did - events, blasts, bolts, falls, what every hit took - the same in both logs, line for line, 144 events of the sky on each phone; *Reactive deaths*: 46 lines the same, the computer's two tanks went off as a Ton Of Dirt each, on both phones.  Version 23's two-phone test
    (all twelve weapons, no twists) again: 850 lines the same.
  - *The older tests* (65 runs, all through): the menus,
    the look-around, the lesson and the menu of a returning player both
    ways up, the camera, a whole game both ways up and a win,
    *Settings* and target practice both ways up; a game left and taken
    up again, and one whose player is destroyed on the way; the rules
    and three of the older twists; the port's own weapons of versions 10
    and 13 and sudden death; the aiming aids, the views, the side view
    of a shot and the spotter's advice; the walls; the shop and the
    buried tanks.  Version 19's own - the two modes, the list of lands
    both ways up, the dice, the free view, the menu's camera, the land a
    new profile starts with, the Spotter Drone in the campaign.  The
    hoop at three powers, the gear in a real game and a charmed tank's
    power both ways up; the gate with a profile version 22 wrote, both
    ways up; version 23's weapons - Apocalypse's six and the mods' six
    in target practice, the round against three hard computer players,
    the charm and the Self Destruct.  Nothing had to be run twice.
    The longest a turn's shots went on in all of these: 42 seconds, the fourth turn of the town on fire (211 turns timed in 58 of the runs; the longest without a town alight 28, a Meteor Shower in target practice).
  - The check of every list the land is drawn from
    (`S3D_TEST_LAND_MERGE=1`, version 21) was on in the 75 runs with one
    phone: none different from its patches.
  - *The APK* (52,982,226 bytes, 2,153 game files - 186 fewer
    than version 23's): the zip, the v2 signature (the signer is version
    23's, so it installs over it), the version numbers, every game file
    against the tree, nine of the new strings in the library and seven
    of the game that is gone not in it; no file of the mod's folder
    packed, all 200 that version 23 had there on the list of files to
    delete, the mod's `authors.txt` and `license.txt` beside the game's
    data byte for byte.  On the mocked Android: the first start from the
    APK (no folder of the mod in the unpacked data); this APK over a
    home left by version 23 with a game saved in it, the Apocalypse game
    set up in its profile for *Play* and for friends and a land chosen
    for each - the first start says "200 files of an earlier version removed", the mod's folder is gone from the unpacked data, the three papers are beside the game's, the profile written afterwards has the land that was chosen for the classic game and none of the four lines of the choice, *Play* has no *Game* row (the test waits for *Apocalypse* and *Classic* to be gone from the page), the saved game is not offered, and a game is played on the chosen land; a game through the app's lifecycle; the
    frame-rate limits and the idle rates.
  - *The checking build* (address sanitizer, undefined-behaviour checks,
    the array check of every draw call): a turn that is stopped (three times in its run), a round's end that is, the town on fire, *Doomsday* twice, *Reactive deaths*, all 143 weapons nobody can buy set off beside a tank (the nine new ones among them) and the four that move the player's tank, and both twists between two phones with the checking build as the host (1,864 and 82 lines the same) - 18 runs, no address error, no report of undefined behaviour that the PC game does not have, no array a draw call could not read (34,200,000 draw calls looked at), no list of the land different from its patches.  Two things about these runs are the tests' and not the game's.  The test of the weapons that move the tank was dealt the land *Ship* the first time, where the tank's fuel took it to the rail and the script found no land ahead of it to tap; with a land named it got through.  And the round that ends while the town burns is five seconds of script on the plain build and twenty-odd seconds of game on this slow one: with a limit of 20 seconds the turn's own stop came first, with 40 it was the round's end that was stopped, as meant (with the game's own 90 the fires of that run had burnt out by themselves before the limit; on the plain build they had not, and were stopped at 90).
  *What was run for version 23*, all on Linux - no phone - and all on
  the build the APK was made from:
  - *The older tests* (57 runs, all through): the menus, the
    look-around, the lesson and the menu of a returning player both ways
    up, the camera, a whole game both ways up and a win, *Settings* and
    target practice both ways up; and, wider than for version 22 because
    both games' data and the aim help changed: an Apocalypse game both
    ways up, its practice and a game of it left and continued; the
    port's own weapons of versions 10 and 13 and sudden death; the
    aiming aids, the views, the side view of a shot and the spotter's
    advice; the walls (the spotter's "off the map" among them); the
    shops of both games and the buried tanks.  Version 19's own - the
    two modes, the list of lands both ways up, the dice, the free view,
    the menu's camera, the land a new profile starts with, the Spotter
    Drone in the campaign.  The hoop at three powers
    (`headless_shortline`), the gear in a real game and a charmed tank's
    power both ways up.
    `headless_gear` and `headless_charm_power` are one-round games now.
    As games of three rounds they still passed on the checking build,
    and `headless_gear` failed once on the plain one: when the player's
    tank is gone the script goes on waiting for the round's score at its
    old pace, and on a busy machine the next round's shop had come up by
    then.  With one round the score stays.  The two RPG parts of
    `headless_mods23` / `headless_apoc_mods23` take their pictures by
    the clock for the same kind of reason: on the checking build the
    rocket's blast was over before the script looked for it.  Neither
    was the game's fault; both were found because the runs' own lines
    are read, not only whether a run got through.
  - *The gate* (`headless_gate23`, a phone on its side and upright, with
    a profile as version 22 wrote it, mark 3 chosen): the log names the
    gate and no other mark, the pictures have the hoop from behind the
    gun and from the side, the round's menu has *Settings* and no *Aim
    marks*, *Settings* no row for a mark - the test waits for each of
    the three old places to be gone -, and the profile written
    afterwards has neither of the two old lines.
  - *Apocalypse's six in the Classic game* (`headless_classic_apoc23`,
    target practice on Pyramids): Lightning Strike 22 blasts of a bolt's
    column (two bolts), Lightning Storm 132 (twelve), Meteor Shower its
    forty-eight meteors, Earthquake six pulses of 128 and its fissure
    (in this run a quarter to three quarters of a life from each of the
    five targets - 34 to 107 -, in an earlier one 125 from one tank and
    under 10 from two far off), Self Destruct the blast of 48 and the
    end of the
    player's tank; the spotter silent about all of them.
  - *The six after the mods*, in the Classic game's practice and in the
    Apocalypse game's (`headless_mods23`, `headless_apoc_mods23`): the
    Infiltrator stands where it landed, fires six bursts at one tank
    within 80 and is gone after eighteen bullets; the RPG laid straight
    at a tank 86 away comes down within 6 of it, at one 196 away falls
    25 to 40 short - told "Power does not count here: raise the barrel"
    -, and fired steeply up goes off in the air and is told about the
    wall, not about power; the Roller MIRV's fifteen rollers, the Roller
    Pit's pit and eighteen, the Angry Mole's three mounds and holes with
    one tank heaved up three times and dropped 5 to 8 each time, the
    Inferno Cage's blast and six fire bombs.  Looked at in pictures as
    well: the figure standing, facing and firing, the rocket, the
    rollers, the pit, the lift, the cage rolling with fire in it.
  - *The computer players* (`headless_ai23`, three hard ones, the twelve
    and Missiles on sale): each of the three bought an Inferno Cage, two
    Roller Pits, an Infiltrator, two Roller MIRVs and Missiles, and none
    of the eight things it cannot use; in the round they fired three
    Inferno Cages, four Roller Pits and an Infiltrator - "close" seven
    times, "far" five, the small weapon then -, and the player's tank
    and two of their own went to them.
    And once by hand with a Heavy Shield on sale as well, every tank
    behind one: "far" fifty-six times of sixty and the small weapon
    fifty-six times (see *New in version 23*).
  - *A Lucky Charm and a Self Destruct*
    (`headless_charm_selfdestruct23`): the tank is destroyed - 120, then
    30 -, no charm saved it; one charm saved a computer player's tank
    from another's Missile in the same game.  An Angry Mole
    on a tank behind a Heavy Shield, by hand: three rises and three
    falls, 65 taken.  The Apocalypse game's Shotgun and machine gun, by
    hand: "Power does not count here".
  - *Two phones on one machine* (`headless_friends23_host` / `_join`,
    nine turns, one round): all twelve fired, 855 lines of
    what the game's things did - blasts, beams, bursts, rises, falls,
    what every hit took - the same in both logs, line for line.  The
    Mirror Shield: the lower phone's first Laser went through the other
    tank behind its Heavy Shield (33 taken), its second - the Mirror
    Shield raised in between - stopped at the shield and took nothing;
    the other phone's beams passed over a tank that stood too low for a
    gun that cannot point below level.  (The first runs of this test
    were games with twists, as a game with friends is unless the host
    says otherwise, and got through - until a round of *Big bangs* came
    up: every blast half as big again, none of the sizes the checks
    count.  The two phones still had the same game, 957 lines of it.
    The test's game has no twists now.)
  - The check of every list the land is drawn from
    (`S3D_TEST_LAND_MERGE=1`, version 21) was on in all of these: none
    different from its patches.
  - *The APK* (54,651,752 bytes, 2,339 game files): the zip,
    the v2 signature (the signer is version 22's, so it installs over
    it), the version numbers, every game file against the tree, seven
    of the new strings in the library - and none of the old marks'.  On
    the mocked Android: the first start from the APK, this APK over a
    home left by version 22 with a game saved in it and another mark in
    its profile - the lines are gone from the profile afterwards, the
    round has the hoop -, a game through the app's lifecycle, the
    frame-rate limits and the idle rates.
  - *The checking build* (address sanitizer, undefined-behaviour checks,
    the C++ library's debug mode, the array check on every draw call),
    built from the same source as the APK: the gate with version 22's
    profile, Apocalypse's six, the six after the mods in both games'
    practice, the round against the computer players, the charm and the
    Self Destruct, the gear in a real game, and the two phones with the
    checking build as the host (all twelve, the same game line for line
    there too) - 8 runs, no address error, no report of undefined
    behaviour that the PC game does not have, no array a draw call could
    not read (2,268,000 draw calls looked at), no list of the land
    different from its patches.
  - *Not run:* a phone.  How the twelve play - whether an RPG is easy
    enough to lay by eye, whether a Roller Pit at 14,000 or an Angry
    Mole at 5,000 is too good for its price, what an Earthquake does to
    a round with six tanks - is for players to say; the prices are a
    first guess from what each took in the tests.  The game's own
    crash check of every weapon (version 17) was not run again as a
    whole: the twelve were fired on the checking build one by one
    instead.  The drawing was not measured again: of the picture only
    the marks changed.  Bluetooth and Wi-Fi Direct - not touched - were
    not exercised beyond the game of two phones on one machine.
  *What was run for version 22*, all on Linux - no phone - and all on
  the build the APK was made from:
  - *The older tests*: the menus, the look-around, the lesson and the
    menu of a returning player both ways up, the camera, a whole game
    both ways up and a win, *Settings* and target practice both ways up
    (16 runs); version 19's own - the two modes (0 lines out of place),
    the list of lands both ways up, the dice, the free view, the menu's
    camera, the land a new profile starts with (two runs), the Spotter
    Drone in the campaign (10 runs); the short line - all through.
  - *The gate.*  `headless_aimmark`, a phone on its side and upright: a
    new profile's mark is the gate; from there round the list through
    the bar, from the side and from behind the gun, and the row of
    *Settings* a step on and two back.  By hand, one home started twice:
    a profile as version 21 wrote it, with the *Rings* chosen, has the
    gate at its first start under version 22 ("AimAssist: aim mark 12");
    the *Sight* chosen then is in the profile and is there again at the
    second start.
  - *The Spotter Drone* (`headless_gear`: a charm, a policy and a drone
    bought in a standard game): the picture with the drone over the
    tank has the drone's line and no hoop, as before; the charm saves
    the tank and the policy pays, as before.
  - *Full power* (`headless_charm_power`, on its side and upright; read
    by `tests/tools/check_charm_power.py`): the log has "power by health
    off" in the round's rules, and the gun takes 1000 of 1000 asked with
    150 life, with the 69 a Missile on its own tank leaves it, and with
    the 1 its Lucky Charm leaves it; the picture of that turn has one
    life at the top and the power bar full.
  - *Two phones on one machine* on Airfield: the same game, line for
    line (15 lines each), nothing refused.
  - The check of every list the land is drawn from
    (`S3D_TEST_LAND_MERGE=1`, version 21) was on in all of these: at
    least 3,700 lists, none different from its patches.
  - *The APK* (54,232,957 bytes, 2,302 game files): the zip,
    the v2 signature (the signer is version 21's, so it installs over
    it), the version numbers, every game file against the tree, the new
    strings in the library.  On the mocked Android: the first start from
    the APK, this APK over a home left by version 21 with a game saved
    in it - the profile there goes to the gate -, a game through the
    app's lifecycle, the frame-rate limits and the idle rates.
  - *The checking build* (address sanitizer, undefined-behaviour checks,
    the C++ library's debug mode, the array check on every draw call),
    built from the same source as the APK: every aim mark from the gate
    round the list, a charmed tank's power, the gear in a real game, the
    land together against patch by patch - no address error, no report
    of undefined behaviour that the PC game does not have, no array a
    draw call could not read (949,000 draw calls looked at in
    all).  The charm's run was made twice: the first time the script
    still tapped the charm in the shop's list, the tap came while the
    list was gliding on that slow build, nothing was bought - and the
    run was "through" having shown nothing, which only the log told.
    The script asks for the charm by name since, and the checker above
    reads every run of it.
  - *Not run:* a phone.  The drawing was not measured again - nothing
    of it changed since version 21.  How a game plays in which nobody
    grows weaker as it is hit - whether rounds drag, whether the
    computer's tanks are too much at the end of one - is for players to
    say.  Bluetooth and Wi-Fi Direct - not touched - were not exercised
    beyond the one game of two phones on one machine.
  *What was run for version 21*, all on Linux - no phone.  Everything
  below ran on the build the APK was made from, unless it says otherwise:
  - *The older tests*: the menus, the look-around, the lesson and the
    menu of a returning player both ways up, the camera, a whole game
    both ways up and a win, *Settings* and target practice both ways up
    (16 runs); version 19's own - the two modes (0 lines out of place),
    the list of lands both ways up, the dice, the free view, the menu's
    camera, the land a new profile starts with (two runs), the Spotter
    Drone in the campaign (10 runs); the short line - all through.  One
    old script was changed, not the game: `headless_dice` rolls the list
    to Arizona, which is no longer on its first screen.
  - *The aim marks* (`headless_aimmark`, a phone on its side and
    upright): all twenty-eight through the bar of the game's menu, from
    the side and from behind the gun - the script waits for each name -,
    round the end both ways, the bar away, the row of *Settings* a step
    on and two back.  The fifty-six pictures of a run were looked at
    side by side.  On an earlier build of the same code: the bar and
    the row of *Settings* on a phone upright and on its side.
  - *The line seen from above* (one script, the look-around tilted
    steeply and turned round the tank in eight steps, an *Easy* game):
    version 20's build draws no line in three of the eight views,
    version 21's (the build before the land's change) in all of them.
  - *The land put together* (`scripts/run_land_merge.sh`, High detail):
    on a land 256 wide, on the one 320 wide (USA) and on the one 512
    wide (Big), five views each, drawn together, patch by patch and
    together again: "the same pictures" every time, and
    534 lists checked triangle for triangle against
    the patches' own, none different.  Draw calls in the two frames
    between the pictures: 473 to 568 patch by patch and 288 to 323
    together on the first, 437 to 768 and 270 to 392 on the second, 1,244
    to 2,204 and 585 to 754 on the third.  That check
    (`S3D_TEST_LAND_MERGE=1`) was also on in every run of the two items
    above and in the two phones' game: at least 2,800 lists
    more, none different.  The posts round the arena
    (`SCRIPT=tests/headless_posts_compare.txt`): the same pictures from
    close by, from a corner and from above.
  - *The pictures compared* (`scripts/run_keep_compare.sh`,
    `scripts/run_draw_compare.sh` - versions 7's and 20's shortcuts with
    the new ones on): every pair "same", in the end.  The first two runs
    of each called a pair or two "different" - the kept trees from close
    by both times; of the older shortcuts the water and the markers in
    one run, the water from close by in the other.  The tank happened to
    stand where a long shore was in view, and the shore's waves alone
    moved more between two pictures than the rule allowed (the first
    script on version 20's build, the tank elsewhere: all "same").  The
    pictures of a pair called different were looked at - the trees and
    the land the same, the waves not - and the scripts now also judge a
    pair by what differs outside the places that move anyway
    (`tests/tools/picture_diff.py`: 0.01 to 0.06 percent of the pixels in
    every pair of the last runs).
  - *The lands.*  `tools/import_mod_lands.py check`: 29 lands whole, 244
    files and 71 pictures of models, none spare; against version 20: 20
    files fewer (the three buildings' models and pictures), two
    placement files changed, the list of lands byte for byte the same.
    A round on North America with pictures of the places the buildings
    stood: none there, the Great Lakes painted.  Its picture for the
    list and Titan's made again from the game.  On the checking build a
    round with seven targets and a shot on North America and on Titan.
    The list's order from the log of `headless_dice`: as given above.
  - *Two phones on one machine* on Airfield: the same game, line for
    line (21 lines each), nothing refused.
  - *The load* (`scripts/run_load.sh`, High detail, 1600x720): the table
    above.  (A second run of the same tour on an earlier build of the
    same drawing code: 69, 213, 219, 395 and 183 - the smoke of a shot is
    not the same twice.)  Turn about in one round, the land together and
    patch by patch: 156 to 221 draw calls a frame against 328 to 359,
    and no difference in the time of the game's own thread that could
    be told from the noise - a draw call costs next to nothing in the
    software the test build draws with.  Nearest first against the
    map's order, turn about, looking low across hills: 111 and 112 ms of
    the whole process a frame against 142 and 127 in the second and
    third pair, 129 against 122 in the first; from behind the gun 147 to
    179 against 158 to 166.
  - *The APK* (54,232,433 bytes, 2,302 game files): the zip,
    the v2 signature (the signer is version 20's, so it installs over
    it), the version numbers, every game file against the tree, the new
    strings in the library.  On the mocked Android: the first start from
    the APK, this APK over a home left by version 20 with a game saved
    in it, a game through the app's lifecycle, the frame-rate limits -
    at the first thermal step the rate now stays as it is - and the
    idle rates.
  - *The checking build* (address sanitizer, undefined-behaviour checks,
    the C++ library's debug mode, the array check on every draw call),
    built from the same source as the APK: every aim mark through the
    bar and *Settings*; the land together against patch by patch on the
    lands 256 and 512 wide; the list of lands upright; the menu's cards;
    the kept trees and the world as a picture; a round with a shot on
    North America and on Titan - eight runs, no address error, no
    report of undefined behaviour that the PC game does not have, no
    array a draw call could not read (902,000 draw calls looked at
    in all), no list of the land that differed from its patches.
  - *Not run:* a phone.  What fewer draw calls are worth there, and
    whether a phone's chip gains anything from the land being drawn
    nearest first, is not known; neither is how the twenty-two new aim
    marks look and play under a thumb - they were made to be tried.
    Bluetooth and Wi-Fi Direct - not touched by this version - were not
    exercised beyond the one game of two phones on one machine.
  *What was run for version 20*, all on Linux - no phone:
  - *The older tests.*  The source changed three times in small ways after
    the long run, so it is said which build ran what.  On the build
    before the last three changes (the rest made to wait for nothing
    happening, the picture tied to the size of the window, the governor
    counting only the actions the game waits for): the menus, the
    look-around, the lesson and the menu of a returning player both ways
    up, the camera, a whole game both ways up and a win (12 runs);
    version 19's own - the two modes (0 lines out of place), the list of
    lands both ways up, the dice, the free view, the menu's camera, the
    land a new profile starts with (two runs), the Spotter Drone in the
    campaign; the short line; the aim marks; *Settings* upright - all
    through.  On the build before the last change: *Settings* and target
    practice both ways up, the menu's cards, a whole game, the aim marks.
    On the last build: the menu's cards, a whole game, the aim marks, a
    round left waiting.  Two of the old scripts were mended, not the
    game: `headless_settings` on a phone on its side (the new *Aim mark*
    row puts the small map's row under the edge; the script rolls the
    list now) and `headless_practice` (it rolled the list of weapons to a
    weapon that has not been in view at that point since the list grew).
  - *The pictures compared* (`scripts/run_keep_compare.sh`, last build):
    the trees drawn the plain way differ from the kept batches in 2.2% of
    the pixels (0.29% clearly) from the turn's view and 1.9% (0.25%) from
    close by - two pictures of the kept batches a few frames apart differ
    in 2.4% (0.43%) and 2.1% (0.34%): birds, flags, smoke.  The world
    drawn behind the game's menu differs from the picture kept of it in
    1.1% (0.07%).  851 tree passes drew kept batches, 45 worked their
    corners out.  `scripts/run_draw_compare.sh` (version 7's shortcuts,
    with the new ones on): every pair "same".
  - *The lands with people.*  `tools/import_mod_lands.py check`: 29 lands
    whole, 249 files and 86 pictures of models, none spare; against
    version 19: 15 files more (the figures' shapes and textures, the
    masks that place them), four placement files changed, the list of
    lands byte for byte the same.  The four lands started with seven
    targets and a shot each.  Pictures from close by of a guard, a
    soldier and a mechanic looked at: drawn faces, no photograph.  Two
    phones on one machine on Airfield: the same game, line for line.
  - *The load* (`scripts/run_load.sh`, High detail, 1600x720): the table
    above; second by second in a round left alone: the rest begins forty
    seconds after the last thing that happened.
  - *The APK* (54,905,857 bytes, 2,322 game files): the zip, the v2
    signature (the signer is version 19's, so it installs over it), the
    version numbers, every game file against the tree, the new strings in
    the library.  On the mocked Android: the first start from the APK,
    this APK over a home left by version 19 with a game saved in it, a
    game through the app's lifecycle, the frame-rate limits - "frame
    rate limited to 30: the device is getting warm" in the log at the
    first thermal step - and the idle rates.
  - *The checking build* (address sanitizer, undefined-behaviour checks,
    the C++ library's debug mode, the array check on every draw call),
    built from the source before the last change (an accessor of the
    action controller and its two callers): the aim marks through
    *Settings* in a round, the picture comparison's script (kept batches
    in 849 tree passes, the world as a picture behind the menu), the
    menu's cards, the list of lands upright, and a round with a shot on
    Alcatraz, Airfield, Night Airfield and airfield - eight runs, no
    address error, no report of undefined behaviour that the PC game
    does not have, no array a draw call could not read (38,000 to
    168,000 draw calls looked at in a run).
  - *Not run:* a phone.  The copy of the frame into a texture ran on
    Mesa's OpenGL ES only; on a phone's GPU the game checks the first
    copies for an OpenGL error and, on one, draws the world every frame
    as before (the log says so).  The whole regression was not repeated
    on the last build, and Bluetooth and Wi-Fi Direct - not touched by
    this version - were not exercised beyond one game of two phones on
    one machine.
  *What was run for version 19*, all on Linux - a short list, on
  purpose: "You don't have to do redundant testing, just make sure it's
  fine."  **The lands from the mods.**  `tools/import_mod_lands.py`
  plays a round of target practice on every land it converts, in its
  first shape and look and in every shape and look that is the mod's
  own: 43 such rounds for the 29 lands of the three mods that are in, 54
  for the 27 of the two that are not; all came through (the repairs it
  made on the way are in `data/modlands/README.txt` and in *New in
  version 19*).  `check` on the game as it is given out: 29 lands whole,
  238 files asked for, 82 pictures of their models, none that nobody
  asks for.  Then every one of the 29 was started once more from that
  data with seven targets: eight giant tanks placed on every land (none
  nearer than 18 to another), a Missile fired at the nearest, the turn
  over.  Their pictures were taken from the game and looked at, and the
  list with them both ways up.  Two phones played a round on
  Scavenger Hunt's Airfield: the same game on both.
  **The rest.**  The menus, the look-around, the lesson and a whole game,
  each both ways up, the camera and a won game (12 runs); a game in each
  mode with `mode18.py` (nothing amiss), the list of lands both ways up,
  the dice ("73 lands for Classic, 14 of them shaped anew every round"),
  the free view, the campaign with a drone, the menu after a match, the
  profile with lands chosen (twice), the short line: 23 runs, all
  through.  The pages that lost their small print, the lesson's changed
  step and the *Credits* screen were looked at.
  **The checking build** (address sanitizer, undefined-behaviour checks,
  the C++ library's debug mode, the array check on every draw call),
  built from the final source: the game's mode page, the menu after a
  match, the land list upright, and a round on eleven of the new lands
  (Ruins, Ship, Big,
  Titan, Airfield, Night Airfield, Alcatraz, North America, riflerange,
  2forts, airfield) - fourteen runs, no address error, no report of
  undefined behaviour that the PC game does not have, no array a draw
  call could not read (46,000 to 181,000 draw calls looked at in a run).
  **The mocked Android**, with the APK that is given out: the first
  start, a game through the app's lifecycle, and a home left by version
  18 under it - its data unpacked anew (the 328 files of the mods'
  lands among them), its saved game not offered, its profile with
  `landsOf=19`.  The APK: the signer is the earlier versions',
  versionCode 19, and its 2307 game files are the tree's.  The icon was
  looked at under a round and a square mask and at the sizes a launcher
  shows it in.
  Which build: all of this is on the final source (the land-list runs
  and the 29 starts on the game data as it is given out).  Nothing was
  run on a phone.
  *What was run for version 18*, all on Linux - and less than for
  version 17, on purpose: what was run then and has not changed since
  was not run again (every weapon through the checking build; the mocked
  Android's rotation, keyboard, frame pacing and Bluetooth; the campaign
  by a slow player).
  **Giant tanks as the rule.**  The tests of the earlier versions - 56
  runs: menus, the lesson, a whole game both ways up, the shop, saving
  and going on, the views, the rules and twists, both games - set up
  their games as a new profile does, so all of them now play with giant
  tanks and without the aim line: all 56 ran through.  After the free
  view went in, the 27 of them that have to do with the views and the
  controls ran again: all 27 (one - a whole game on an upright phone -
  only when it ran alone: beside the Android build it ran out of time).
  **The things of versions 14 and 15 with giants** (they had only been
  fired at that size, for crashes): the 5 + 15 runs of those versions'
  item tests, with their checks.  Three things came of it.  The Magnet
  pulls a tank to five times its scale short of where it lands - fifteen
  for a giant - so a test that put it fifteen short pulled nothing: it
  aims thirty short now.  The Wind-up Mouse stopped at the edge of the
  giant's shelf (see *New in version 18*): mended, and the test passes.
  The Pillar lifts a giant in four steps where the test counted three:
  the test takes either.  Everything else as before: the Big Shove, the
  Swapper, Chain Lightning, the Sinkhole, Powder Kegs, the Air Strike,
  the gear, Time Bomb, Snowball, Bowling Ball, Fireworks, Freeze Bomb,
  Thunder Cloud, Tornado, Supply Flare, Bounty, Anchor, Repair Bot, the
  mod's six in the Classic shop, the clock on turns, the eight twists of
  version 15.
  **The modes, the lists, the old profile**: `headless_mode` (0 bad of
  `mode18.py`'s checks), `headless_mode_easy` both ways up,
  `headless_profile17`, `headless_land` both ways up, `headless_rounds`,
  the two `headless_rounds_continue`, `headless_dice`, `headless_free`
  both ways up; and two pairs of phones on this machine -
  `headless_friends_mode_host` + `_join` (63 lines of blasts, shoves,
  knocks and the rest, the same on both phones line for line; both play
  with tanks of 150 per cent and the line, the host alone sees the whole
  flight with its drone) and `headless_friends_land_host` + `_join` (Apoc
  City, found in the list by `seeka`; 84 blasts, the same on both).
  **The campaign**: its five flow tests and `headless_campaign_drone`;
  and every stop played once more by the scripted player that goes for
  the stars, with giant tanks and the two bosses at four times the
  models: all 54 stars again, with the plans of version 17 unchanged -
  aimed shots end a fight with giants sooner (the fifteenth stop in two
  shots, the sixteenth and seventeenth in one), no goal became
  impossible, none was changed.  Whether the goals are as hard as they
  should be for somebody who aims by eye was not measured: the scripted
  player works its aim out.
  **Where giants stand**: before anything was changed, every land of
  both games (84) was started with eight giant tanks - all eight were
  placed on every one.  On the final rules the tight ones were tried
  again - the Cavern in both games, Icebergs, the Maze in both, Pillars,
  Ruffles, the Castle, the Moon, Hex Isle - with eight giants and with
  eight big tanks (16 runs): every tank placed, none nearer than 25 to
  another, and the new second search for a place never needed.
  **The pictures**: `tools/land_pictures.py` ran all 45 (44 of the
  Classic game, the mod's own Moon Craters); every picture was looked at,
  and the list with them both ways up in both games.
  **The checking build** (address sanitizer, undefined-behaviour checks,
  the C++ library's debug mode, the array check on every draw call),
  built from the final source, for what is new: a game in the standard
  mode with the eye taken through its three views (`headless_mode`), the
  free view (`headless_free`), the list of lands with its new pictures
  and dice on an upright phone (`headless_dice`), the campaign with a
  drone (`headless_campaign_drone`), and the two phones' game in *Easy*
  with the host on this build: no line of the address sanitizer, none
  of the array check in 3,068,479 draw calls, and of the
  undefined-behaviour check only the old places of the game's own code.
  **The mocked Android**, with the APK that is given out: the first
  start, a game through the app's lifecycle (to the background and back,
  the window resized, the eye through its three views), and a home left
  by version 17 under it - its data unpacked anew, "45 files of an
  earlier version removed" (the old pictures: none of them is left, the
  44 new ones are there), its profile read as *New in version 18* says,
  its saved game not offered.  The APK: the signer is the earlier
  versions', versionCode 18, and its 1950 game files are the tree's.
  Which build: the 56 runs of the earlier versions' tests are on the
  source as it was before the campaign lost its switch, the Mouse was
  mended and the free view and the dice went in; the campaign's 54
  stars, the item tests and the sixteen runs on the tight lands on the
  source before the last three of those (the two item tests the Mouse's
  mending changed: with it).  Version 18's own tests, the 27 runs about
  the views, the two pairs, the checking build's runs and the mocked
  Android are on the final source.  Nothing was run on a phone.
  *What was run for version 17*, all on Linux.  **The weapons.**  Before
  anything was changed, the eight "looks" tests - every weapon a tank can
  fire, 61 in the Classic game and 89 in the mod - on version 16's
  checking build (address sanitizer, undefined-behaviour checks, the C++
  library's debug mode, the array check on every draw call) at full
  detail: nothing.  Then version 17's checking build.  The accessories
  nobody can fire: the first of the twelve runs stopped at the two faults
  of *New in version 17*; with those mended all twelve ran through, 264
  accessories (107 + 157) set off - the game's side and the phone's side
  both say so in the log for each -, 11,311,588 draw calls looked at.
  The ones that move the tank, at the normal size: Teleport, Teleport
  Position, Fuel and Rocket Fuel in the Classic game, Teleporter, Blink
  Device, Fuel, Nitro and the Transporter in the mod each left the tank
  somewhere else, and Self Destruct went off.  The looks tests again on
  this build at full detail: 150 weapons fired, 9,196,894 draw calls.
  Then everything with *Giant* tanks: the looks (150 fired), the movers
  and the accessories nobody can fire (264 set off), 22 runs and
  16,935,132 draw calls.  In all of it not one line of the address
  sanitizer, not one array a draw call could not read, and of the
  undefined-behaviour checks only the old places in the game's own code
  (for a phone that hosts, one more of their kind that version 14's two
  phones had already shown: an empty message copied, `NetServerTCP3.cpp`).
  Two things in the *Giant* runs were looked into and are the game's own
  rules, not faults: the mod's Death's Head was a dud once (by then the
  earlier weapons had dug the giant tank into a pit under a cliff, the
  shell met the cliff on its way up, and a shell that is to open at the
  top of its flight does nothing when it meets the ground first), and
  Teleport Position once left the tank where it was (its shell came down
  in the shallows beside the tank it was aimed at - land at 2.7 where the
  water stands at 5 - and the game does not carry a teleport out to a
  place under water: the same shot again under a debugger stops at that
  check).  Both were run again by themselves with *Giant* tanks on the
  checking build of the final source: the Death's Head opened into its
  twenty warheads twice, Teleport Position moved the tank (and on the
  plain build also when its shell came down on a giant tank).
  (The game's own `test.lua` reports an error of its script when its
  accessory is set off, and the game goes on: left as it is.)
  **The lands.**  First on a copy of the data, then on the port's own:
  each of the 26 lands that came over, in every look its entry lists - 168
  games of target practice in the Classic game, a picture as the first
  turn begins, a Missile at the target furthest off - with nothing missing
  and nothing the game complained of; one picture of each land was looked
  at.  The Classic game's own eighteen lands with every look at least once
  (25 games), and the mod's forty with every look at least once (67): the
  same.  **Land and Rounds**: the tests of *Tests* above - `headless_land`
  both ways up, `headless_rounds`, `headless_rounds_continue_a` + `_b` -
  and the host's page both ways up with its list of lands for either
  game; the logs were read for what the tests are to show (five times
  "Landscape: Maze", four times "Landscape: Castle" after *Continue*,
  "rounds 1" and "rounds 5" in the rules of each round).  Two phones on
  one machine, the host choosing Apoc City and one round: twice, the
  second time with the host on the checking build - 28 and 18 lines of
  blasts (Missiles, an aeroplane's bombs, buildings going down) the same
  on both phones, line for line, and both phones' rules name the land and
  the one round.  **The campaign.**  Where everybody stands at each stop
  was looked at first (`option TestAim all`), and the lands' numbers
  chosen so that every opponent can be reached.  All eighteen stops by
  the player who hits with every shot: 54 stars of 54.  The fifteen
  battles by the slow player, on the final build: thirteen won, two lost
  (Newton's rematch at turn 6, when both tanks went in the same turn; the
  last boss at turn 16 - a player who hits with every other shot beat her
  in 14).  The five flow tests on a wide screen and four of them upright,
  with their pictures looked at.  Six stops - the three bosses, the
  horde, Mozart and Bach, the last puzzle - on the checking build of the
  final source, for all three stars: won, 2,614,227 draw calls, nothing
  found.  A profile from before version 17 whose tank is one of the
  fourteen prizes: it keeps the tank.
  **The earlier versions' tests** on version 17: the 56 (the tutorial
  upright had to be run again by itself - with three queues of tests and
  two builds on two processors its two swipes turned the gun 19.6 degrees
  where the tutorial wants 20: a swipe's reach goes by its speed on the
  clock), version 14's five (two of them again by themselves: in one the
  round was won before its last weapon, in the other the scores' thirty
  seconds were over before a busy machine had drawn the script's last
  steps - that one passed at its third run, with nothing else running),
  version 15's fifteen and version 16's twelve.  The APK
  on the mocked Android: first start, lifecycle, rotation, the
  orientation setting, the keyboard, pacing twice, two phones over the
  mocked Bluetooth, and the update over a home left by version 16 - "283
  files of an earlier version removed", none of the 283 left, every one
  of the APK's 1,950 game files on disk, the profile kept, the old game
  not offered.  The APK itself: zip test, the signature (the signer is
  version 16's, or it would not install over it), version code 17, every
  asset the same bytes as the tree's file; the patch of the source
  archive applied to a clean checkout gives the tree the APK was built
  from.
  Which build: the checking build of the first passes is the source as it
  was at mid-morning; what changed after it - the campaign's table, its
  card and two of its rules (when a boss digs, no banner at a stop's end),
  the two kinds of computer player, the scripted player's aim, and two
  small things in the menus (the note under a land's tile no longer cut
  short on a narrow tile, the host's *Land* button with the same sign as
  the one on the *Play* page) - is not in the weapons' code, and the
  checking build of the final source ran the campaign's six stops, the two
  phones and the two *Giant* runs above.  The 54 stars and the 168 games
  on the new lands are on the build before the two menu changes, the
  earlier versions' tests on the build between them; the slow player, the
  flow tests, the tests of *Land* and *Rounds*, the Classic and the mod's
  own lands and the three that were run again are on the final one.
  Nothing was run on a phone.

  *What was run for version 16*, all on Linux.  First the unmended game
  with the array check: the cavern test reports the phone's crash (one
  kind of finding, 10,176 times in the round); with the roof mended,
  none in that round nor in nine more at full detail - a game won, a
  game by the short road, version 15's things in both games, two of its
  twists, the settings, the cavern upright: 7,134,878 draw calls looked
  at.  (The settings walk did not get to its script's end: with full
  detail chosen before it the page has a red bar that the test was not
  written for.)  Then version 16 as it is: its own tests on the plain
  build - the cavern on its side and upright, the four tank sizes (and
  *Giant* upright), winners two and three at a time both ways up, the
  chooser - and seven of them on the checking build (address sanitizer,
  undefined-behaviour checks, the C++ library's debug mode, the array
  check): nothing but the four old places in the game's own code.  Two
  phones on one machine with tanks twice the size, two runs: 64 and 75
  lines the same on both, line for line, and the same sizes measured on
  both.  The tests of the earlier versions: the 56, version 14's five
  and version 15's sixteen.  (In one of the sixteen a twister set the
  player's tank down in the shallows this time, and its aim line was not
  there: the last change of *New in version 16*.  Version 14's
  Apocalypse test and one of the cases of the mocked Android had to be
  run a second time, alone: with three queues of tests on two processors
  the first had its round won before its last weapon, the second a frame
  of five seconds where three are allowed for giving up the window.)
  After the last two changes (the note's line about the game, the aim
  line under water) every build was made anew, and on those: the cavern,
  *Giant* and *Normal* tanks, the winners upright, the tank under water,
  version 14's five and the two phones on the plain build; on the
  checking build the cavern, *Giant* tanks, a game won, version 15's
  things in both games and a twister; and two games played by script
  with tanks twice the size, a quarter of an hour each (the second, with
  the machine to itself, a whole game of three rounds: 125 shots, 44
  hits, two winners over the table at once) - not a line of the address
  sanitizer, none of the array check (9,737,714 draw calls looked at on
  these builds), and of the other checks only the four old places.  With
  the APK on the mocked Android: first start, lifecycle, turning, the
  orientation setting, the keyboard, frame pacing, an update over
  version 15's data, Bluetooth between two mocked phones, three of the
  cases of `tests/tools/mocknet15.sh` (`wfd`, `lan`, `plainhost`), and
  the reporter's cases (39 checks; two are new - the other registers,
  the memory round the address).  (The APK itself: zip, both signatures,
  the signer the same as version 15's, its files the tree's; its
  resource table is version 15's byte for byte and its manifest differs
  from that one's in two bytes, the version's.)
  *Not run again for version 16*: the looks tests that fire every weapon
  of both games once, the build with the phone's compiler and
  optimisation, and the watch on memory over many games.  Nothing was
  run on a phone.

  *What was run for version 15*, all on Linux.  The tunnel's own test
  (`tests/tunnel_test.c`: six cases, four runs, one of them under the
  address sanitizer and the undefined-behaviour checks; in each run 300
  MB each way while the Wi-Fi way was cut 92 to 99 times).  Version 15's
  tests on the plain build - sixteen runs, the new things in the classic
  game and in Apocalypse, the gear, the eight twists, the clock - and
  seven of them on the checking build (address sanitizer,
  undefined-behaviour checks, the C++ library's debug mode), which found
  nothing but the four old lines of the game's own code.  Two phones on
  one machine firing ten of the new things: with the last build 75
  lines the same on both (69 in a run before it, and 39 in a round of
  glass tanks - which is how the cloud's 112 a turn was found).  The look-around test three times in landscape and three
  times in portrait on lands as they came, and once with every tap made
  to miss the land.  The tests of the earlier versions, 56 of them (the
  practice test's script was changed: the list of weapons is longer),
  and version 14's own five.  Games played by script with
  the checking build (`tests/tools/gen_monkey.py ... v15`), a quarter
  of an hour each: one with the new things on sale against three
  computer players that fire back (two games, six rounds), one in
  which the player wins round after round against five (eleven
  rounds, the winner's tank over the table ten times) - not a line
  of the address sanitizer, and of the other checks only the four
  old ones.  With the
  APK on the mocked Android: first start, lifecycle, turning, the
  orientation setting, the keyboard, frame pacing, an update over
  version 14's data, Bluetooth between two mocked phones as in version
  14, and the cases of `tests/tools/mocknet15.sh`.  (The APK itself: zip,
  both signatures, the signer the same as version 14's, its files the
  tree's; its resource table is version 14's byte for byte and its
  manifest differs from that one's in two bytes, the version's.)
  *Not run again for version 15*: the looks tests that fire every weapon
  of both games once (their lists were written anew - 61 weapons of the
  classic game in three tests, 89 of Apocalypse in five - but only the
  new things and the six from Apocalypse were fired: `headless_items15_a`
  and `_b`, `headless_classic_apoc6`, `headless_apoc_items15`), the build
  with the phone's compiler and optimisation, the reporter's cases
  (nothing of it was touched), and the watch on memory over many games.
* `tools/check_dex.py` - checks the helper DEX the way a loader does
  (header, checksums, map, sorted ids, class data, code).
* `tests/gl4es_shadow_test.c` - renders a shadow map through gl4es and
  checks the depth compare results.
