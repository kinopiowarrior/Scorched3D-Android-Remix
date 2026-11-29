#!/usr/bin/env python3
# Adds the six weapons of version 23 that come from three old Scorched3D mods
# to both games' accessories.xml:
#
#   RPG           after Operation: Scorched's (GNU General Public License)
#   Roller MIRV   after ShockMod's, Copyright 2004 Michael Carwile
#   Roller Pit    ("ShockWave") and the authors named in the mod's own
#   Angry Mole    list - Creative Commons Attribution-ShareAlike 2.0
#   Inferno Cage
#   Infiltrator   after Scavenger Hunt's, (c) 2006 Paul Vint ("cbx550f")
#                 (GNU General Public License)
#
# - the six of those mods' shops that do something nothing in this game's
# did (the mods are the three the classic game's twenty-nine extra lands
# come from: data/modlands/README.txt).  What each does is the mod's idea;
# how it is built is written anew here, of this engine's blocks and for
# this game's rules (tanks of 150 life, damage by the size of a blast, a
# shot never takes a whole tank): the mods were made for Scorched3D 40 and
# 41, whose files this engine does not read, and for other money.  One
# block is new for it - WeaponSentry, the figure that fires
# (common/weapons/WeaponPhone.hpp).  data/mod-weapons.txt says for each
# what is the mod's and what was changed.
#
# Their models, icons and the one new sound come from
# tools/make_v23_assets.py.  They go to the end of the file, so every
# accessory that was there keeps its number.  Works on bytes: each file
# keeps its line endings (the mod's are CRLF).  Run again after a change to
# it, it writes the six again in place.
# Usage: add_v23_items.py <globalmods dir>
import sys

base = sys.argv[1]
MARK = b'Scorched3D for Android 23: six weapons after three old mods'

def colour(tag, r, g, b):
    return '<%s><A>%s</A><B>%s</B><C>%s</C></%s>' % (tag, r, g, b, tag)

def indent(text, tabs):
    return '\n'.join(('\t' * tabs + line) if line else line for line in text.split('\n'))

def trail(c1, c2, e1, e2, life='0.6', start='0.6', end='1.6', tabs=3):
    lines = [colour('flamestartcolor1', *c1), colour('flamestartcolor2', *c2),
             colour('flameendcolor1', *e1), colour('flameendcolor2', *e2),
             '<flamelife>%s</flamelife>' % life,
             '<flamestartsize>%s</flamestartsize>' % start, '<flameendsize>%s</flameendsize>' % end]
    return '\n'.join('\t' * tabs + l for l in lines)

FIRE = ((1, 0.45, 0), (1, 0.25, 0), (1, 0.9, 0.2), (1, 0.7, 0.1))

ROLLER = "type='MilkShape'>data/accessories/roller/roller.txt<"
MAGMA = "type='ase'><mesh>data/accessories/roller.ase</mesh><skin>data/accessories/magma.bmp</skin><"

def rollers(tag, number, time, size, sound, texture='exp00', scale=None, tabs=0):
    # so many rolling bombs: each goes off against the first tank it meets, or when its time is up
    lines = ["<%s type='WeaponRoller'>" % tag,
             '\t<numberrollers>%d</numberrollers>' % number,
             '\t<time>%s</time>' % time]
    if scale: lines.append('\t<scale>%s</scale>' % scale)
    lines += ['\t<rollermodel %s/rollermodel>' % ROLLER,
              "\t<collisionaction type='WeaponExplosion'>",
              '\t\t<hurtamount>1.0</hurtamount>',
              '\t\t<deform>down</deform>',
              '\t\t<size>%s</size>' % size,
              '\t\t<explosiontexture>%s</explosiontexture>' % texture,
              '\t\t<explosionsound>%s</explosionsound>' % sound,
              '\t</collisionaction>',
              '</%s>' % tag]
    return indent('\n'.join(lines), tabs)

def napalm(tag, time, streams, hurt, tabs=0):
    return indent("""<%s type='WeaponNapalm'>
	<napalmtime>%s</napalmtime>
	<napalmheight>0.2</napalmheight>
	<steptime>0.05</steptime>
	<hurtsteptime>1.0</hurtsteptime>
	<hurtpersecond>%s</hurtpersecond>
	<numberstreams>%d</numberstreams>
	<effectradius>5</effectradius>
	<napalmtexture>flames</napalmtexture>
	<napalmsound>explosions/napalm.wav</napalmsound>
	<allowunderwater>false</allowunderwater>
</%s>""" % (tag, time, hurt, streams, tag), tabs)

