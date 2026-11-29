#!/usr/bin/env python3
# Adds the thirteen things of version 15 to the games' accessories.xml:
#
#   weapons  Time Bomb, Wind-up Mouse, Snowball, Bowling Ball, Fireworks,
#            Thunder Cloud, Tornado
#   tricks   Freeze Bomb, Pillar, Supply Flare, Bounty - they hurt nobody
#   gear     Anchor, Repair Bot - owned, not fired
#
# ... and what those and the new twists need that nobody buys: the blasts
# and turns of the things that stay (Time Bomb Blast, Time Bomb Turn,
# Thunder Cloud Turn), a crate's prize, the two states a tank can be in
# (Frozen, Wanted), and what the twists set down or let loose (Twist Keg,
# Twist Crate, Twist Tornado, Twist Bolt).
#
# They are made of the game's building blocks and the phone game's own
# (common/weapons/WeaponPhone.hpp, and what WeaponRoller learnt for the
# Snowball and the Bowling Ball); their models, icons and sounds come from
# tools/make_v15_assets.py.  They go to the end of the file, so every
# accessory that was there keeps its number.  Works on bytes: each file
# keeps its line endings (the mod's are CRLF).
# Usage: add_v15_items.py <globalmods dir>
import sys

base = sys.argv[1]
MARK = b'Scorched3D for Android 15: thirteen more things'

def model(name, tag='model', tabs=2):
    folder = name.split('/')[0]
    return "%s<%s type='MilkShape'>data/accessories/phone/%s/%s.txt</%s>" % ('\t' * tabs, tag, folder, name.split('/')[-1], tag)

def colour(tag, r, g, b):
    return '<%s><A>%s</A><B>%s</B><C>%s</C></%s>' % (tag, r, g, b, tag)

def indent(text, tabs):
    return '\n'.join(('\t' * tabs + line) if line else line for line in text.split('\n'))

def trail(c1, c2, e1, e2, life='0.6', start='0.6', end='1.6', smoke=True, tabs=3):
    lines = [colour('flamestartcolor1', *c1), colour('flamestartcolor2', *c2),
             colour('flameendcolor1', *e1), colour('flameendcolor2', *e2),
             '<flamelife>%s</flamelife>' % life,
             '<flamestartsize>%s</flamestartsize>' % start, '<flameendsize>%s</flameendsize>' % end]
    if not smoke: lines.append('<nocreatesmoke/>')
    return '\n'.join('\t' * tabs + l for l in lines)

def blast(tag, size, hurt='1.0', texture='exp00', sound='explosions/medium.wav', colour_=None, extra='', deform='down'):
    lines = ["<%s type='WeaponExplosion'>" % tag]
    if colour_: lines.append('\t' + colour('explosioncolor', *colour_))
    lines += ['\t<hurtamount>%s</hurtamount>' % hurt, '\t<deform>%s</deform>' % deform, '\t<size>%s</size>' % size]
    if extra: lines += ['\t' + l for l in extra.split('\n')]
    lines += ['\t<explosiontexture>%s</explosiontexture>' % texture, '\t<explosionsound>%s</explosionsound>' % sound,
              '</%s>' % tag]
    return '\n'.join(lines)

def star(n, c, e):
    # one of the stars a firework bursts into: a spark that comes down and
    # goes off with a small coloured bang
    return """<weaponchoice%d>
	<weight>1</weight>
	<weapon type='WeaponProjectile'>
%s
		<projectilescale>1.1</projectilescale>
		<spinspeed>4</spinspeed>
		<windfactor>0.3</windfactor>
		<enginesound>none</enginesound>
%s
%s
	</weapon>
</weaponchoice%d>""" % (n, model('firework/star', 'projectilemodel', 2),
        trail(c, (1.0, 1.0, 1.0), e, c, '0.9', '0.9', '0.2', False, 2),
        indent(blast('collisionaction', 4, '0.5', 'exp02', 'explosions/small.wav', c, '<nocreatedebris/>\n<minlife>0.6</minlife>\n<maxlife>1.2</maxlife>'), 2), n)

