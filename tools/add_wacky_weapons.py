#!/usr/bin/env python3
# Adds the phone game's own things to the games' accessories.xml:
#
#   classic game (globalmods/none)  Repair Kit, Skipper, Popcorn, Lucky Dip
#                                   and the meteor of the twist "meteor shower"
#   Apocalypse mod (globalmods/apoc) the twist's meteor only
#
# They go to the end of the file, so every accessory that was there keeps
# its number.  Works on bytes: each file keeps its line endings (the mod's
# are CRLF).  Also writes the four new 16x16 icons of the shop.
#
# Two things of the classic game's own are changed: the arms levels of the
# Leap Frog (7) and the Heavy Roller (8) are 5 now.  With the phone's rules
# the shop opens round by round and a hit takes a part of a tank's life -
# but these two set all their parts off on a tank they hit square on, and
# even with the later parts of a shot counting for less (HouseRules.cpp)
# that comes to about a whole tank: 84 and 97, and the drop into the crater.
# Nothing else of a game's first round does that.  They now come a round
# later, with the Sandhogs and the napalm.  Games with the original rules
# sell everything from the start and do not notice.
# Usage: add_wacky_weapons.py <globalmods dir>
import struct, sys

base = sys.argv[1]
MARK = b'Scorched3D for Android: the phone game'

METEOR = """
<!-- Scorched3D for Android: the phone game's "meteor shower" twist fires
     this at random through a round (common/HouseRules.cpp).  Unlike the
     land's own Meteor it hurts, digs and goes for the tanks - with a poor
     aim.  Nobody can buy it. -->
	<accessory>
		<name>Twist Meteor</name>
		<armslevel>10</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type="WeaponCenterPosition">
			<height>150</height>
			<nextaction type="WeaponScatterPosition">
				<landheight>false</landheight>
				<landonly>false</landonly>
				<scatterpercentage>80</scatterpercentage>
				<aimedweapon type="WeaponScatterDirection">
					<direction><A>0</A><B>0</B><C>-1</C></direction>
					<directionoffset><A>0</A><B>0</B><C>0</C></directionoffset>
					<aimedweapon type='WeaponAimedOver'>
						<nowarheads>4</nowarheads>
						<percentagemiss>50</percentagemiss>
						<maxaimdistance>260</maxaimdistance>
						<inaccuracy>9</inaccuracy>
						<aimedweapon type='WeaponProjectile'>
							<projectilemodel type='ase'>
								<mesh>data/accessories/roller.ase</mesh>
								<skin>data/accessories/magma.bmp</skin>
							</projectilemodel>
							<collisionaction type='WeaponExplosion'>
								<hurtamount>1.0</hurtamount>
								<deform>down</deform>
								<size>6</size>
								<explosionsound>explosions/medium.wav</explosionsound>
								<explosiontexture>exp04</explosiontexture>
							</collisionaction>
						</aimedweapon>
					</aimedweapon>
				</aimedweapon>
			</nextaction>
		</accessoryaction>
	</accessory>
"""

