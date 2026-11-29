#!/usr/bin/env python3
# shops15.py <log.txt> -- what many shops had (the lines "HouseRules: shop sample N: ..." that S3D_TEST_SHOPS
# makes the game write): how often each thing was on sale, how big the shops were.
import re, sys, collections
shops = [l.split(': ', 2)[2].strip().split(', ') for l in open(sys.argv[1], encoding='latin-1') if 'HouseRules: shop sample' in l]
print(len(shops), 'shops;', 'things in a shop: %d to %d' % (min(map(len, shops)), max(map(len, shops))))
count = collections.Counter(x for s in shops for x in s)
for name, n in sorted(count.items(), key=lambda kv: -kv[1]):
    print('  %5.1f%%  %s' % (100.0 * n / len(shops), name))
