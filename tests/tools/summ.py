# summ.py <log> : hits and kills of a run, round by round
import re, sys
rnd = 0; hits = {}; turns = 0; out = []
def flush():
    global hits, turns
    if rnd:
        out.append('round %d: %2d turns; ' % (rnd, turns) + ', '.join('%s %d hits %.0f dmg' % (k, v[0], v[1]) for k, v in sorted(hits.items())))
    hits = {}; turns = 0
for line in open(sys.argv[1], errors='replace'):
    m = re.search(r'HouseRules: round (\d+) twist (\d+) \((.*?)\)', line)
    if m and int(m.group(1)) != rnd:
        flush(); rnd = int(m.group(1)); out.append('--- round %d twist: %s' % (rnd, m.group(3)))
    m = re.search(r'MobileGame: (.*) takes ([\d.]+), ([\d.]+) left \(turn (\d+)\)', line)
    if m:
        h = hits.setdefault(m.group(1), [0, 0.0]); h[0] += 1; h[1] += float(m.group(2)); turns = max(turns, int(m.group(4)))
    m = re.search(r'\[combat\] : \[p:(.*?)\] killed \[p:(.*?)\] with an? \[w:(.*?)\]', line)
    if m: out.append('   turn<=%d: %s killed %s (%s)' % (turns, m.group(1), m.group(2), m.group(3)))
    if 'Round finished' in line: out.append('   ' + line.strip()[-60:])
    if 'sudden death' in line: out.append('   ' + line.strip()[-50:])
flush()
print('\n'.join(out))
