#!/usr/bin/env python3
"""Assemble a minimal Android NDK-style sysroot from AOSP sources.

The official NDK could not be downloaded in the build environment, so this
script recreates the parts of it that the port needs:

  * usr/include                 bionic libc + kernel uapi headers (ndk-r27c tag)
                                plus the NDK platform API headers (android/*.h,
                                EGL, GLES, SLES, jni.h) from the AOSP
                                development repo (API levels 9..24, merged).
  * usr/lib/<triple>/<api>      stub shared libraries generated from the
                                bionic/framework symbol maps, filtered to the
                                minimum API level, plus crtbegin_so/crtend_so.

Stubs are linked unversioned (like NDK r13 and older).  Bionic's linker
resolves an unversioned reference to the default version of a symbol, so the
resulting binaries load on every Android release >= the chosen API level.

Usage: make_sysroot.py --ext /path/to/ext --out /path/to/sysroot [--api 24]
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

ARCHES = {
    # ndk arch name, clang triple, map-file arch tag
    "arm64": ("aarch64-linux-android", "arm64"),
    "x86_64": ("x86_64-linux-android", "x86_64"),
}

CODENAMES = {
    "G": 9, "I": 14, "J": 16, "J-MR1": 17, "J-MR2": 18, "K": 19, "L": 21,
    "L-MR1": 22, "M": 23, "N": 24, "N-MR1": 25, "O": 26, "O-MR1": 27, "P": 28,
    "Q": 29, "R": 30, "S": 31, "Sv2": 32, "Tiramisu": 33, "UpsideDownCake": 34,
    "VanillaIceCream": 35, "Baklava": 36, "future": 10000, "current": 10000,
}

# tags that mark a symbol (or whole version block) as not part of the NDK
NON_NDK_TAGS = {"llndk", "apex", "systemapi", "platform-only", "future", "var_inline_only"}
ALL_ARCHES = {"arm", "arm64", "x86", "x86_64", "riscv64", "mips", "mips64"}


def api_of(value):
    value = value.strip()
    if value in CODENAMES:
        return CODENAMES[value]
    return int(value)


def parse_tags(comment, arch):
    """Return (introduced_api, is_var, excluded) for a '# tag tag' comment."""
    tags = comment.split()
    introduced = None
    arch_introduced = None
    is_var = False
    excluded = False
    arch_tags = set()
    for t in tags:
        if t == "var":
            is_var = True
        elif t in ALL_ARCHES:
            arch_tags.add(t)
        elif t in NON_NDK_TAGS:
            excluded = True
        elif t.startswith("introduced="):
            introduced = api_of(t.split("=", 1)[1])
        elif t.startswith("introduced-"):
            a, v = t[len("introduced-"):].split("=", 1)
            if a == arch:
                arch_introduced = api_of(v)
    if arch_tags and arch not in arch_tags:
        excluded = True
    if arch_introduced is not None:
        introduced = arch_introduced
    return introduced, is_var, excluded


def parse_map(path, arch, api):
    """Parse a bionic-style .map.txt and return {symbol: is_var} for `api`."""
    syms = {}
    block_ok = True
    block_intro = None
    with open(path) as f:
        for raw in f:
            line = raw.rstrip("\n")
            code, _, comment = line.partition("#")
            code = code.strip()
            if not code:
                continue
            m = re.match(r"^([A-Za-z0-9_]+)\s*\{$", code)
            if m:
                name = m.group(1)
                intro, _, excluded = parse_tags(comment, arch)
                block_intro = intro
                block_ok = not excluded and not name.endswith(("_PRIVATE", "_PLATFORM", "_DEPRECATED"))
                continue
            if code.startswith("}"):
                block_ok, block_intro = True, None
                continue
            if code in ("global:", "local:", "*;"):
                continue
            if code.endswith(";") and block_ok:
                sym = code[:-1].strip()
                if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", sym):
                    continue
                intro, is_var, excluded = parse_tags(comment, arch)
                if excluded:
                    continue
                if intro is None:
                    intro = block_intro
                if intro is not None and intro > api:
                    continue
                syms[sym] = is_var
    return syms


def parse_symbol_lists(platforms_dir, lib, arch_dir, api):
    """Old NDK layout: android-N/arch-X/symbols/libfoo.so.{functions,variables}.txt.
    Use the newest API level <= api that has the list."""
    levels = sorted(int(d.split("-")[1]) for d in os.listdir(platforms_dir)
                    if d.startswith("android-"))
    for level in reversed([l for l in levels if l <= api]):
        sdir = os.path.join(platforms_dir, f"android-{level}", arch_dir, "symbols")
        funcs = os.path.join(sdir, f"{lib}.functions.txt")
        if os.path.exists(funcs):
            syms = {}
            for kind, is_var in (("functions", False), ("variables", True)):
                p = os.path.join(sdir, f"{lib}.{kind}.txt")
                if os.path.exists(p):
                    for s in open(p).read().split():
                        syms[s] = is_var
            return syms, level
    raise SystemExit(f"no symbol list for {lib}")


def copytree_merge(src, dst, skip=()):
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        os.makedirs(os.path.join(dst, rel), exist_ok=True)
        for fn in files:
            relf = os.path.normpath(os.path.join(rel, fn))
            if relf in skip:
                continue
            shutil.copy2(os.path.join(root, fn), os.path.join(dst, relf))


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(" ".join(cmd) + "\n" + r.stdout + r.stderr)
        raise SystemExit(1)


def build_stub(name, syms, triple, api, outdir, tmp):
    src = os.path.join(tmp, name + ".c")
    with open(src, "w") as f:
        f.write("/* generated stub for %s */\n" % name)
        for s in sorted(syms):
            if syms[s]:
                f.write("__attribute__((visibility(\"default\"))) char %s[16];\n" % s)
            else:
                f.write("__attribute__((visibility(\"default\"))) void %s(void) {}\n" % s)
    out = os.path.join(outdir, name)
    run(["clang", f"--target={triple}{api}", "-fPIC", "-shared", "-nostdlib",
         "-fuse-ld=lld", "-w", "-fno-builtin", "-Wl,-soname," + name,
         "-Wl,--no-undefined-version", "-o", out, src])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", required=True, help="directory with fetched sources")
    ap.add_argument("--out", required=True, help="sysroot output directory")
    ap.add_argument("--api", type=int, default=24)
    ap.add_argument("--arch", default="arm64", choices=sorted(ARCHES))
    args = ap.parse_args()

    triple, maparch = ARCHES[args.arch]
    arch_dir = "arch-" + args.arch
    bionic = os.path.join(args.ext, "bionic")
    platforms = os.path.join(args.ext, "aosp-development", "ndk", "platforms")
    fwbase = os.path.join(args.ext, "fwbase")
    inc = os.path.join(args.out, "usr", "include")
    libdir = os.path.join(args.out, "usr", "lib", triple, str(args.api))
    os.makedirs(inc, exist_ok=True)
    os.makedirs(libdir, exist_ok=True)

    # ---- headers -------------------------------------------------------
    copytree_merge(os.path.join(bionic, "libc", "include"), inc)
    uapi = os.path.join(bionic, "libc", "kernel", "uapi")
    for d in os.listdir(uapi):
        if d.startswith("asm-"):
            continue
        copytree_merge(os.path.join(uapi, d), os.path.join(inc, d))
    kasm = {"arm64": "asm-arm64", "x86_64": "asm-x86"}[args.arch]
    copytree_merge(os.path.join(uapi, kasm, "asm"), os.path.join(inc, triple, "asm"))
    copytree_merge(os.path.join(uapi, "asm-generic"), os.path.join(inc, "asm-generic"))
    kandroid = os.path.join(bionic, "libc", "kernel", "android")
    copytree_merge(os.path.join(kandroid, "uapi"), inc)
    if os.path.isdir(os.path.join(kandroid, "scsi")):
        copytree_merge(os.path.join(kandroid, "scsi"), os.path.join(inc, "scsi"))

    # NDK platform API headers, merged oldest -> newest, never overriding
    # bionic's own android/ headers (api-level.h, dlext.h, ...).
    bionic_android = set(os.listdir(os.path.join(bionic, "libc", "include", "android")))
    levels = sorted(int(d.split("-")[1]) for d in os.listdir(platforms) if d.startswith("android-"))
    for level in [l for l in levels if l <= args.api]:
        pinc = os.path.join(platforms, f"android-{level}", "include")
        if not os.path.isdir(pinc):
            continue
        for entry in os.listdir(pinc):
            src = os.path.join(pinc, entry)
            if entry in ("android",):
                skip = {e for e in bionic_android}
                for fn in os.listdir(src):
                    if fn in skip:
                        continue
                    os.makedirs(os.path.join(inc, "android"), exist_ok=True)
                    shutil.copy2(os.path.join(src, fn), os.path.join(inc, "android", fn))
            elif entry in ("EGL", "GLES", "GLES2", "GLES3", "KHR", "SLES", "OMXAL", "jni.h"):
                if os.path.isdir(src):
                    copytree_merge(src, os.path.join(inc, entry))
                else:
                    shutil.copy2(src, os.path.join(inc, entry))

    # ---- stub libraries --------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        report = []
        maps = {
            "libc.so": os.path.join(bionic, "libc", "libc.map.txt"),
            "libm.so": os.path.join(bionic, "libm", "libm.map.txt"),
            "libdl.so": os.path.join(bionic, "libdl", "libdl.map.txt"),
            "libandroid.so": os.path.join(fwbase, "native", "android", "libandroid.map.txt"),
        }
        for lib, path in maps.items():
            syms = parse_map(path, maparch, args.api)
            build_stub(lib, syms, triple, args.api, libdir, tmp)
            report.append(f"{lib}: {len(syms)} symbols (map)")
        for lib in ("liblog.so", "libEGL.so", "libGLESv1_CM.so", "libGLESv2.so",
                    "libGLESv3.so", "libOpenSLES.so", "libz.so", "libjnigraphics.so"):
            syms, level = parse_symbol_lists(platforms, lib, arch_dir, args.api)
            build_stub(lib, syms, triple, args.api, libdir, tmp)
            report.append(f"{lib}: {len(syms)} symbols (android-{level} list)")

        # ---- C runtime objects --------------------------------------------
        common = os.path.join(bionic, "libc", "arch-common", "bionic")
        cflags = [f"--target={triple}{args.api}", "--sysroot=" + args.out, "-fPIC", "-O2",
                  "-I" + os.path.join(bionic, "libc"), "-I" + common,
                  f"-DPLATFORM_SDK_VERSION={args.api}", "-c"]
        objs = {}
        for src in ("crtbegin_so.c", "crtbrand.S", "crtend_so.S", "crtbegin.c", "crtend.S"):
            o = os.path.join(tmp, src + ".o")
            run(["clang"] + cflags + ["-o", o, os.path.join(common, src)])
            objs[src] = o
        o = os.path.join(tmp, "crtbegin_static.o")
        run(["clang"] + cflags + ["-DCRTBEGIN_STATIC", "-o", o, os.path.join(common, "crtbegin.c")])
        objs["crtbegin_static"] = o
        run(["ld.lld", "-r", "-o", os.path.join(libdir, "crtbegin_so.o"),
             objs["crtbegin_so.c"], objs["crtbrand.S"]])
        run(["ld.lld", "-r", "-o", os.path.join(libdir, "crtbegin_dynamic.o"),
             objs["crtbegin.c"], objs["crtbrand.S"]])
        run(["ld.lld", "-r", "-o", os.path.join(libdir, "crtbegin_static.o"),
             objs["crtbegin_static"], objs["crtbrand.S"]])
        shutil.copy2(objs["crtend_so.S"], os.path.join(libdir, "crtend_so.o"))
        shutil.copy2(objs["crtend.S"], os.path.join(libdir, "crtend_android.o"))
    print("\n".join(report))
    print("sysroot ready:", args.out)


if __name__ == "__main__":
    main()