def mound(tag, tabs=0):
    # the mole heaves the earth up under the tank - a mound, and what stood there is set on top of it
    return indent("""<%s type='WeaponMulti'>
	<subweapon1 type='WeaponExplosion'>
		<explosioncolor><A>0.75</A><B>0.6</B><C>0.4</C></explosioncolor>
		<deform>up</deform>
		<hurtamount>0</hurtamount>
		<nocreatedebris/>
		<size>6</size>
		<explosiontexture>exp06</explosiontexture>
		<explosionsound>explosions/gloop.wav</explosionsound>
		<explodeunderground>false</explodeunderground>
		<nocameratrack>true</nocameratrack>
	</subweapon1>
	<subweapon2 type='WeaponReseat'>
		<radius>6.5</radius>
	</subweapon2>
</%s>""" % (tag, tag), tabs)

def hole(tag, tabs=0):
    # ... and takes the mound away from under it again: a blast that only digs, as big as the mound and
    # in the middle of where the mound's top is - down to where the land was
    return indent("""<%s type='WeaponRedirect'>
	<habs>true</habs>
	<vabs>true</vabs>
	<hredirect>0</hredirect>
	<vredirect>0</vredirect>
	<nextaction type='WeaponTranslate'>
		<translatedist>6</translatedist>
		<nextaction type='WeaponExplosion'>
			<explosioncolor><A>0.65</A><B>0.5</B><C>0.3</C></explosioncolor>
			<deform>down</deform>
			<hurtamount>0</hurtamount>
			<nocreatedebris/>
			<size>6</size>
			<explosiontexture>exp06</explosiontexture>
			<explosionsound>explosions/crunch.wav</explosionsound>
			<nocameratrack>true</nocameratrack>
		</nextaction>
	</nextaction>
</%s>""" % (tag, tag), tabs)

def delayed(n, delay, inner_fn, tabs=0):
    return indent("""<subweapon%d type='WeaponDelay'>
	<delay>%s</delay>
%s
</subweapon%d>""" % (n, delay, inner_fn('delayedweapon', 1), n), tabs)

