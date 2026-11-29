# gen_watch.py <out> <skill> [aim] [rounds] : a custom classic game by the phone's rules in which the scripted player
# fires every turn - blind (the gun as the game left it) or, with aim=1, on the nearest opponent - to see how
# the computer players of a skill (Easy Normal Hard Mixed) fare.  The log says who took what in which turn.
import sys
out, skill = sys.argv[1], sys.argv[2]
aim = len(sys.argv) > 3 and sys.argv[3] == '1'
rounds = int(sys.argv[4]) if len(sys.argv) > 4 else 3
s = """60 waita Play
+5 tapa Play
+20 waita Start game
+5 tapa Their skill:%s
+5 tapa 3
+5 tapa Start game
+30 waita YourMove
+5 trya Play
""" % skill
block = "+10 waita TurnOrScore\n+3 trya Next round\n+3 trya Play\n" + ("+3 option TestAim 1\n" if aim else "") + "+3 trya FIRE\n+3 gonea FIRE\n"
s += block * (rounds * 24)
s += "+10 quit\n"
open(out, 'w').write(s)