def hop(size, inner):
    # a bang, and (unless it is the last) a hop on to the next
    bang = """<subweapon1 type='WeaponExplosion'>
	<hurtamount>1.0</hurtamount>
	<deform>down</deform>
	<size>%s</size>
	<explosiontexture>exp01</explosiontexture>
	<explosionsound>explosions/small.wav</explosionsound>
</subweapon1>""" % size
    if not inner:
        return """<collisionaction type='WeaponExplosion'>
	<hurtamount>1.0</hurtamount>
	<deform>down</deform>
	<size>%s</size>
	<explosiontexture>exp01</explosiontexture>
	<explosionsound>explosions/small.wav</explosionsound>
</collisionaction>""" % size
    # The hop: the game's own leap frog starts its next part where the last
    # one hit and with what speed was left - on a tank that is inside the
    # tank, so every part goes off there at once (the Leap Frog's three do),
    # and five would kill anything.  This one always hops the same: up at 45
    # degrees the way it was going (WeaponRedirect), at one speed
    # (WeaponVelocity), starting three units along (WeaponTranslate) - clear
    # of the tank it hit - and untouched by the wind, which would turn so
    # slow a thing a third of the way round at every hop.  The bangs come
    # down in a straight row, about seven units apart on flat ground: with
    # their size of four, whatever stands in the row takes about one bang.
    return """<collisionaction type='WeaponMulti'>
%s
<subweapon2 type='WeaponLeapFrog'>
	<bounce>1.0</bounce>
	<collisionaction type='WeaponRedirect'>
		<hredirect>0</hredirect>
		<habs>false</habs>
		<vredirect>45</vredirect>
		<vabs>true</vabs>
		<nextaction type='WeaponVelocity'>
			<velocitychange>%s</velocitychange>
			<abs>true</abs>
			<aimedweapon type='WeaponTranslate'>
				<translatedist>3</translatedist>
				<nextaction type='WeaponProjectile'>
					<projectilemodel type='MilkShape'>data/accessories/bouncingbetty/bouncingbetty.txt</projectilemodel>
					<projectilescale>0.7</projectilescale>
					<windfactor>0</windfactor>
%s
				</nextaction>
			</aimedweapon>
		</nextaction>
	</collisionaction>
</subweapon2>
</collisionaction>""" % (bang, HOP_SPEED, indent(inner, 3))

def indent(text, tabs):
    return '\n'.join(('\t' * tabs + line) if line else line for line in text.split('\n'))

HOP_SPEED = '0.14'
skips = None
for size in ('4', '4', '4', '4', '4'):
    skips = hop(size, skips)

