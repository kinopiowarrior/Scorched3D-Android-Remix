#!/usr/bin/env python3
"""Package the Scorched3D Android port into a signed APK without the Android SDK.

usage:
  build_apk.py --lib libscorched3d.so --game <scorched3d checkout> --keydir <dir>
               --out Scorched3D.apk [--version-code N] [--version-name S]

The key in --keydir (key.pem + cert.pem) is created on first use.  Keep it:
Android only installs an update over an existing install when it is signed with
the same key.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apk_tools as T  # noqa: E402
from apk_tools import Attr, Elem  # noqa: E402

PACKAGE = "io.github.scorched3d.mobile"
APP_NAME = "Scorched 3D"

# framework attribute ids (frameworks/base/core/res/res/values/public-final.xml)
A = {
    "theme": 0x01010000, "label": 0x01010001, "icon": 0x01010002, "name": 0x01010003,
    "hasCode": 0x0101000c, "exported": 0x01010010, "launchMode": 0x0101001d,
    "screenOrientation": 0x0101001e, "configChanges": 0x0101001f, "value": 0x01010024,
    "drawable": 0x01010199, "minSdkVersion": 0x0101020c, "versionCode": 0x0101021b,
    "versionName": 0x0101021c, "targetSdkVersion": 0x01010270, "allowBackup": 0x01010280,
    "glEsVersion": 0x01010281, "required": 0x0101028e, "isGame": 0x010103f4,
    "extractNativeLibs": 0x010104ea, "resizeableActivity": 0x010104f6,
    "appCategory": 0x01010545, "maxSdkVersion": 0x01010271, "usesPermissionFlags": 0x01010644,
}
NEVER_FOR_LOCATION = 0x00010000
THEME_NO_TITLE_FULLSCREEN = 0x01030007
# fullUser: turns with the phone when auto-rotate is on (the game's
# "Screen orientation" setting narrows it down at start-up)
FULL_USER = 13
SINGLE_TASK = 2
APP_CATEGORY_GAME = 0
CONFIG_CHANGES = (0x0001 | 0x0002 | 0x0004 | 0x0008 | 0x0010 | 0x0020 | 0x0040 | 0x0080 |
                  0x0100 | 0x0200 | 0x0400 | 0x0800 | 0x1000 | 0x2000 | 0x4000 | 0x40000000)
# mcc mnc locale touchscreen keyboard keyboardHidden navigation orientation
# screenLayout uiMode screenSize smallestScreenSize density layoutDirection colorMode fontScale

DENSITIES = [("mdpi", 160), ("hdpi", 240), ("xhdpi", 320), ("xxhdpi", 480), ("xxxhdpi", 640)]
STORE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".ogg", ".mp3", ".zip"}
EXCLUDE = {"data/lang/lang_undefined.resource"}   # written by the game at run time
# The Apocalypse mod's own folder: the app had the mod as its second game up to version 23; since version 24
# every game is the classic game, which has what it uses of the mod in its own data.  The folder stays in the
# source (the copies were made from it: tools/import_apoc_*.py) and out of the app.  tools/removed_files.txt
# lists its files, so that a phone that had version 23 loses them.
EXCLUDE_DIRS = ("data/globalmods/apoc/",)


def a(name, value, typ=None):
    return Attr(name, value, A[name], typ=typ)


def manifest(version_code, version_name, ids):
    activity = Elem("activity", [
        a("theme", THEME_NO_TITLE_FULLSCREEN, T.TYPE_REFERENCE),
        a("label", ids["string/app_name"], T.TYPE_REFERENCE),
        a("name", "android.app.NativeActivity"),
        a("exported", True),
        a("launchMode", SINGLE_TASK),
        a("screenOrientation", FULL_USER),
        a("configChanges", CONFIG_CHANGES, T.TYPE_INT_HEX),
        a("resizeableActivity", False),
    ], [
        Elem("meta-data", [a("name", "android.app.lib_name"), a("value", "scorched3d")]),
        Elem("intent-filter", [], [
            Elem("action", [a("name", "android.intent.action.MAIN")]),
            Elem("category", [a("name", "android.intent.category.LAUNCHER")]),
        ]),
    ])
    application = Elem("application", [
        a("label", ids["string/app_name"], T.TYPE_REFERENCE),
        a("icon", ids["mipmap/ic_launcher"], T.TYPE_REFERENCE),
        a("hasCode", False),
        a("allowBackup", False),
        a("isGame", True),
        a("extractNativeLibs", True),
        a("appCategory", APP_CATEGORY_GAME),
    ], [activity])
    return Elem("manifest", [
        a("versionCode", version_code),
        a("versionName", version_name),
        Attr("package", PACKAGE, None),
    ], [
        Elem("uses-sdk", [a("minSdkVersion", 24), a("targetSdkVersion", 34)]),
        Elem("uses-feature", [a("glEsVersion", 0x00020000, T.TYPE_INT_HEX), a("required", True)]),
        Elem("uses-feature", [a("name", "android.hardware.touchscreen"), a("required", False)]),
        # playing with phones nearby: Bluetooth, Wi-Fi Direct and Wi-Fi
        # (neither is required to install the game)
        Elem("uses-feature", [a("name", "android.hardware.bluetooth"), a("required", False)]),
        Elem("uses-feature", [a("name", "android.hardware.wifi"), a("required", False)]),
        Elem("uses-feature", [a("name", "android.hardware.wifi.direct"), a("required", False)]),
        Elem("uses-permission", [a("name", "android.permission.INTERNET")]),
        Elem("uses-permission", [a("name", "android.permission.VIBRATE")]),
        Elem("uses-permission", [a("name", "android.permission.ACCESS_NETWORK_STATE")]),
        Elem("uses-permission", [a("name", "android.permission.ACCESS_WIFI_STATE")]),
        Elem("uses-permission", [a("name", "android.permission.CHANGE_WIFI_STATE")]),
        Elem("uses-permission", [a("name", "android.permission.CHANGE_WIFI_MULTICAST_STATE")]),
        # Android 6-11: Bluetooth at install time; finding devices (Bluetooth
        # search, Wi-Fi Direct peers) needs the location permission up to 12L
        Elem("uses-permission", [a("name", "android.permission.BLUETOOTH"), a("maxSdkVersion", 30)]),
        Elem("uses-permission", [a("name", "android.permission.BLUETOOTH_ADMIN"), a("maxSdkVersion", 30)]),
        Elem("uses-permission", [a("name", "android.permission.ACCESS_FINE_LOCATION"), a("maxSdkVersion", 32)]),
        Elem("uses-permission", [a("name", "android.permission.ACCESS_COARSE_LOCATION"), a("maxSdkVersion", 32)]),
        # Android 12+: "Nearby devices" (never used to find where the phone is)
        Elem("uses-permission", [a("name", "android.permission.BLUETOOTH_CONNECT")]),
        Elem("uses-permission", [a("name", "android.permission.BLUETOOTH_SCAN"),
                                 a("usesPermissionFlags", NEVER_FOR_LOCATION, T.TYPE_INT_HEX)]),
        Elem("uses-permission", [a("name", "android.permission.BLUETOOTH_ADVERTISE")]),
        Elem("uses-permission", [a("name", "android.permission.NEARBY_WIFI_DEVICES"),
                                 a("usesPermissionFlags", NEVER_FOR_LOCATION, T.TYPE_INT_HEX)]),
        application,
    ])


def adaptive_icon(ids):
    return Elem("adaptive-icon", [], [
        Elem("background", [a("drawable", ids["mipmap/ic_launcher_background"], T.TYPE_REFERENCE)]),
        Elem("foreground", [a("drawable", ids["mipmap/ic_launcher_foreground"], T.TYPE_REFERENCE)]),
        Elem("monochrome", [a("drawable", ids["mipmap/ic_launcher_monochrome"], T.TYPE_REFERENCE)]),
    ])


def resources(icon_files):
    """Returns (arsc bytes, ids, files) - files maps apk path -> bytes."""
    mip_entries = ["ic_launcher", "ic_launcher_background", "ic_launcher_foreground", "ic_launcher_monochrome"]
    ids = {"mipmap/" + n: 0x7f010000 | i for i, n in enumerate(mip_entries)}
    ids["string/app_name"] = 0x7f020000
    files, values = {}, []
    for bucket, dpi in DENSITIES:
        for ei, n in enumerate(mip_entries):
            path = "res/mipmap-%s-v4/%s.png" % (bucket, n)
            files[path] = icon_files[(bucket, n)]
            values.append(((dpi, 4), ei, (T.TYPE_STRING, path)))
    xml_path = "res/mipmap-anydpi-v26/ic_launcher.xml"
    files[xml_path] = T.encode_axml(adaptive_icon(ids))
    values.append(((T.DENSITY_ANY, 26), 0, (T.TYPE_STRING, xml_path)))
    arsc = T.encode_arsc(0x7f, PACKAGE, [
        ("mipmap", mip_entries, values),
        ("string", ["app_name"], [((0, 0), 0, (T.TYPE_STRING, APP_NAME))]),
    ])
    return arsc, ids, files


def game_assets(game_dir):
    out = []
    data = os.path.join(game_dir, "data")
    for root, dirs, files in os.walk(data):
        dirs.sort()
        for f in sorted(files):
            full = os.path.join(root, f)
            rel = os.path.relpath(full, game_dir).replace(os.sep, "/")
            if rel in EXCLUDE or rel.startswith(EXCLUDE_DIRS):
                continue
            rel.encode("ascii")  # asset names must be plain ASCII (manifest lines, AAssetManager)
            # (A blank inside a name is all right since version 26 - the Toy Box mod's lands have "maya pyramid.bmp"
            # and a folder "8 bit are enought": a line of the list is "<path> <size>" and is cut at its LAST blank
            # (android_backend.c: extract_assets), and an APK's asset may have blanks in its name.  A name that
            # begins or ends with one, or two in a row, would not come back from that list as it went in.)
            parts = rel.split("/")
            if "\n" in rel or "  " in rel or any(part != part.strip() or not part for part in parts):
                raise SystemExit("unsupported asset name: %r" % rel)
            with open(full, "rb") as fh:
                out.append((rel, fh.read()))
    return out


def load_or_create_key(keydir):
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    kp, cp = os.path.join(keydir, "key.pem"), os.path.join(keydir, "cert.pem")
    if os.path.exists(kp) and os.path.exists(cp):
        key = serialization.load_pem_private_key(open(kp, "rb").read(), None)
        cert = x509.load_pem_x509_certificate(open(cp, "rb").read())
        return key, cert
    os.makedirs(keydir, exist_ok=True)
    key, cert = T.make_key_and_cert()
    with open(kp, "wb") as f:
        f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                  serialization.NoEncryption()))
    os.chmod(kp, 0o600)
    with open(cp, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    print("created new signing key in", keydir)
    return key, cert


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--keydir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--icons", help="directory from make_icons.py (generated when omitted)")
    ap.add_argument("--version-code", type=int, default=29)
    ap.add_argument("--version-name", default="44.3-mobile.29")
    ap.add_argument("--removed", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "removed_files.txt"),
                    help="list of asset paths earlier versions had and this one has not")
    args = ap.parse_args()

    icons_dir = args.icons
    if not icons_dir:
        icons_dir = tempfile.mkdtemp(prefix="s3d-icons-")
        subprocess.check_call([sys.executable, os.path.join(os.path.dirname(__file__), "make_icons.py"), icons_dir])
    icon_files = {}
    for bucket, _ in DENSITIES:
        for n in ("ic_launcher", "ic_launcher_background", "ic_launcher_foreground", "ic_launcher_monochrome"):
            with open(os.path.join(icons_dir, bucket, n + ".png"), "rb") as f:
                icon_files[(bucket, n)] = f.read()

    arsc, ids, res_files = resources(icon_files)
    man = T.encode_axml(manifest(args.version_code, args.version_name, ids))
    with open(args.lib, "rb") as f:
        lib = f.read()

    assets = game_assets(args.game)
    h = hashlib.sha256()
    for name, data in assets:
        h.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    version = "%s-%d-%s" % (args.version_name, args.version_code, h.hexdigest()[:16])
    listing = "".join("%s %d\n" % (n, len(d)) for n, d in assets).encode()
    total = sum(len(d) for _, d in assets)

    # (name, data, compress)
    entries = [("AndroidManifest.xml", man, True), ("resources.arsc", arsc, False)]
    for path in sorted(res_files):
        entries.append((path, res_files[path], not path.endswith(".png")))
    entries.append(("lib/arm64-v8a/libscorched3d.so", lib, True))
    entries.append(("assets/s3d_version.txt", version.encode(), True))
    entries.append(("assets/s3d_files.txt", listing, True))
    # (what earlier versions unpacked and this one no longer has: deleted
    # when this version's data is unpacked over theirs)
    removed = []
    if args.removed and os.path.exists(args.removed):
        have = set(n for n, _ in assets)
        for line in open(args.removed, encoding="ascii"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line in have:
                raise SystemExit("listed as removed but still there: %s" % line)
            if line.startswith("/") or ".." in line or " " in line:
                raise SystemExit("unsupported path in %s: %r" % (args.removed, line))
            removed.append(line)
    entries.append(("assets/s3d_removed.txt", "".join(l + "\n" for l in removed).encode(), True))
    for name, data in assets:
        ext = os.path.splitext(name)[1].lower()
        entries.append(("assets/" + name, data, ext not in STORE_EXT))

    key, cert = load_or_create_key(args.keydir)
    meta = T.jar_sign_entries([(n, d) for n, d, _ in entries], key, cert)

    z = T.AlignedZip()
    for n, d in meta:
        z.add(n, d, compress=True)
    for n, d, c in entries:
        z.add(n, d, compress=c)
    apk = T.v2_sign(z.finish(), key, cert)
    with open(args.out, "wb") as f:
        f.write(apk)
    print("wrote %s: %.1f MB, %d entries, %d game files (%.1f MB uncompressed), data version %s" % (
        args.out, len(apk) / 1e6, len(entries) + len(meta), len(assets), total / 1e6, version))


if __name__ == "__main__":
    main()
