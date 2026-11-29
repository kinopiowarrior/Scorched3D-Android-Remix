#!/usr/bin/env python3
"""What two pictures of the game differ in - for the scripts that compare a drawing shortcut with the plain way of
drawing (scripts/run_draw_compare.sh, run_keep_compare.sh, run_land_merge.sh).

A picture of the game is never the picture of a moment later: birds fly, the waves at the shore run, rain falls.
So a shortcut is judged by three pictures - the new way (n1), the plain way (old), the new way again (n2):

  diff(a, b)               the share of the pixels that differ at all (by more than 2 of 255) and clearly (by more
                           than 24), in percent
  elsewhere(n1, old, n2)   the plain way against the new way *where two pictures of the new way are the same*: the
                           share of all pixels that differ clearly outside the places that move anyway (what n1 and
                           n2 differ in, grown by a few pixels)

The plain numbers depend on how much shore is in view: with a long shore the waves alone can make the plain way
look "different" from the new one in one run and not in the next.  elsewhere() does not: a shortcut that draws
something else shows there, a wave does not."""
import sys
from PIL import Image, ImageChops, ImageFilter


def _open(p):
    return Image.open(p).convert('RGB')


def diff(a, b):
    x = ImageChops.difference(_open(a), _open(b))
    px = list(x.getdata())
    n = float(len(px))
    return 100.0 * sum(1 for p in px if max(p) > 2) / n, 100.0 * sum(1 for p in px if max(p) > 24) / n


def elsewhere(n1, old, n2, grow=6):
    a, b, c = _open(n1), _open(old), _open(n2)
    moves = ImageChops.difference(a, c).convert('L').point(lambda v: 255 if v > 8 else 0)
    moves = moves.filter(ImageFilter.MaxFilter(2 * grow + 1))
    d = ImageChops.difference(a, b)
    r, g, bl = d.split()
    most = ImageChops.lighter(ImageChops.lighter(r, g), bl)
    left = ImageChops.multiply(most, ImageChops.invert(moves))
    px = list(left.getdata())
    return 100.0 * sum(1 for p in px if p > 24) / float(len(px))


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    o = diff(sys.argv[1], sys.argv[2]); n = diff(sys.argv[1], sys.argv[3])
    print('old vs new: %.3f%% / %.3f%%   new vs new: %.3f%% / %.3f%%   elsewhere: %.4f%%' % (
        o[0], o[1], n[0], n[1], elsewhere(sys.argv[1], sys.argv[2], sys.argv[3])))