def pillar_layers(layers):
    # the land rises by a dome, what stands there is set on top of it, and
    # the same again a dome higher
    rise = """<subweapon1 type='WeaponExplosion'>
	<explosioncolor><A>0.6</A><B>0.58</B><C>0.52</C></explosioncolor>
	<deform>up</deform>
	<hurtamount>0</hurtamount>
	<nocreatedebris/>
	<size>4</size>
	<explosiontexture>exp06</explosiontexture>
	<explosionsound>%s</explosionsound>
	<explodeunderground>false</explodeunderground>
	<nocameratrack>true</nocameratrack>
</subweapon1>
<subweapon2 type='WeaponReseat'>
	<radius>4.5</radius>
</subweapon2>"""
    if layers == 1:
        return "<nextaction type='WeaponMulti'>\n%s\n</nextaction>" % (rise % 'none')
    inner = pillar_layers(layers - 1)
    return """<nextaction type='WeaponMulti'>
%s
<subweapon3 type='WeaponDelay'>
	<delay>0.2</delay>
	<delayedweapon type='WeaponTranslate'>
		<translatedist>4</translatedist>
%s
	</delayedweapon>
</subweapon3>
</nextaction>""" % (rise % 'none', indent(inner, 2))

CRATE = """<name>Supply Crate</name>
<modelscale>0.22</modelscale>
<model type='MilkShape'>data/accessories/phone/crate/crate.txt</model>
<life>5</life>
<shield>none</shield>
<parachute>Parachute</parachute>
<nofallingdamage>true</nofallingdamage>
<removeaction>Supply Crate Prize</removeaction>
<driveovertodestroy>false</driveovertodestroy>"""

def crate_drop(tabs):
    # straight up from where it is asked for, and down from there on a parachute
    return indent("""<habs>true</habs>
<vabs>true</vabs>
<hredirect>0</hredirect>
<vredirect>0</vredirect>
<nextaction type='WeaponTranslate'>
	<translatedist>32</translatedist>
	<nextaction type='WeaponAddTarget'>
%s
	</nextaction>
</nextaction>""" % indent(CRATE, 2), tabs)