CLASSIC = """
<!-- Scorched3D for Android: the phone game's own additions to the classic
     shop.  With the phone's rules a hit no longer kills by itself, so there
     is something to mend a tank with, and three weapons for the fun of it.
     All of them are made of the game's own building blocks. -->
	<accessory>
		<name>Repair Kit</name>
		<armslevel>9</armslevel>
		<description>Mends your tank instead of firing:
gives back 50 life.</description>
		<icon>repair.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>5000</cost>
		<activationsound>battery/battery.wav</activationsound>
		<accessoryaction type='WeaponGiveLife'>
			<life>50</life>
			<exceedmax>false</exceedmax>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Skipper</name>
		<armslevel>8</armslevel>
		<description>A projectile that skips along the
ground like a flat stone on water:
five hops in a row, a small explosion
at each.</description>
		<icon>skipper.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>5000</cost>
		<activationsound>shoot/medium.wav</activationsound>
		<model type='MilkShape'>data/accessories/bouncingbetty/bouncingbetty.txt</model>
		<modelscale>0.8</modelscale>
		<accessoryaction type='WeaponProjectile'>
			<projectilemodel type='MilkShape'>data/accessories/bouncingbetty/bouncingbetty.txt</projectilemodel>
			<projectilescale>0.8</projectilescale>
SKIPS
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Popcorn</name>
		<armslevel>7</armslevel>
		<description>A projectile that pops where it lands:
ten small bombs hop out of it, one
after the other, and land all round.</description>
		<icon>popcorn.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>6000</cost>
		<activationsound>shoot/medium.wav</activationsound>
		<model type='MilkShape'>data/accessories/bomb/bomb.txt</model>
		<accessoryaction type='WeaponProjectile'>
			<projectilemodel type='MilkShape'>data/accessories/bomb/bomb.txt</projectilemodel>
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<hurtamount>1.0</hurtamount>
					<deform>down</deform>
					<size>3</size>
					<explosiontexture>exp02</explosiontexture>
					<explosionsound>explosions/small.wav</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponRepeat'>
					<repeat>10</repeat>
					<delay>0.25</delay>
					<repeatweapon type='WeaponScatterDirection'>
						<direction><A>0</A><B>0</B><C>20</C></direction>
						<directionoffset><A>9</A><B>9</B><C>6</C></directionoffset>
						<aimedweapon type='WeaponProjectile'>
							<projectilemodel type='MilkShape'>data/accessories/bomb/bomb.txt</projectilemodel>
							<projectilescale>0.5</projectilescale>
							<shieldhurtfactor>0.5</shieldhurtfactor>
							<collisionaction type='WeaponExplosion'>
								<hurtamount>0.7</hurtamount>
								<multicolor></multicolor>
								<deform>down</deform>
								<size>3</size>
								<explosiontexture>exp02</explosiontexture>
								<explosionsound>explosions/small.wav</explosionsound>
							</collisionaction>
						</aimedweapon>
					</repeatweapon>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Lucky Dip</name>
		<armslevel>9</armslevel>
		<description>Nobody knows what is inside until it
lands: a dud, a mound of dirt, a river
of fire, an ordinary bang - or a nuke.</description>
		<icon>luckydip.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>5000</cost>
		<activationsound>shoot/small.wav</activationsound>
		<model type='MilkShape'>data/accessories/bomb/bomb.txt</model>
		<accessoryaction type='WeaponProjectile'>
			<projectilemodel type='MilkShape'>data/accessories/bomb/bomb.txt</projectilemodel>
			<collisionaction type='WeaponRandomChoice'>
				<weaponchoice1>
					<weight>5</weight>
					<weapon type='WeaponExplosion'>
						<hurtamount>1.0</hurtamount>
						<deform>down</deform>
						<size>6</size>
						<explosiontexture>exp00</explosiontexture>
						<explosionsound>explosions/medium.wav</explosionsound>
					</weapon>
				</weaponchoice1>
				<weaponchoice2>
					<weight>3</weight>
					<weapon type='WeaponExplosion'>
						<hurtamount>1.0</hurtamount>
						<deform>down</deform>
						<size>11</size>
						<explosiontexture>exp00</explosiontexture>
						<explosionsound>explosions/large.wav</explosionsound>
					</weapon>
				</weaponchoice2>
				<weaponchoice3>
					<weight>1</weight>
					<weapon type='WeaponExplosion'>
						<hurtamount>1.0</hurtamount>
						<deform>down</deform>
						<size>18</size>
						<explosiontexture>exp00</explosiontexture>
						<explosionsound>explosions/xlarge.wav</explosionsound>
						<explosionshake>1.0</explosionshake>
					</weapon>
				</weaponchoice3>
				<weaponchoice4>
					<weight>3</weight>
					<weapon type='WeaponExplosion'>
						<deform>up</deform>
						<hurtamount>0.0</hurtamount>
						<nocreatedebris></nocreatedebris>
						<size>10</size>
						<explosiontexture>exp03</explosiontexture>
						<explosionsound>explosions/gloop.wav</explosionsound>
						<explodeunderground>false</explodeunderground>
					</weapon>
				</weaponchoice4>
				<weaponchoice5>
					<weight>3</weight>
					<weapon type='WeaponNapalm'>
						<napalmtime>4.0</napalmtime>
						<napalmheight>0.2</napalmheight>
						<steptime>0.05</steptime>
						<hurtsteptime>1.0</hurtsteptime>
						<hurtpersecond>1.0</hurtpersecond>
						<numberstreams>1</numberstreams>
						<effectradius>5</effectradius>
						<napalmtexture>flames</napalmtexture>
						<napalmsound>explosions/napalm.wav</napalmsound>
						<allowunderwater>false</allowunderwater>
					</weapon>
				</weaponchoice5>
				<weaponchoice6>
					<weight>3</weight>
					<weapon type='WeaponExplosion'>
						<hurtamount>0.0</hurtamount>
						<deform>none</deform>
						<size>1</size>
						<nocreatedebris></nocreatedebris>
						<explosiontexture>exp03</explosiontexture>
						<explosionsound>explosions/gloop.wav</explosionsound>
					</weapon>
				</weaponchoice6>
			</collisionaction>
		</accessoryaction>
	</accessory>
""".replace('SKIPS', indent(skips, 3))

def add(path, text):
    data = open(path, 'rb').read()
    if MARK in data:
        print('already there:', path)
        return
    crlf = b'\r\n' in data
    end = data.rfind(b'</accessories>')
    assert end > 0, path
    new = text.encode('latin-1')
    if crlf:
        new = new.replace(b'\n', b'\r\n')
    open(path, 'wb').write(data[:end] + new.lstrip(b'\r\n') + data[end:])
    print('added to', path)

