# Scorched3D Android Remix

<img src="docs/images/scorched3d-logo.png" alt="Scorched3D title-screen logo" width="480">

An unofficial, native Android remix of Scorched3D 44.3. Aim your turret, set your power, and trade shots across destructible terrain. This edition brings nearby multiplayer, new round rules, and short single-player challenges together with maps, weapons, and tank models from six community modpacks.

[Download the latest Android APK](https://github.com/kinopiowarrior/Scorched3D-Android-Remix/releases/latest) · [Build instructions and version history](PORT-NOTES.md#building)

## Gameplay screenshots

**Lining up a missile on Terraces**

![A tank aims across Terraces with turret angle, barrel elevation and power controls visible](docs/images/aiming.webp)

**Firing the Volcano on Steppes**

![A Volcano projectile leaves a bright trail above the tanks on Steppes](docs/images/volcano-shot.webp)

**A Nuke hits its target**

![A Nuke explodes around a tank, with damage numbers visible inside the blast](docs/images/nuke-impact.webp)

## How it plays

- **Play with Friends** lets one phone host and nearby players join over local Wi-Fi or Bluetooth. A third option uses Bluetooth to set up a Wi-Fi Direct connection and falls back to Bluetooth when needed. The Wi-Fi Direct handoff has been tested on simulated devices.
- **Standard** uses giant tanks and a hoop at the muzzle for aiming by eye. **Easy** uses smaller tanks and draws the shot trajectory. Optional round twists change the rules, including low gravity and meteor showers.
- **Campaign** is an 18-stop tour with one-round challenges and up to three stars per stop. Target practice and custom matches against computer opponents are also available.
- **79 maps and 250 playable tank models.** Browse tanks alphabetically and maps alphabetically within each player-count section. Tap a map to inspect the terrain or a tank to see its rotating model before confirming. All 250 models appear at every graphics detail level. In team games, Cannon belongs to Red and Tiger II to Blue.
- **Music playback style.** Settings defaults to Original, with the desktop game’s fades and track restarts. Choose Reordered for quicker transitions and shot music that carries into the next turn.
- **Android 7.0 or newer, ARM64.** Version 31 is a native C++ build with touch controls and OpenGL ES graphics.

## Original creators and community contributions

**Wendell Hicken** created the original DOS game *Scorched Earth*. **Gavin Camp and the Scorched3D contributors** created its 3D successor. **Hans HiScore** composed the music included with Scorched3D. This remix builds on the [Scorched3D upstream source](https://github.com/bberberov/scorched3d).

| Community project | Contribution to this remix | Attribution |
| --- | --- | --- |
| Apocalypse | 26 landscapes, 12 shop weapons and two round twists | Robert Hand (Bobirov), ShoCkwaVe, Nexus6, Black-Rose, Dracon23, R@p7oR and the contributors in the [original asset credits](credits/apoc-authors.txt) |
| ShockMod | 12 landscapes and four adapted weapons, including the Angry Mole | Michael Carwile (ShockWave) and the [ShockMod contributors](credits/shockmod/authors.txt) |
| Scavenger Hunt | 12 landscapes and the Infiltrator | Paul Vint (cbx550f) and the [original project credits](credits/scavenger/README) |
| Operation: Scorched v0.2 | Two landscapes and the RPG | The Operation: Scorched team. The [supplied project notes](credits/opscorch/readme.txt) do not identify a lead author. |
| Toy Box 4.01 | Nine landscapes, including Alps, Atoll and Maya Pyramid | Brain Damage and the artists in the [original asset credits](credits/toybox/toy%20box%20credits.txt) |
| Panther’s Tank Pack 1.2 | 149 additional playable models, including their custom projectiles where supplied | Panther’s pack credits berem, cambo, cbx, Deathstryker, inductive, Laptops Daddy, ORCACommander from Westwood Studios, Merge Mod Tanks, piratesas, Shockwave and tora. See the [model-by-model credits](credits/panther-models.txt). |

The port uses SDL, SDL_net, gl4es, GLU, OpenAL Soft, FreeType, libpng, libjpeg-turbo, zlib, Ogg Vorbis, Expat and Lua. The burning logo uses the Inter typeface. Original notices, asset credits, and notes on how the maps were adapted are preserved in [credits](credits/).

## Source and licenses

Scorched3D and the port code use the [GNU General Public License](COPYING). Community assets retain their original terms. Apocalypse includes CC BY-SA 3.0 terms, and ShockMod and the included Toy Box landscape assets include CC BY-SA 2.0 terms. Scavenger Hunt and Operation: Scorched supply GPL notices. Panther’s supplied pack lists model credits without specifying a redistribution license.

The Android source changes and added game assets are in `scorched3d-android.patch`. The build instructions apply that patch to the pinned upstream revision. Local builds generate their own signing key.
