#!/usr/bin/env python3
"""Extract the Scorched3D source lists from upstream meson.build into a CMake
fragment (cmake/s3d_sources.cmake), so the CMake build stays in sync with
upstream without hand-copying ~900 file names.

Usage: meson_sources_to_cmake.py <meson.build> <out.cmake>
"""
import re
import sys


def main():
    meson, out = sys.argv[1], sys.argv[2]
    text = open(meson).read()
    lists = {}
    for m in re.finditer(r"^(\w+)\s*(\+?=)\s*files\((.*?)\)", text, re.S | re.M):
        name, op, body = m.groups()
        files = re.findall(r"'([^']+)'", body)
        if op == "+=":
            lists.setdefault(name, []).extend(files)
        else:
            lists[name] = files
    # list concatenations: a += b
    for m in re.finditer(r"^(\w+)\s*\+=\s*(\w+)\s*$", text, re.M):
        a, b = m.groups()
        if b in lists:
            lists.setdefault(a, []).extend(lists[b])
    with open(out, "w") as f:
        f.write("# generated from meson.build by tools/meson_sources_to_cmake.py\n")
        for name, files in lists.items():
            f.write(f"set({name}\n")
            for fn in files:
                f.write(f"  ${{S3D_GAME_DIR}}/{fn}\n")
            f.write(")\n")
    for name, files in lists.items():
        print(f"{name}: {len(files)} files")


if __name__ == "__main__":
    main()