def items(mod):
    apoc = mod == 'apoc'
    def price(classic, bundle_classic, mod_price, bundle_mod):
        return '<bundlesize>%d</bundlesize>\n\t\t<cost>%d</cost>' % ((bundle_mod, mod_price) if apoc else (bundle_classic, classic))
    out = ["""
<!-- Scorched3D for Android 23: six weapons after three old mods - RPG
     (Operation: Scorched), Roller MIRV, Roller Pit, Angry Mole, Inferno Cage
     (ShockMod), Infiltrator (Scavenger Hunt) - built anew of this engine's
     blocks and for this game's rules.  See tools/add_v23_items.py and
     data/mod-weapons.txt (in the classic game's data). -->"""]

    # ---- RPG ----
    out.append("""	<accessory>
		<name>RPG</name>
		<armslevel>7</armslevel>
		<description>A rocket-propelled grenade. Its motor
burns on the way: it flies fast and
nearly straight, so point the gun at
the tank itself. It always sets off
with the same charge, and goes off
after 160 of flight at the latest.</description>
		<icon>rpg.bmp</icon>
		%s
		<activationsound>shoot/launch.wav</activationsound>
		<model type='MilkShape'>data/accessories/phone/rpg/rpg.txt</model>
		<accessoryaction type='WeaponVelocity'>
			<abs>true</abs>
			<velocitychange>1.5</velocitychange>
			<aimedweapon type='WeaponProjectile'>
				<projectilemodel type='MilkShape'>data/accessories/phone/rpg/rpg.txt</projectilemodel>
				<projectilescale>1.6</projectilescale>
				<thrusttime>2.5</thrusttime>
				<thrustamount>1.0</thrustamount>
				<timedcollision>1.6</timedcollision>
				<smokecolor><A>0.85</A><B>0.85</B><C>0.82</C></smokecolor>
				<smokelife>3.0</smokelife>
				<smokestartsize>0.5</smokestartsize>
				<smokeendsize>2.4</smokeendsize>
%s
				<collisionaction type='WeaponMulti'>
					<subweapon1 type='WeaponExplosion'>
						<hurtamount>1.0</hurtamount>
						<deform>down</deform>
						<size>8</size>
						<explosiontexture>exp00</explosiontexture>
						<explosionsound>explosions/medium.wav</explosionsound>
					</subweapon1>
					<subweapon2 type='WeaponAimedOver'>
						<nowarheads>6</nowarheads>
						<percentagemiss>100</percentagemiss>
						<maxaimdistance>0</maxaimdistance>
						<inaccuracy>100</inaccuracy>
						<aimedweapon type='WeaponVelocity'>
							<velocitychange>0.5</velocitychange>
							<aimedweapon type='WeaponProjectile'>
								<shieldhurtfactor>0.25</shieldhurtfactor>
								<enginesound>none</enginesound>
								<flamelife>0.2</flamelife>
								<smokelife>0.4</smokelife>
								<projectilescale>0.33</projectilescale>
								<projectilemodel type='ase'><mesh>data/accessories/roller.ase</mesh><skin>data/accessories/white.bmp</skin></projectilemodel>
								<nocameratrack>true</nocameratrack>
								<collisionaction type='WeaponExplosion'>
									<nocreatedebris/>
									<hurtamount>0.25</hurtamount>
									<deform>none</deform>
									<size>4</size>
									<explosiontexture>exp00</explosiontexture>
									<explosionsound>explosions/small.wav</explosionsound>
									<nocameratrack>true</nocameratrack>
								</collisionaction>
							</aimedweapon>
						</aimedweapon>
					</subweapon2>
				</collisionaction>
			</aimedweapon>
		</accessoryaction>
	</accessory>""" % (price(9000, 3, 3000, 2), trail(*FIRE, life='0.5', start='0.7', end='2.2', tabs=4)))

    # ---- Roller MIRV ----
    out.append("""	<accessory>
		<name>Roller MIRV</name>
		<armslevel>5</armslevel>
		<description>At the top of its flight it lets five
warheads go, one behind the other, and
where each comes down three rolling
bombs roll off downhill.</description>
		<icon>rmirv.bmp</icon>
		%s
		<activationsound>shoot/large.wav</activationsound>
		<model type='ase'><mesh>data/accessories/clusterbomb.ase</mesh><skin>data/accessories/white.bmp</skin></model>
		<accessoryaction type='WeaponProjectile'>
			<projectilescale>1.4</projectilescale>
			<smokecolor><A>0.6</A><B>0.6</B><C>0.62</C></smokecolor>
			<apexcollision/>
			<projectilemodel type='ase'><mesh>data/accessories/clusterbomb.ase</mesh><skin>data/accessories/white.bmp</skin></projectilemodel>
			<collisionaction type='WeaponMirv'>
				<nowarheads>5</nowarheads>
				<hspreaddist>0.0</hspreaddist>
				<vspreaddist>7.5</vspreaddist>
				<aimedweapon type='WeaponProjectile'>
					<nocreateflame/>
					<projectilemodel %s/projectilemodel>
					<projectilescale>1.1</projectilescale>
%s
				</aimedweapon>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (price(12000, 2, 8000, 1), ROLLER, rollers('collisionaction', 3, 'RANGE(4,6)', 5, 'explosions/medium.wav', tabs=5)))

    # ---- Roller Pit ----
    out.append("""	<accessory>
		<name>Roller Pit</name>
		<armslevel>4</armslevel>
		<description>Digs a wide pit where it lands - the
digging hurts nobody - and throws
eighteen rolling bombs into it, after
whoever stood there.</description>
		<icon>rpit.bmp</icon>
		%s
		<activationsound>shoot/launch.wav</activationsound>
		<model %s/model>
		<modelscale>2</modelscale>
		<accessoryaction type='WeaponProjectile'>
			<projectilescale>2.2</projectilescale>
			<spinspeed>2</spinspeed>
			<smokecolor><A>0.5</A><B>0.36</B><C>0.2</C></smokecolor>
			<nocreateflame/>
			<projectilemodel %s/projectilemodel>
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<explosioncolor><A>0.65</A><B>0.5</B><C>0.3</C></explosioncolor>
					<deform>down</deform>
					<hurtamount>0</hurtamount>
					<nocreatedebris/>
					<size>16</size>
					<explosiontexture>exp08</explosiontexture>
					<explosionsound>explosions/crunch.wav</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponDelay'>
					<delay>0.6</delay>
					<delayedweapon type='WeaponAimedOver'>
						<nowarheads>6</nowarheads>
						<percentagemiss>100</percentagemiss>
						<maxaimdistance>0</maxaimdistance>
						<inaccuracy>100</inaccuracy>
						<aimedweapon type='WeaponVelocity'>
							<velocitychange>0.5</velocitychange>
							<aimedweapon type='WeaponProjectile'>
								<nocreateflame/>
								<nocreatesmoke/>
								<enginesound>none</enginesound>
								<projectilemodel %s/projectilemodel>
								<projectilescale>0.9</projectilescale>
								<nocameratrack>true</nocameratrack>
%s
							</aimedweapon>
						</aimedweapon>
					</delayedweapon>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (price(14000, 2, 6000, 1), ROLLER, ROLLER, ROLLER,
        rollers('collisionaction', 3, 'RANGE(3,4)', 7, 'explosions/medium.wav', tabs=8)))

    # ---- Angry Mole ----
    out.append("""	<accessory>
		<name>Angry Mole</name>
		<armslevel>7</armslevel>
		<description>A mole that digs where it lands: three
times it heaves the earth up under the
tank that stands there and takes it
away again. Three drops - three
parachutes, or what three falls take.</description>
		<icon>mole.bmp</icon>
		%s
		<activationsound>shoot/small.wav</activationsound>
		<model type='MilkShape'>data/accessories/phone/mole/mole.txt</model>
		<accessoryaction type='WeaponProjectile'>
			<projectilescale>1.7</projectilescale>
			<spinspeed>2</spinspeed>
			<smokecolor><A>0.5</A><B>0.36</B><C>0.2</C></smokecolor>
			<nocreateflame/>
			<projectilemodel type='MilkShape'>data/accessories/phone/mole/mole.txt</projectilemodel>
			<collisionaction type='WeaponScatterPosition'>
				<landonly>false</landonly>
				<landheight>true</landheight>
				<scatterpercentage>0</scatterpercentage>
				<aimedweapon type='WeaponMulti'>
%s
%s
%s
%s
%s
%s
				</aimedweapon>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (price(5000, 2, 3000, 2),
        # (The mole works from the ground, wherever its shell went off: straight down from there.  A shell
        # that meets a shield goes off on it, up in the air - mounds heaved up from there were not taken
        # away again by holes that were higher still, and the tank was left standing on a heap.)
        # (a drop of 6 takes a tank 1.8 seconds: the next heave comes when it has landed)
        mound('subweapon1', 5),
        delayed(2, '0.6', hole, 5),
        delayed(3, '3.0', mound, 5),
        delayed(4, '3.6', hole, 5),
        delayed(5, '6.0', mound, 5),
        delayed(6, '6.6', hole, 5)))

    # ---- Inferno Cage ----
    out.append("""	<accessory>
		<name>Inferno Cage</name>
		<armslevel>3</armslevel>
		<description>Fire in an iron cage. It sets the place
it lands on alight and rolls on
downhill; where it stops it bursts,
and throws six fire bombs at the
tanks near it.</description>
		<icon>inferno.bmp</icon>
		%s
		<activationsound>shoot/large.wav</activationsound>
		<model type='MilkShape'>data/accessories/phone/cage/cage.txt</model>
		<accessoryaction type='WeaponProjectile'>
			<projectilescale>2.0</projectilescale>
			<spinspeed>3</spinspeed>
			<smokecolor><A>0.22</A><B>0.2</B><C>0.2</C></smokecolor>
%s
			<projectilemodel type='MilkShape'>data/accessories/phone/cage/cage.txt</projectilemodel>
			<collisionaction type='WeaponMulti'>
%s
				<subweapon2 type='WeaponRoller'>
					<numberrollers>1</numberrollers>
					<time>5</time>
					<scale>2.0</scale>
					<rollermodel type='MilkShape'>data/accessories/phone/cage/cage.txt</rollermodel>
					<collisionaction type='WeaponMulti'>
						<subweapon1 type='WeaponExplosion'>
							<hurtamount>1.0</hurtamount>
							<deform>down</deform>
							<size>12</size>
							<explosionshake>3</explosionshake>
							<explosiontexture>exp04</explosiontexture>
							<explosionsound>explosions/large.wav</explosionsound>
						</subweapon1>
						<subweapon2 type='WeaponAimedOver'>
							<nowarheads>6</nowarheads>
							<percentagemiss>20</percentagemiss>
							<maxaimdistance>40</maxaimdistance>
							<inaccuracy>10</inaccuracy>
							<aimedweapon type='WeaponProjectile'>
								<projectilescale>0.6</projectilescale>
								<enginesound>none</enginesound>
								<smokecolor><A>0.22</A><B>0.2</B><C>0.2</C></smokecolor>
%s
								<projectilemodel %s/projectilemodel>
								<nocameratrack>true</nocameratrack>
								<collisionaction type='WeaponMulti'>
									<subweapon1 type='WeaponExplosion'>
										<hurtamount>0.8</hurtamount>
										<deform>down</deform>
										<size>4</size>
										<explosiontexture>exp00</explosiontexture>
										<explosionsound>explosions/small.wav</explosionsound>
										<nocameratrack>true</nocameratrack>
									</subweapon1>
%s
								</collisionaction>
							</aimedweapon>
						</subweapon2>
					</collisionaction>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (price(24000, 1, 12000, 1), trail(*FIRE, life='1.6', start='0.9', end='3.5'),
        napalm('subweapon1', '4.0', 2, '1.0', 4), trail(*FIRE, life='0.8', start='0.5', end='1.6', tabs=8), MAGMA,
        napalm('subweapon2', '3.0', 2, '1.0', 9)))

    # ---- Infiltrator ----
    out.append("""	<accessory>
		<name>Infiltrator</name>
		<armslevel>5</armslevel>
		<description>A gunman who appears where the shot
lands and fires six bursts from there,
straight at the nearest tank that is
not yours. Land it where it can see
them: a hill in the way stops bullets.</description>
		<icon>infil.bmp</icon>
		%s
		<activationsound>shoot/flare.wav</activationsound>
		<model type='MilkShape'>data/accessories/phone/marker/marker.txt</model>
		<accessoryaction type='WeaponProjectile'>
			<projectilescale>1.3</projectilescale>
			<spinspeed>2</spinspeed>
			<smokecolor><A>0.25</A><B>0.25</B><C>0.3</C></smokecolor>
			<nocreateflame/>
			<projectilemodel type='MilkShape'>data/accessories/phone/marker/marker.txt</projectilemodel>
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<explosioncolor><A>0.5</A><B>0.5</B><C>0.6</C></explosioncolor>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>3</size>
					<nocreatedebris/>
					<explosiontexture>exp06</explosiontexture>
					<explosionsound>none</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponSentry'>
					<bursts>6</bursts>
					<shots>3</shots>
					<delay>1.2</delay>
					<shotdelay>0.12</shotdelay>
					<radius>80</radius>
					<speed>80</speed>
					<height>1.6</height>
					<spread>0.03</spread>
					<figurescale>1.2</figurescale>
					<figureturn>FIGURETURN</figureturn>
					<figuremodel type='MilkShape'>data/accessories/phone/infiltrator/infiltrator.txt</figuremodel>
					<sound>misc/burst.wav</sound>
					<aimedweapon type='WeaponProjectile'>
						<projectilemodel type='MilkShape'>data/accessories/weapons/50cal.txt</projectilemodel>
						<projectilescale>0.6</projectilescale>
						<gravityfactor>0</gravityfactor>
						<windfactor>0</windfactor>
						<timedcollision>1.4</timedcollision>
						<shieldhurtfactor>0.3</shieldhurtfactor>
						<enginesound>none</enginesound>
						<nocreatesmoke/>
						<flamelife>0.15</flamelife>
						<flamestartsize>0.3</flamestartsize>
						<flameendsize>0.5</flameendsize>
						<nocameratrack>true</nocameratrack>
						<collisionaction type='WeaponExplosion'>
							<nocreatedebris/>
							<hurtamount>0.125</hurtamount>
							<deform>none</deform>
							<size>2</size>
							<explosiontexture>exp00</explosiontexture>
							<explosionsound>explosions/thud.wav</explosionsound>
							<nocameratrack>true</nocameratrack>
						</collisionaction>
					</aimedweapon>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>
""" % price(12000, 1, 6000, 1))
    return '\n'.join(out)

