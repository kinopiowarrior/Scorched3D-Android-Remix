#!/usr/bin/env python3
# Adds the eleven things of version 14 to the games' accessories.xml:
#
#   weapons  Air Strike, Powder Kegs, Chain Lightning (classic only: the
#            Apocalypse mod has a Chain Lightning of its own)
#   tricks   Sinkhole (classic only: the mod has its Bottomless Pit), Big
#            Shove, Magnet, Swapper, Weather Rocket - they hurt nobody
#   gear     Spotter Drone, Lucky Charm, Insurance - owned, not fired
#
# They are made of the game's building blocks and the phone game's own
# (common/weapons/WeaponPhone.hpp); their models, icons and sounds come from
# tools/make_v14_assets.py.  They go to the end of the file, so every
# accessory that was there keeps its number.  Works on bytes: each file
# keeps its line endings (the mod's are CRLF).
# Usage: add_v14_items.py <globalmods dir>
import sys

base = sys.argv[1]
MARK = b'Scorched3D for Android 14'

def model(name, tag='model', scale=None, tabs=2):
    t = '\t' * tabs
    s = "%s<%s type='MilkShape'>data/accessories/phone/%s/%s.txt</%s>" % (t, tag, name.split('/')[0], name.split('/')[-1], tag)
    return s

def colour(tag, r, g, b):
    return '<%s><A>%s</A><B>%s</B><C>%s</C></%s>' % (tag, r, g, b, tag)

def trail(c1, c2, e1, e2, flame_life='0.6', start='0.6', end='1.6', smoke=True):
    lines = [colour('flamestartcolor1', *c1), colour('flamestartcolor2', *c2),
             colour('flameendcolor1', *e1), colour('flameendcolor2', *e2),
             '<flamelife>%s</flamelife>' % flame_life,
             '<flamestartsize>%s</flamestartsize>' % start, '<flameendsize>%s</flameendsize>' % end]
    if not smoke: lines.append('<nocreatesmoke/>')
    return '\n'.join('\t\t\t' + l for l in lines)

def sinkhole_steps(depth):
    # a blast that digs, then the same again three units further down
    dig = """<subweapon1 type='WeaponExplosion'>
	<nocreatedebris/>
	<deform>down</deform>
	<hurtamount>0</hurtamount>
	<size>4</size>
	<explosiontexture>exp03</explosiontexture>
	<explosionsound>none</explosionsound>
	<nocameratrack>true</nocameratrack>
</subweapon1>"""
    if depth == 0:
        return "<nextaction type='WeaponMulti'>\n%s\n</nextaction>" % dig
    inner = sinkhole_steps(depth - 1)
    return """<nextaction type='WeaponMulti'>
%s
<subweapon2 type='WeaponDelay'>
	<delay>0.15</delay>
	<delayedweapon type='WeaponTranslate'>
		<translatedist>3</translatedist>
%s
	</delayedweapon>
</subweapon2>
</nextaction>""" % (dig, indent(inner, 2))

def indent(text, tabs):
    return '\n'.join(('\t' * tabs + line) if line else line for line in text.split('\n'))