def items(mod):
    apoc = mod == 'apoc'
    cost = (lambda classic, mod_price: mod_price if apoc else classic)
    bounty = cost(10000, 7000)
    out = ["""
<!-- Scorched3D for Android 15: thirteen more things for the phone game's
     shop - weapons, tricks that hurt nobody, gear - and what they and the
     new twists need that nobody buys.  See tools/add_v15_items.py and
     common/weapons/WeaponPhone.hpp. -->"""]

    # ---- what nobody buys ----
    out.append("""	<accessory>
		<name>Time Bomb Blast</name>
		<armslevel>5</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponExplosion'>
			<shockwavecolor><A>1</A><B>0.7</B><C>0.4</C></shockwavecolor>
			<shockwave>1</shockwave>
			<hurtamount>1.0</hurtamount>
			<deform>down</deform>
			<size>16</size>
			<createmushroomamount>1.0</createmushroomamount>
			<minlife>0.5</minlife>
			<maxlife>1.5</maxlife>
			<explosionshake>3.0</explosionshake>
			<explosiontexture>exp01</explosiontexture>
			<explosionsound>explosions/xlarge.wav</explosionsound>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Time Bomb Turn</name>
		<armslevel>5</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponThingTurn'>
			<thing>bomb</thing>
			<turns>2</turns>
			<sound>misc/tick.wav</sound>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Thunder Cloud Turn</name>
		<armslevel>5</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponThingTurn'>
			<thing>cloud</thing>
			<turns>3</turns>
			<radius>9</radius>
			<damage>75</damage>
			<drift>5</drift>
			<sound>misc/thunder.wav</sound>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Supply Crate Prize</name>
		<armslevel>9</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponPrize'>
			<sound>misc/prize.wav</sound>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Frozen</name>
		<armslevel>10</armslevel>
		<description>In a block of ice.</description>
		<icon>frozen.bmp</icon>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>frozen</gear>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Wanted</name>
		<armslevel>10</armslevel>
		<description>A price on its head.</description>
		<icon>wanted.bmp</icon>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>wanted</gear>
			<payout>%d</payout>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Twist Keg</name>
		<armslevel>7</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponAddTarget'>
			<name>Powder Keg</name>
			<modelscale>0.11</modelscale>
			<model type='MilkShape'>data/accessories/phone/keg/keg.txt</model>
			<life>10</life>
			<shield>none</shield>
			<parachute>none</parachute>
			<removeaction>Powder Keg Blast</removeaction>
			<driveovertodestroy>false</driveovertodestroy>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Twist Crate</name>
		<armslevel>9</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponRedirect'>
%s
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Twist Tornado</name>
		<armslevel>6</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponTornado'>
			<distance>40</distance>
			<speed>16</speed>
			<radius>5</radius>
			<lift>5</lift>
			<follow>shot</follow>
			<sound>misc/tornado.wav</sound>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Twist Bolt</name>
		<armslevel>10</armslevel>
		<maximumnumber>0</maximumnumber>
		<accessoryaction type='WeaponNull'>
		</accessoryaction>
	</accessory>""" % (bounty, crate_drop(3)))

    # ---- weapons ----
    out.append("""	<accessory>
		<name>Time Bomb</name>
		<armslevel>5</armslevel>
		<description>Lands and ticks for one turn, then
goes up like a Nuke. Get away from
it - or shove it somewhere better.
A hit sets it off at once.</description>
		<icon>timebomb.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.5</projectilescale>
			<spinspeed>1</spinspeed>
			<nocreateflame/>
			<collisionaction type='WeaponPlace'>
				<sound>misc/tick.wav</sound>
				<name>Time Bomb</name>
				<modelscale>0.13</modelscale>
				<model type='MilkShape'>data/accessories/phone/timebomb/timebomb.txt</model>
				<life>20</life>
				<shield>none</shield>
				<parachute>none</parachute>
				<nofallingdamage>true</nofallingdamage>
				<removeaction>Time Bomb Blast</removeaction>
				<driveovertodestroy>false</driveovertodestroy>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(9000, 5000), model('timebomb'), model('timebomb', 'projectilemodel', 3)))

    out.append("""	<accessory>
		<name>Wind-up Mouse</name>
		<armslevel>8</armslevel>
		<description>Where it lands a clockwork mouse runs
off to the nearest tank and goes up
like a Missile. Water stops it, and
a wall too steep to climb.</description>
		<icon>mouse.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/small.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.4</projectilescale>
			<nocreateflame/>
			<collisionaction type='WeaponWalker'>
				<speed>15</speed>
				<time>7</time>
				<climb>2</climb>
				<walkerscale>2.2</walkerscale>
%s
				<sound>misc/squeak.wav</sound>
%s
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(5000, 2500), model('mouse'), model('mouse', 'projectilemodel', 3),
        model('mouse', 'walkermodel', 4), indent(blast('aimedweapon', 6), 4)))

    snow = (0.85, 0.93, 1.0)
    out.append("""	<accessory>
		<name>Snowball</name>
		<armslevel>8</armslevel>
		<description>Rolls downhill from where it lands
and grows as it rolls: the longer the
roll, the bigger the bang. Throw it
at the top of a slope.</description>
		<icon>snowball.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/small.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.3</projectilescale>
			<spinspeed>2</spinspeed>
			<nocreateflame/>
			<smokecolor><A>1</A><B>1</B><C>1</C></smokecolor>
			<collisionaction type='WeaponRoller'>
				<numberrollers>1</numberrollers>
				<time>7</time>
				<scale>3</scale>
				<maintainvelocity>true</maintainvelocity>
				<dampenvelocity>0.25</dampenvelocity>
%s
				<rolls>
					<downhill>45</downhill>
					<reach>4</reach>
					<most>16</most>
					<rests>1</rests>
				</rolls>
				<grows>
					<every>10</every>
					<scale>0.45</scale>
%s
%s
%s
%s
				</grows>
%s
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(4000, 2000), model('snowball'), model('snowball', 'projectilemodel', 3),
        model('snowball', 'rollermodel', 4),
        indent(blast('stage1', 5, '1.0', 'exp05', 'explosions/small.wav', snow), 5),
        indent(blast('stage2', 7, '1.0', 'exp05', 'explosions/medium.wav', snow), 5),
        indent(blast('stage3', 9.5, '1.0', 'exp05', 'explosions/large.wav', snow), 5),
        indent(blast('stage4', 12, '1.0', 'exp05', 'explosions/large.wav', snow, '<explosionshake>1.0</explosionshake>'), 5),
        indent(blast('collisionaction', 3, '1.0', 'exp05', 'explosions/small.wav', snow), 4)))

    out.append("""	<accessory>
		<name>Bowling Ball</name>
		<armslevel>9</armslevel>
		<description>A heavy ball that rolls on the way
it was thrown. It does not go off:
it knocks every tank in its path
along - over an edge, if there is one.</description>
		<icon>bowling.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.2</projectilescale>
			<spinspeed>2</spinspeed>
			<nocreateflame/>
			<nocreatesmoke/>
			<collisionaction type='WeaponRoller'>
				<numberrollers>1</numberrollers>
				<time>6</time>
				<scale>2.6</scale>
				<maintainvelocity>true</maintainvelocity>
				<dampenvelocity>0.6</dampenvelocity>
				<tankcollision>false</tankcollision>
				<targetcollision>false</targetcollision>
				<shieldcollision>false</shieldcollision>
%s
				<rolls>
					<keeps>15</keeps>
					<downhill>8</downhill>
					<reach>4</reach>
					<most>20</most>
					<rests>1</rests>
				</rolls>
				<knocks>
					<radius>2</radius>
					<distance>18</distance>
					<damage>20</damage>
					<sound>misc/bowl.wav</sound>
				</knocks>
				<collisionaction type='WeaponExplosion'>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>1.5</size>
					<nocreatedebris/>
					<explosiontexture>exp06</explosiontexture>
					<explosionsound>none</explosionsound>
				</collisionaction>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(3000, 1500), model('bowling'), model('bowling', 'projectilemodel', 3),
        model('bowling', 'rollermodel', 4)))

    out.append("""	<accessory>
		<name>Fireworks</name>
		<armslevel>7</armslevel>
		<description>Bursts over the place it comes down
on into a dozen coloured stars that
rain small bangs all round it. Weak,
wide - and pretty.</description>
		<icon>fireworks.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/launch.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.6</projectilescale>
			<heightcollision>26</heightcollision>
%s
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>5</size>
					<multicolor/>
					<nocreatedebris/>
					<explosiontexture>exp02</explosiontexture>
					<explosionsound>misc/firework.wav</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponRedirect'>
					<habs>false</habs>
					<vabs>true</vabs>
					<hredirect>0</hredirect>
					<vredirect>0</vredirect>
					<nextaction type='WeaponTranslate'>
						<translatedist>2</translatedist>
						<nextaction type='WeaponRepeat'>
							<repeat>12</repeat>
							<delay>0</delay>
							<repeatweapon type='WeaponScatterDirection'>
								<direction><A>0</A><B>0</B><C>5</C></direction>
								<directionoffset><A>5</A><B>5</B><C>3</C></directionoffset>
								<aimedweapon type='WeaponRandomChoice'>
%s
%s
%s
%s
								</aimedweapon>
							</repeatweapon>
						</nextaction>
					</nextaction>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(5000, 2500), model('firework'), model('firework', 'projectilemodel', 3),
        trail((1.0, 0.9, 0.5), (1.0, 1.0, 1.0), (1.0, 0.6, 0.2), (1.0, 0.8, 0.4), '0.9', '0.7', '0.2'),
        indent(star(1, (1.0, 0.25, 0.25), (1.0, 0.6, 0.3)), 9), indent(star(2, (0.3, 1.0, 0.4), (0.8, 1.0, 0.4)), 9),
        indent(star(3, (0.35, 0.6, 1.0), (0.6, 0.9, 1.0)), 9), indent(star(4, (1.0, 0.85, 0.25), (1.0, 0.5, 0.9)), 9)))

    out.append("""	<accessory>
		<name>Thunder Cloud</name>
		<armslevel>5</armslevel>
		<description>A storm cloud that stays for three
turns over where it lands. At the end
of each it strikes what is under it,
then drifts on with the wind.</description>
		<icon>cloud.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>0.5</projectilescale>
			<nocreateflame/>
			<smokecolor><A>0.35</A><B>0.36</B><C>0.42</C></smokecolor>
			<collisionaction type='WeaponPlace'>
				<height>24</height>
				<sound>misc/thunder.wav</sound>
				<name>Thunder Cloud</name>
				<modelscale>0.6</modelscale>
				<model type='MilkShape'>data/accessories/phone/cloud/cloud.txt</model>
				<life>30</life>
				<shield>none</shield>
				<parachute>none</parachute>
				<nocollision>true</nocollision>
				<nofalling>true</nofalling>
				<displaydamage>false</displaydamage>
				<driveovertodestroy>false</driveovertodestroy>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(8000, 5000), model('cloud'), model('cloud', 'projectilemodel', 3)))

    out.append("""	<accessory>
		<name>Tornado</name>
		<armslevel>6</armslevel>
		<description>A whirlwind that travels with the
wind - the way the shot went when
there is none. It carries off the
tanks in its path and drops them.</description>
		<icon>tornado.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.5</projectilescale>
			<spinspeed>5</spinspeed>
			<nocreateflame/>
			<smokecolor><A>0.8</A><B>0.78</B><C>0.72</C></smokecolor>
			<collisionaction type='WeaponTornado'>
				<distance>55</distance>
				<speed>16</speed>
				<radius>5</radius>
				<lift>11</lift>
				<sound>misc/tornado.wav</sound>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(7000, 4000), model('whirl'), model('whirl', 'projectilemodel', 3)))

    # ---- tricks ----
    ice = (0.6, 0.9, 1.0)
    out.append("""	<accessory>
		<name>Freeze Bomb</name>
		<armslevel>7</armslevel>
		<description>Every tank in the blast sits in a
block of ice: it misses its next
shot - but takes only half damage
until the ice has melted.</description>
		<icon>freeze.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.5</projectilescale>
			<spinspeed>2</spinspeed>
%s
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<explosioncolor><A>0.6</A><B>0.9</B><C>1</C></explosioncolor>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>6</size>
					<nocreatedebris/>
					<explosiontexture>exp05</explosiontexture>
					<explosionsound>misc/freeze.wav</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponFreeze'>
					<radius>12</radius>
					<turns>1</turns>
					<sound>none</sound>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(5000, 3000), model('icebomb'), model('icebomb', 'projectilemodel', 3),
        trail(ice, (1.0, 1.0, 1.0), (0.4, 0.7, 1.0), ice, '0.7', '0.6', '0.2', False)))

    out.append("""	<accessory>
		<name>Pillar</name>
		<armslevel>8</armslevel>
		<description>A column of rock shoots up where it
lands and lifts what stands there.
Out of a pit - or up where a shove
means a long way down.</description>
		<icon>pillar.bmp</icon>
		<bundlesize>3</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/medium.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.5</projectilescale>
			<nocreateflame/>
			<smokecolor><A>0.6</A><B>0.58</B><C>0.52</C></smokecolor>
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponSound'>
					<sound>data/wav/misc/drill.wav</sound>
				</subweapon1>
				<subweapon2 type='WeaponRedirect'>
					<habs>true</habs>
					<vabs>true</vabs>
					<hredirect>0</hredirect>
					<vredirect>0</vredirect>
%s
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(3000, 1500), model('column'), model('column', 'projectilemodel', 3),
        indent(pillar_layers(4), 5)))

    out.append("""	<accessory>
		<name>Supply Flare</name>
		<armslevel>9</armslevel>
		<description>Calls a crate down on a parachute.
Whoever breaks it open first - any
hit will do - gets the weapon that
is in it.</description>
		<icon>flare.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/flare.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.4</projectilescale>
			<smokecolor><A>0.2</A><B>0.9</B><C>0.3</C></smokecolor>
%s
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<explosioncolor><A>0.3</A><B>1</B><C>0.4</C></explosioncolor>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>2</size>
					<nocreatedebris/>
					<explosiontexture>exp04</explosiontexture>
					<explosionsound>explosions/small.wav</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponRedirect'>
%s
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (cost(3000, 2000), model('marker'), model('marker', 'projectilemodel', 3),
        trail((0.2, 1.0, 0.3), (0.5, 1.0, 0.5), (0.2, 0.9, 0.3), (0.0, 0.5, 0.1), '1.2', '0.8', '2.4'),
        crate_drop(5)))

    out.append("""	<accessory>
		<name>Bounty</name>
		<armslevel>8</armslevel>
		<description>Nails a "wanted" poster to the tank
nearest to where it lands: $%d
for whoever destroys that tank
this round.</description>
		<icon>bounty.bmp</icon>
		<bundlesize>2</bundlesize>
		<cost>%d</cost>
		<activationsound>shoot/small.wav</activationsound>
%s
		<accessoryaction type='WeaponProjectile'>
%s
			<projectilescale>1.6</projectilescale>
			<spinspeed>3</spinspeed>
			<nocreateflame/>
			<nocreatesmoke/>
			<collisionaction type='WeaponMulti'>
				<subweapon1 type='WeaponExplosion'>
					<explosioncolor><A>1</A><B>0.85</B><C>0.3</C></explosioncolor>
					<hurtamount>0</hurtamount>
					<deform>none</deform>
					<size>2</size>
					<nocreatedebris/>
					<explosiontexture>exp04</explosiontexture>
					<explosionsound>none</explosionsound>
				</subweapon1>
				<subweapon2 type='WeaponBounty'>
					<radius>18</radius>
					<sound>none</sound>
				</subweapon2>
			</collisionaction>
		</accessoryaction>
	</accessory>""" % (bounty, cost(3000, 2000), model('poster'), model('poster', 'projectilemodel', 3)))

    # ---- gear ----
    out.append("""	<accessory>
		<name>Anchor</name>
		<armslevel>8</armslevel>
		<description>Your tank stays where it is: no
shove, no magnet, nobody's swap, no
whirlwind and no bowling ball moves
it. For the whole game.</description>
		<icon>anchor.bmp</icon>
		<bundlesize>1</bundlesize>
		<cost>%d</cost>
		<maximumnumber>1</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>anchor</gear>
		</accessoryaction>
	</accessory>
	<accessory>
		<name>Repair Bot</name>
		<armslevel>8</armslevel>
		<description>A little robot that mends 10 of
your tank's life as every turn
begins. It works for one round,
then it is gone.</description>
		<icon>repairbot.bmp</icon>
		<bundlesize>1</bundlesize>
		<cost>%d</cost>
		<maximumnumber>1</maximumnumber>
		<accessoryaction type='Gear'>
			<gear>repairbot</gear>
			<payout>10</payout>
		</accessoryaction>
	</accessory>
""" % (cost(5000, 3000), cost(8000, 5000)))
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
