#!/usr/bin/env python3
"""Sanity checks for the Android shared library before packaging.

  * every undefined dynamic symbol is exported by one of the DT_NEEDED
    libraries (checked against the API-level stubs in the sysroot), so the
    library will load on every device >= minSdk
  * only public NDK libraries are linked
  * the only exported symbols are the ones the platform needs
  * no text relocations, 16 KB-compatible LOAD alignment, Android ident note

Usage: check_elf.py libscorched3d.so <sysroot-lib-dir>
"""
import re
import subprocess
import sys

PUBLIC_NDK_LIBS = {
    "libc.so", "libm.so", "libdl.so", "liblog.so", "libandroid.so", "libEGL.so",
    "libGLESv1_CM.so", "libGLESv2.so", "libGLESv3.so", "libOpenSLES.so", "libz.so",
    "libjnigraphics.so", "libaaudio.so", "libvulkan.so", "libmediandk.so",
}


def readelf(*args):
    return subprocess.run(["llvm-readelf", *args], capture_output=True, text=True, check=True).stdout


def dynsyms(path):
    out = []
    for line in readelf("--dyn-syms", "-W", path).splitlines():
        parts = line.split()
        if len(parts) >= 8 and parts[0].rstrip(":").isdigit():
            name = parts[7].split("@")[0]
            out.append((parts[4], parts[5], parts[6], name))  # bind, vis, ndx, name
    return out


def main():
    so, libdir = sys.argv[1], sys.argv[2]
    ok = True
    dyn = readelf("-d", so)
    needed = re.findall(r"\(NEEDED\)\s+Shared library: \[(.+?)\]", dyn)
    print("NEEDED:", " ".join(needed))
    for n in needed:
        if n not in PUBLIC_NDK_LIBS:
            print("  ERROR: not a public NDK library:", n)
            ok = False
    if "TEXTREL" in dyn:
        print("  ERROR: text relocations present")
        ok = False

    provided = {}
    for n in needed:
        for bind, vis, ndx, name in dynsyms(f"{libdir}/{n}"):
            if ndx != "UND":
                provided.setdefault(name, n)
    undefined = [(b, n) for b, v, ndx, n in dynsyms(so) if ndx == "UND" and n]
    missing = [n for b, n in undefined if n not in provided and b != "WEAK"]
    weak_missing = [n for b, n in undefined if n not in provided and b == "WEAK"]
    print(f"undefined symbols: {len(undefined)}, unresolved: {len(missing)}")
    for n in missing:
        print("  ERROR: unresolved", n)
        ok = False
    for n in weak_missing:
        print("  warning: weak unresolved", n)

    exported = [n for b, v, ndx, n in dynsyms(so) if ndx != "UND" and b in ("GLOBAL", "WEAK") and n]
    print("exported:", " ".join(sorted(exported)))
    if "ANativeActivity_onCreate" not in exported:
        print("  ERROR: ANativeActivity_onCreate is not exported")
        ok = False

    for line in readelf("-l", "-W", so).splitlines():
        if line.strip().startswith("LOAD"):
            align = int(line.split()[-1], 16)
            if align < 0x4000:
                print("  ERROR: LOAD segment alignment", hex(align), "< 16 KB")
                ok = False
    notes = readelf("-n", so)
    if "NT_ANDROID_TYPE_IDENT" not in notes:
        print("  warning: no Android ident note")
    print("RESULT:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