def arms_level(path, name, old, new):
    data = open(path, 'rb').read()
    at = data.find(b'<name>' + name + b'</name>')
    assert at > 0, name
    end = data.find(b'</accessory>', at)
    a = b'<armslevel>' + old + b'</armslevel>'
    b = b'<armslevel>' + new + b'</armslevel>'
    block = data[at:end]
    if b in block:
        print('already', new.decode(), ':', name.decode())
        return
    assert block.count(a) == 1, name
    open(path, 'wb').write(data[:at] + block.replace(a, b) + data[end:])
    print(name.decode(), 'arms level', old.decode(), '->', new.decode())

add(base + '/none/data/accessories.xml', CLASSIC + METEOR)
add(base + '/apoc/data/accessories.xml', METEOR)
arms_level(base + '/none/data/accessories.xml', b'Leap Frog', b'7', b'5')
arms_level(base + '/none/data/accessories.xml', b'Heavy Roller', b'8', b'5')

# ---------------------------------------------------------------------------
# the shop's icons: 16x16, pure black is see-through (as in the game's own)

def bmp(path, rows):
    # rows: 16 strings of 16 characters, a palette letter each
    palette = {
        '.': (0, 0, 0),        # nothing
        'k': (8, 8, 8),        # ink
        'w': (236, 236, 236),
        'g': (150, 150, 150),
        'r': (232, 28, 28),
        'y': (255, 214, 64),
        'o': (255, 140, 30),
        'b': (60, 110, 240),
        'n': (150, 100, 60),
        'p': (240, 60, 190),
    }
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), path
    pixels = b''
    for row in reversed(rows):  # bottom line first
        for ch in row:
            r, g, b = palette[ch]
            pixels += bytes((b, g, r))
    header = b'BM' + struct.pack('<IHHI', 54 + len(pixels), 0, 0, 54)
    info = struct.pack('<IiiHHIIiiII', 40, 16, 16, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    open(path, 'wb').write(header + info + pixels)

icons = base + '/none/data/textures/wicons/'
bmp(icons + 'repair.bmp', [
    "................",
    "................",
    "..gggggggggggg..",
    "..gwwwwwwwwwwg..",
    "..gwwwwrrwwwwg..",
    "..gwwwwrrwwwwg..",
    "..gwwwwrrwwwwg..",
    "..gwrrrrrrrrwg..",
    "..gwrrrrrrrrwg..",
    "..gwwwwrrwwwwg..",
    "..gwwwwrrwwwwg..",
    "..gwwwwrrwwwwg..",
    "..gwwwwwwwwwwg..",
    "..gggggggggggg..",
    "................",
    "................"])
bmp(icons + 'skipper.bmp', [
    "................",
    "................",
    "................",
    "...kk...........",
    "..k..k..........",
    ".k....k...kk....",
    ".k....k..k..k...",
    "k......k.k..k.k.",
    "k......kk....kkk",
    "k......kk....k.k",
    "r......r.....r.r",
    "rr....rrr...rrrr",
    "r......r.....r.r",
    "................",
    "................",
    "................"])
bmp(icons + 'popcorn.bmp', [
    "................",
    "......y.....y...",
    "..y..........o..",
    ".....yy..y......",
    "....ywwy....y...",
    ".y..ywwwy.......",
    "...yywwwyy...y..",
    "..ywwwywwwy.....",
    "..ywwwwwwwy..o..",
    "...ywwwwwy......",
    "....rwrwr.......",
    "....rwrwr.......",
    "....rwrwr.......",
    "....rwrwr.......",
    ".....rrr........",
    "................"])
bmp(icons + 'luckydip.bmp', [
    "................",
    "....pp....pp....",
    "...p..p..p..p...",
    "....pp.pp.pp....",
    ".bbbbbbppbbbbbb.",
    ".bbbbbbppbbbbbb.",
    ".pppppppppppppp.",
    ".bbbbbbppbbbbbb.",
    ".bbwwwbppbbbbbb.",
    ".bbbbwbppbbbbbb.",
    ".bbbwwbppbbbbbb.",
    ".bbbwbbppbbbbbb.",
    ".bbbbbbppbbbbbb.",
    ".bbbwbbppbbbbbb.",
    ".bbbbbbppbbbbbb.",
    "................"])
print('icons written')
