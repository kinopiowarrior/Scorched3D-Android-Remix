#!/usr/bin/env python3
# gen_monkey.py <out.txt> <skill> <computer players> <money> <seed> [weak] [v14]
#   A game played the way a person with money plays it, for the soak runs (address sanitizer and the like): in
#   every shop a dozen things are asked for by name - whatever of them the shop has and the money buys -, and in
#   every turn another of the weapons is chosen, aimed where the guide can aim it, and fired.  With "weak" the
#   computer players are down to a sliver every turn, so the player wins round after round and game after game
#   (and has ever more money and things); without it the computer players have their say.  The waits are for
#   "YourMove" (a turn, the scores or a shop), and each block does what fits.  With "v14" the things that are new
#   in version 14 are asked for first in every shop and fired two turns in three (run it with
#   S3D_TEST_OFFER="Air Strike,Powder Kegs,..." - five names fit the shop's page without scrolling).  "v15":
#   the same with version 15's thirteen things and the six weapons the game has had from the Apocalypse mod
#   since then.  (Up to version 23 of the port there was an "apoc" too, for the mod's own game.)
import random, re, sys, os
out, skill, players, money, seed = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
weak = "weak" in sys.argv[6:]
v14 = "v14" in sys.argv[6:]
NEW = ["Air Strike", "Powder Kegs", "Chain Lightning", "Sinkhole", "Big Shove", "Magnet", "Swapper", "Weather Rocket",
       "Spotter Drone", "Lucky Charm", "Insurance"]
NEW_FIRED = NEW[:8]
if "v15" in sys.argv[6:]:
    v14 = True
    NEW = ["Time Bomb", "Wind-up Mouse", "Snowball", "Bowling Ball", "Fireworks", "Thunder Cloud", "Tornado",
           "Freeze Bomb", "Pillar", "Supply Flare", "Bounty", "Shotgun", "EMP Grenade", "Wall Of Dirt", "Hornet Nest",
           "Volcano", "Sat. Strike", "Anchor", "Repair Bot"]
    NEW_FIRED = NEW[:17]
rnd = random.Random(seed)
here = os.path.dirname(os.path.abspath(__file__))
data = os.path.join(here, "..", "..", "game", "data", "globalmods", "none", "data", "accessories.xml")
text = open(data, encoding="latin-1").read()
things = []
for part in re.split(r"(?=<accessory>)", text):
    name = re.search(r"<accessory>\s*<name>([^<]*)</name>", part)
    cost = re.search(r"<cost>([^<]*)</cost>", part)
    # (what has a price and can be owned: the six that only go off where a tank is destroyed in a round of
    # "Reactive deaths" have their mod's prices and maximumnumber 0)
    if name and cost and cost.group(1).strip() not in ("0", "") and "<maximumnumber>0</maximumnumber>" not in part:
        things.append(name.group(1))
weapons = [t for t in things if not re.search(r"Shield|Parachute|Battery|Fuel|Mag|Defense|Repair", t)]
lines = ["# (written by tools/gen_monkey.py %s)" % " ".join(sys.argv[2:]),
         "60 waita Play", "+5 tapa Play", "+20 waita Start game",          "+5 tapa Their skill:%s" % skill, "+5 tapa Computer players:%s" % players, "+5 tapa Money:%s" % money,
         "+10 shot setup", "+5 tapa Start game", "+30 waita BuyFirst"]
for block in range(46):
    lines.append("+10 waita YourMove")
    if v14:
        for name in rnd.sample(NEW, 6):
            lines.append("+3 trya buy:%s" % name)
    for name in rnd.sample(things, min(12, len(things))):
        lines.append("+3 trya buy:%s" % name)
    lines += ["+3 trya BuyFirst", "+5 trya Play", "+5 trya Next round", "+5 trya Play again"]
    if weak:
        lines.append("+10 option TestWeak 1")
    lines.append("+5 option TestWeapon %s" % rnd.choice(weapons))
    if v14 and block % 3 != 2:
        # (when the tank has none of it the option does nothing, and the weapon above is fired)
        lines.append("+2 option TestWeapon %s" % rnd.choice(NEW_FIRED))
    lines.append("+5 option TestAim 1")
    if block % 5 == 2:
        lines += ["+5 trya Weapon", "+10 shot weapons_%d" % block, "+5 trya Close"]
    if block % 7 == 3:
        lines += ["+5 trya MENU", "+10 shot menu_%d" % block, "+5 trya Resume"]
    lines += ["+5 trya FIRE", "+5 trya VIEW" if block % 4 == 1 else "+1 trya ZoomIn"]
    if block % 6 == 0:
        lines.append("+20 shot block_%d" % block)
lines += ["+10 waita YourMove", "+30 shot end", "+10 quit"]
open(out, "w").write("\n".join(lines) + "\n")