def items(mod):
    apoc = mod == 'apoc'
    cost = (lambda classic, mod_price: mod_price if apoc else classic)
    out = ["""
<!-- Scorched3D for Android 14: eleven more things for the phone game's
     shop - weapons, tricks that hurt nobody, and gear that works by being
     owned.  See tools/add_v14_items.py and common/weapons/WeaponPhone.hpp. -->"""]

    out.append("""	<accessory>
		<name>Air Strike</name>
		<armslevel>5</armslevel>
		<description>Fires a marker. A bomber comes over
the way the shot went and lets six
bombs go in a row along it.</description>
		<icon>airstrike.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/flare.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>0.9</projectilescale>
%s
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>2</size>
					<nocreatedebris/>
					<explosiontexture>exp01</explosiontexture>
					<explosionsound>explosions/small.wav</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponAirStrike'>
					<bombs>6</bombs>
					<spacing>6</spacing>
					<height>38</height>
					<speed>75</speed>
					<planescale>7</planescale>
%s
					<sound>misc/f16_1.wav</sound>
					<aimedweapon type='WeaponProjectile'>
%s
						<projectilescale>1.3</projectilescale>
						<windfactor>0</windfactor>
						<nocreateflame/>
						<enginesound>none</enginesound>
						<collisionaction type='WeaponExplosion'>
							<hurtamount>1.0</hurtamount>
							<deform>down</deform>
							<size>5</size>
							<explosiontexture>exp00</explosiontexture>
							<explosionsound>explosions/medium.wav</explosionsound>
						</collisionaction>
					</aimedweapon>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(9000, 6000), model('marker'), model('marker', 'projectilemodel', tabs=3),
        trail((1.0, 0.1, 0.1), (1.0, 0.3, 0.2), (1.0, 0.2, 0.2), (0.6, 0.0, 0.0), '1.2', '0.8', '2.4'),
        model('bomber', 'planemodel', tabs=5), model('airbomb', 'projectilemodel', tabs=6)))

    out.append("""	<accessory>
		<name>Powder Keg Blast</name>
		<armslevel>7</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponExplosion'>
			<hurtamount>1.0</hurtamount>
			<deform>down</deform>
			<size>7</size>
			<explosiontexture>exp05</explosiontexture>
			<explosionsound>explosions/large.wav</explosionsound>
			<explosionshake>0.4</explosionshake>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Powder Kegs</name>
		<armslevel>7</armslevel>
		<description>Sets down three kegs of powder where
it lands. They sit there until
something sets them off - then each
goes up like a small nuke.</description>
		<icon>kegs.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.3</projectilescale>
			<nocreateflame/>
			<collisionaction type='WeaponRepeat'>
				<repeat>3</repeat>
				<delay>0.1</delay>
				<repeatweapon type='WeaponScatterPosition'>
					<landheight>true</landheight>
					<landonly>false</landonly>
					<scatterpercentage>4</scatterpercentage>
					<aimedweapon type='WeaponAddTarget'>
						<name>Powder Keg</name>
						<modelscale>0.11</modelscale>
%s
						<life>10</life>
						<shield>none</shield>
						<parachute>none</parachute>
						<removeaction>Powder Keg Blast</removeaction>
						<driveovertodestroy>false</driveovertodestroy>
					</aimedweapon>
				</repeatweapon>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(4000, 3000), model('keg'), model('keg', 'projectilemodel', tabs=3), model('keg', tabs=6)))

    if not apoc:
        out.append("""	<accessory>
		<name>Chain Lightning</name>
		<armslevel>4</armslevel>
		<description>Lightning that jumps: from where it
lands to the nearest tank, on to the
next and the next, weaker every time.
It leaves you alone.</description>
		<icon>chain.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>9000</cost>
		<activationsound>shoot/laser.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.2</projectilescale>
			<spinspeed>1.5</spinspeed>
%s
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>2</size>
					<nocreatedebris/>
					<explosiontexture>exp04</explosiontexture>
					<explosionsound>none</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponChain'>
					<radius>30</radius>
					<jumpradius>70</jumpradius>
					<jumps>4</jumps>
					<damage>110</damage>
					<falloff>0.7</falloff>
					<sound>misc/zap.wav</sound>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (model('orb'), model('orb', 'projectilemodel', tabs=3),
            trail((0.6, 0.8, 1.0), (1.0, 1.0, 1.0), (0.2, 0.4, 1.0), (0.4, 0.6, 1.0), '0.5', '0.7', '0.2', False)))

        out.append("""	<accessory>
		<name>Sinkhole</name>
		<armslevel>8</armslevel>
		<description>The ground gives way where it lands:
a narrow shaft, deep enough to trap
the tank that stood there. It hurts
nobody - the fall does.</description>
		<icon>sinkhole.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>3000</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<spinspeed>3</spinspeed>
			<nocreateflame/>
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponSound'>
					<sound>data/wav/misc/drill.wav</sound>
				</subweapon1>
				<subweapon2 type='WeaponRedirect'>
					<habs>true</habs>
					<vabs>true</vabs>
					<hredirect>0</hredirect>
					<vredirect>180</vredirect>
%s
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (model('drill'), model('drill', 'projectilemodel', tabs=3), indent(sinkhole_steps(4), 5)))

    out.append("""	<accessory>
		<name>Big Shove</name>
		<armslevel>8</armslevel>
		<description>A boxing glove. Every tank near where
it lands is shoved away from there -
the nearer the further. Over an edge,
if there is one.</description>
		<icon>shove.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.4</projectilescale>
			<nocreateflame/>
			<collisionaction type='WeaponShove'>
				<radius>28</radius>
				<distance>22</distance>
				<sound>misc/shove.wav</sound>
			</collisionaction>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Magnet</name>
		<armslevel>8</armslevel>
		<description>Pulls every tank within reach to
where it lands. Bring them together,
then send them something big.</description>
		<icon>magnet.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.4</projectilescale>
			<nocreateflame/>
			<collisionaction type='WeaponShove'>
				<radius>40</radius>
				<distance>-30</distance>
				<sound>misc/magnet.wav</sound>
			</collisionaction>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Swapper</name>
		<armslevel>8</armslevel>
		<description>You change places with the tank
nearest to where it lands. Out of a
hole - and somebody else into it.</description>
		<icon>swapper.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/small.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.2</projectilescale>
			<spinspeed>2</spinspeed>
%s
			<collisionaction type='WeaponSwap'>
				<radius>18</radius>
				<sound>misc/teleport.wav</sound>
			</collisionaction>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Weather Rocket</name>
		<armslevel>9</armslevel>
		<description>Bursts at the top of its flight and
turns the weather: a windy round
becomes calm, a calm one windy.</description>
		<icon>weather.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/launch.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.3</projectilescale>
			<apexcollision/>
			<apexnodud/>
%s
			<collisionaction type='WeaponWeather'>
				<windsound>misc/thunder.wav</windsound>
				<calmsound>misc/calm.wav</calmsound>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(4000, 2000), model('glove'), model('glove', 'projectilemodel', tabs=3),
        cost(4000, 2000), model('magnet'), model('magnet', 'projectilemodel', tabs=3),
        cost(5000, 3000), model('swap'), model('swap', 'projectilemodel', tabs=3),
        trail((0.8, 0.4, 1.0), (0.3, 0.9, 1.0), (0.8, 0.4, 1.0), (0.3, 0.9, 1.0), '0.6', '0.5', '0.1', False),
        cost(2500, 1500), model('weather'), model('weather', 'projectilemodel', tabs=3),
        trail((1.0, 1.0, 1.0), (0.8, 0.9, 1.0), (0.9, 0.9, 1.0), (0.7, 0.8, 1.0), '1.4', '0.8', '2.6')))

    out.append("""	<accessory>
		<name>Spotter Drone</name>
		<armslevel>8</armslevel>
		<description>A little drone that hovers over your
tank and sees where shots will land:
your aim line shows the whole flight.
It stays for the whole game.</description>
		<icon>drone.bmp</icon>
		<bundlesize>1</bundlesize>
		<cost>%d</cost>
		<maximumnumber>1</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>drone</gear>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Lucky Charm</name>
		<armslevel>8</armslevel>
		<description>The hit that would destroy your tank
leaves it with one point of life
instead. Works once, then it is gone.</description>
		<icon>charm.bmp</icon>
		<bundlesize>1</bundlesize>
		<cost>%d</cost>
		<maximumnumber>1</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>charm</gear>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Insurance</name>
		<armslevel>8</armslevel>
		<description>Pays $%d if your tank is destroyed
this round. A policy that is not
needed is gone when the round is over.</description>
		<icon>insurance.bmp</icon>
		<bundlesize>1</bundlesize>
		<cost>%d</cost>
		<maximumnumber>1</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>insurance</gear>
			<payout>%d</payout>
		</accessoryaction>
	</accessory>
""" % (cost(6000, 4000), cost(8000, 5000), cost(12000, 8000), cost(3000, 2000), cost(12000, 8000)))
    return '\n'.join(out)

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

add(base + '/none/data/accessories.xml', items('none'))
add(base + '/apoc/data/accessories.xml', items('apoc'))
