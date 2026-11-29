#!/usr/bin/env python3
"""set_display_option.py <display.xml> NAME=VALUE ... : set options in a
Scorched3D display.xml (adds the <option> when it is not there)"""
import re, sys

path = sys.argv[1]
text = open(path).read()
for arg in sys.argv[2:]:
    name, value = arg.split('=', 1)
    pat = re.compile(r'(<option>\s*<name>%s</name>\s*<value>)[^<]*(</value>)' % re.escape(name))
    if pat.search(text):
        text = pat.sub(lambda m: m.group(1) + value + m.group(2), text)
    else:
        text = text.replace('</options>', '\t<option>\n\t\t<name>%s</name>\n\t\t<value>%s</value>\n\t</option>\n</options>' % (name, value))
open(path, 'w').write(text)