# (How far the figure's model has to be turned to look along its heading.
# The mod's figure looks along MilkShape's z, which this game reads as its
# y; the game draws it turned half round, and a heading of nought is along
# x: a quarter turn.  Looked at in tests/headless_mods23.txt.)
FIGURE_TURN = '90'

def add(path, text):
    data = open(path, 'rb').read()
    crlf = b'\r\n' in data
    end = data.rfind(b'</accessories>')
    assert end > 0, path
    new = text.replace('FIGURETURN', FIGURE_TURN).encode('latin-1')
    if crlf:
        new = new.replace(b'\n', b'\r\n')
    new = new.lstrip(b'\r\n')
    if MARK in data:
        # (they are the last things in the file: written again, in place,
        # when this tool has been changed - never once something else has
        # been added after them)
        start = data.rfind(b'<!--', 0, data.index(MARK))
        assert data.count(b'<!--', start, end) == 1, path + ': something was added after the six'
        if data[start:end] == new:
            print('already there:', path)
            return
        open(path, 'wb').write(data[:start] + new + data[end:])
        print('written again in', path)
        return
    open(path, 'wb').write(data[:end] + new + data[end:])
    print('added to', path)

add(base + '/none/data/accessories.xml', items('none'))
add(base + '/apoc/data/accessories.xml', items('apoc'))
