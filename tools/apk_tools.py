#!/usr/bin/env python3
"""Minimal APK toolchain in pure Python (no Android SDK required).

  * binary XML (AXML) writer + reader          -> AndroidManifest.xml
  * resource table (resources.arsc) writer + reader
  * zip writer with 4-byte alignment of stored entries
  * JAR (v1) signing and APK Signature Scheme v2 signing + verification

Formats follow frameworks/base/libs/androidfw/include/androidfw/ResourceTypes.h
and the APK Signature Scheme v2 description at
https://source.android.com/docs/security/features/apksigning/v2

Only what a NativeActivity game needs is implemented.  Requires the
"cryptography" package for signing.
"""
import base64
import hashlib
import io
import struct
import zipfile
import zlib

# --- chunk types ------------------------------------------------------------
RES_STRING_POOL_TYPE = 0x0001
RES_TABLE_TYPE = 0x0002
RES_XML_TYPE = 0x0003
RES_XML_START_NAMESPACE_TYPE = 0x0100
RES_XML_END_NAMESPACE_TYPE = 0x0101
RES_XML_START_ELEMENT_TYPE = 0x0102
RES_XML_END_ELEMENT_TYPE = 0x0103
RES_XML_RESOURCE_MAP_TYPE = 0x0180
RES_TABLE_PACKAGE_TYPE = 0x0200
RES_TABLE_TYPE_TYPE = 0x0201
RES_TABLE_TYPE_SPEC_TYPE = 0x0202

# Res_value data types
TYPE_REFERENCE = 0x01
TYPE_STRING = 0x03
TYPE_INT_DEC = 0x10
TYPE_INT_HEX = 0x11
TYPE_INT_BOOLEAN = 0x12

NO_INDEX = 0xFFFFFFFF
ANDROID_NS = "http://schemas.android.com/apk/res/android"
RES_TABLE_CONFIG_SIZE = 64


def pad4(b):
    return b + b"\0" * ((4 - len(b) % 4) % 4)


# --- string pool -------------------------------------------------------------
def string_pool(strings):
    """UTF-16 string pool chunk."""
    offsets, data = [], b""
    for s in strings:
        offsets.append(len(data))
        u = s.encode("utf-16-le")
        n = len(u) // 2
        if n > 0x7FFF:
            data += struct.pack("<HH", 0x8000 | (n >> 16), n & 0xFFFF)
        else:
            data += struct.pack("<H", n)
        data += u + b"\0\0"
    data = pad4(data)
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    body = b"".join(struct.pack("<I", o) for o in offsets) + data
    size = header_size + len(body)
    return struct.pack("<HHIIIIII", RES_STRING_POOL_TYPE, header_size, size,
                       len(strings), 0, 0, strings_start, 0) + body


def parse_string_pool(buf, off):
    typ, hsize, size, count, scount, flags, sstart, stystart = struct.unpack_from("<HHIIIIII", buf, off)
    assert typ == RES_STRING_POOL_TYPE, hex(typ)
    utf8 = bool(flags & 0x100)
    res = []
    for i in range(count):
        o = struct.unpack_from("<I", buf, off + hsize + 4 * i)[0]
        p = off + sstart + o
        if utf8:
            n = buf[p]; p += 1
            if n & 0x80: p += 1
            n = buf[p]; p += 1
            if n & 0x80:
                n = ((n & 0x7F) << 8) | buf[p]; p += 1
            res.append(buf[p:p + n].decode("utf-8"))
        else:
            n = struct.unpack_from("<H", buf, p)[0]; p += 2
            if n & 0x8000:
                n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", buf, p)[0]; p += 2
            res.append(buf[p:p + 2 * n].decode("utf-16-le"))
    return res, size


# --- binary XML --------------------------------------------------------------
class Attr:
    def __init__(self, name, value, res_id=None, ns=ANDROID_NS, typ=None):
        self.name, self.value, self.res_id, self.ns = name, value, res_id, ns
        if typ is None:
            if isinstance(value, bool): typ = TYPE_INT_BOOLEAN
            elif isinstance(value, int): typ = TYPE_INT_DEC
            else: typ = TYPE_STRING
        self.typ = typ
        if res_id is None:
            self.ns = ns if ns != ANDROID_NS else None


class Elem:
    def __init__(self, tag, attrs=(), children=()):
        self.tag, self.attrs, self.children = tag, list(attrs), list(children)


def encode_axml(root):
    """Encode an Elem tree (root = <manifest>) to binary XML."""
    attrs_with_id = []
    def walk(e):
        for a in e.attrs:
            if a.res_id is not None and (a.name, a.res_id) not in attrs_with_id:
                attrs_with_id.append((a.name, a.res_id))
        for c in e.children:
            walk(c)
    walk(root)
    # attribute names that map to resource ids come first, in map order
    strings = [n for n, _ in attrs_with_id]
    res_map = [i for _, i in attrs_with_id]
    def sidx(s):
        if s is None:
            return NO_INDEX
        if s not in strings:
            strings.append(s)
        return strings.index(s)
    for s in ("android", ANDROID_NS):
        sidx(s)

    nodes = []
    line = [1]
    def node(typ, ext):
        hdr = struct.pack("<HHIII", typ, 16, 16 + len(ext), line[0], NO_INDEX)
        line[0] += 1
        nodes.append(hdr + ext)

    node(RES_XML_START_NAMESPACE_TYPE, struct.pack("<II", sidx("android"), sidx(ANDROID_NS)))
    def emit(e):
        attrs = sorted(e.attrs, key=lambda a: (a.res_id is None, a.res_id or 0, a.name))
        ab = b""
        for a in attrs:
            ns = sidx(ANDROID_NS) if (a.res_id is not None or a.ns == ANDROID_NS) else NO_INDEX
            name = sidx(a.name)
            if a.typ == TYPE_STRING:
                raw = sidx(a.value); data = raw
            elif a.typ == TYPE_INT_BOOLEAN:
                raw = NO_INDEX; data = 0xFFFFFFFF if a.value else 0
            else:
                raw = NO_INDEX; data = a.value & 0xFFFFFFFF
            ab += struct.pack("<IIIHBBI", ns, name, raw, 8, 0, a.typ, data)
        ext = struct.pack("<IIHHHHHH", NO_INDEX, sidx(e.tag), 20, 20, len(attrs), 0, 0, 0) + ab
        node(RES_XML_START_ELEMENT_TYPE, ext)
        for c in e.children:
            emit(c)
        node(RES_XML_END_ELEMENT_TYPE, struct.pack("<II", NO_INDEX, sidx(e.tag)))
    emit(root)
    node(RES_XML_END_NAMESPACE_TYPE, struct.pack("<II", sidx("android"), sidx(ANDROID_NS)))

    pool = string_pool(strings)
    rmap = struct.pack("<HHI", RES_XML_RESOURCE_MAP_TYPE, 8, 8 + 4 * len(res_map)) + \
        b"".join(struct.pack("<I", i) for i in res_map)
    body = pool + rmap + b"".join(nodes)
    return struct.pack("<HHI", RES_XML_TYPE, 8, 8 + len(body)) + body


def decode_axml(buf):
    """Return a readable XML-ish dump (for verification)."""
    typ, hsize, size = struct.unpack_from("<HHI", buf, 0)
    assert typ == RES_XML_TYPE and size == len(buf), "bad xml header"
    off = hsize
    strings, res_map, out, depth = [], [], [], 0
    while off < size:
        ctyp, chs, csize = struct.unpack_from("<HHI", buf, off)
        assert csize >= 8 and off + csize <= size, "bad chunk"
        if ctyp == RES_STRING_POOL_TYPE:
            strings, _ = parse_string_pool(buf, off)
        elif ctyp == RES_XML_RESOURCE_MAP_TYPE:
            res_map = list(struct.unpack_from("<%dI" % ((csize - 8) // 4), buf, off + 8))
        elif ctyp == RES_XML_START_ELEMENT_TYPE:
            ns, name, astart, asize, acount = struct.unpack_from("<IIHHH", buf, off + chs)
            attrs = []
            for i in range(acount):
                a_ns, a_name, a_raw, vsize, _, vtyp, vdata = struct.unpack_from(
                    "<IIIHBBI", buf, off + chs + astart + i * asize)
                rid = res_map[a_name] if a_name < len(res_map) else None
                pre = "android:" if a_ns != NO_INDEX else ""
                if vtyp == TYPE_STRING: v = '"%s"' % strings[vdata]
                elif vtyp == TYPE_REFERENCE: v = "@0x%08x" % vdata
                elif vtyp == TYPE_INT_BOOLEAN: v = "true" if vdata else "false"
                elif vtyp == TYPE_INT_HEX: v = "0x%x" % vdata
                else: v = str(vdata if vdata < 0x80000000 else vdata - 0x100000000)
                attrs.append("%s%s%s=%s" % (pre, strings[a_name], "(0x%08x)" % rid if rid else "", v))
            out.append("  " * depth + "<%s %s>" % (strings[name], " ".join(attrs)))
            depth += 1
        elif ctyp == RES_XML_END_ELEMENT_TYPE:
            depth -= 1
        off += csize
    assert depth == 0, "unbalanced elements"
    return "\n".join(out)


# --- resources.arsc ------------------------------------------------------------
CONFIG_DENSITY = 0x0100
CONFIG_VERSION = 0x0400
DENSITY_ANY = 0xFFFE


def res_config(density=0, sdk=0):
    """ResTable_config (64 bytes, the size current aapt2 writes).  Bytes past what
    an older platform knows are zero, which every Android version accepts."""
    c = bytearray(RES_TABLE_CONFIG_SIZE)
    struct.pack_into("<I", c, 0, RES_TABLE_CONFIG_SIZE)
    struct.pack_into("<H", c, 14, density)   # screenType.density
    struct.pack_into("<H", c, 24, sdk)       # version.sdkVersion
    return bytes(c)


def encode_arsc(package_id, package_name, types):
    """types: list of (type_name, [entry names], [((density, sdk), entry_index, (vtype, value)), ...])
    String values (TYPE_STRING) are given as str and go to the global string pool."""
    global_strings = []

    def gidx(s):
        if s not in global_strings:
            global_strings.append(s)
        return global_strings.index(s)

    type_names = [t[0] for t in types]
    key_names = []
    for _, entries, _ in types:
        for e in entries:
            if e not in key_names:
                key_names.append(e)

    chunks = b""
    for ti, (tname, entries, values) in enumerate(types):
        tid = ti + 1
        configs = []
        for cfg, _, _ in values:
            if cfg not in configs:
                configs.append(cfg)
        # spec flags: which configuration axes an entry varies over (like aapt2:
        # the union of every qualifier used by any of the entry's configs)
        flags = [0] * len(entries)
        for (density, sdk), ei, _ in values:
            if density:
                flags[ei] |= CONFIG_DENSITY
            if sdk:
                flags[ei] |= CONFIG_VERSION
        spec = struct.pack("<HHIBBHI", RES_TABLE_TYPE_SPEC_TYPE, 16, 16 + 4 * len(entries),
                           tid, 0, len(configs), len(entries)) + b"".join(struct.pack("<I", f) for f in flags)
        chunks += spec
        for cfg in configs:
            cfg_bytes = res_config(*cfg)
            by_entry = {ei: v for c, ei, v in values if c == cfg}
            offsets, data = [], b""
            for ei, ename in enumerate(entries):
                if ei not in by_entry:
                    offsets.append(NO_INDEX)
                    continue
                vtyp, v = by_entry[ei]
                if vtyp == TYPE_STRING:
                    v = gidx(v)
                offsets.append(len(data))
                data += struct.pack("<HHI", 8, 0, key_names.index(ename))
                data += struct.pack("<HBBI", 8, 0, vtyp, v & 0xFFFFFFFF)
            header_size = 20 + len(cfg_bytes)
            entries_start = header_size + 4 * len(entries)
            tchunk = struct.pack("<HHIBBHII", RES_TABLE_TYPE_TYPE, header_size,
                                 entries_start + len(data), tid, 0, 0, len(entries), entries_start) + cfg_bytes
            tchunk += b"".join(struct.pack("<I", o) for o in offsets) + data
            chunks += tchunk

    type_pool = string_pool(type_names)
    key_pool = string_pool(key_names)
    name16 = package_name.encode("utf-16-le")[:254]
    name16 += b"\0" * (256 - len(name16))
    pkg_header_size = 288
    pkg_body = type_pool + key_pool + chunks
    pkg = struct.pack("<HHII", RES_TABLE_PACKAGE_TYPE, pkg_header_size, pkg_header_size + len(pkg_body),
                      package_id) + name16 + struct.pack(
        "<IIIII", pkg_header_size, len(type_names), pkg_header_size + len(type_pool),
        len(key_names), 0) + pkg_body
    gpool = string_pool(global_strings)
    body = gpool + pkg
    return struct.pack("<HHII", RES_TABLE_TYPE, 12, 12 + len(body), 1) + body


def decode_arsc(buf):
    typ, hs, size, pcount = struct.unpack_from("<HHII", buf, 0)
    assert typ == RES_TABLE_TYPE and size == len(buf) and pcount == 1
    off = hs
    gstrings, gsize = parse_string_pool(buf, off)
    off += gsize
    ptyp, phs, psize, pid = struct.unpack_from("<HHII", buf, off)
    assert ptyp == RES_TABLE_PACKAGE_TYPE
    name = buf[off + 12:off + 12 + 256].decode("utf-16-le").rstrip("\0")
    tstr_off, _, kstr_off, _, _ = struct.unpack_from("<IIIII", buf, off + 12 + 256)
    tnames, _ = parse_string_pool(buf, off + tstr_off)
    knames, _ = parse_string_pool(buf, off + kstr_off)
    out = ["package 0x%02x %s" % (pid, name)]
    p = off + phs
    end = off + psize
    while p < end:
        ctyp, chs, csize = struct.unpack_from("<HHI", buf, p)
        if ctyp == RES_TABLE_TYPE_TYPE:
            tid, flags, _, count, estart = struct.unpack_from("<BBHII", buf, p + 8)
            cfg_size = struct.unpack_from("<I", buf, p + 20)[0]
            density = struct.unpack_from("<H", buf, p + 20 + 14)[0]
            sdk = struct.unpack_from("<H", buf, p + 20 + 24)[0]
            for ei in range(count):
                o = struct.unpack_from("<I", buf, p + chs + 4 * ei)[0]
                if o == NO_INDEX:
                    continue
                esize, eflags, key = struct.unpack_from("<HHI", buf, p + estart + o)
                vsize, _, vtyp, vdata = struct.unpack_from("<HBBI", buf, p + estart + o + esize)
                val = gstrings[vdata] if vtyp == TYPE_STRING else hex(vdata)
                out.append("  0x%02x%02x%04x %s/%s density=%d sdk=%d cfgsize=%d -> %s" % (
                    pid, tid, ei, tnames[tid - 1], knames[key], density, sdk, cfg_size, val))
        elif ctyp == RES_TABLE_TYPE_SPEC_TYPE:
            tid, _, tcount, count = struct.unpack_from("<BBHI", buf, p + 8)
            fl = struct.unpack_from("<%dI" % count, buf, p + chs)
            out.append(" spec %s: %d entries, %d configs, flags %s" % (
                tnames[tid - 1], count, tcount, " ".join("0x%x" % f for f in fl)))
        p += csize
    return "\n".join(out)


# --- zip writing ---------------------------------------------------------------
class AlignedZip:
    """Writes a zip where STORED entries start on 4-byte boundaries (zipalign)."""

    def __init__(self):
        self.buf = io.BytesIO()
        self.entries = []

    def add(self, name, data, compress=True, align=4):
        name_b = name.encode("utf-8")
        crc = zlib.crc32(data) & 0xFFFFFFFF
        if compress:
            c = zlib.compressobj(9, zlib.DEFLATED, -15)
            payload = c.compress(data) + c.flush()
            method = 8
        else:
            payload = data
            method = 0
        offset = self.buf.tell()
        extra = b""
        if method == 0 and align > 1:
            data_start = offset + 30 + len(name_b)
            padlen = (align - data_start % align) % align
            extra = b"\0" * padlen
        # fixed DOS time 2008-01-01 00:00 (like apksigner) keeps builds reproducible
        dostime, dosdate = 0, (28 << 9) | (1 << 5) | 1
        hdr = struct.pack("<IHHHHHIIIHH", 0x04034b50, 20 if method == 8 else 10, 0x0800, method,
                          dostime, dosdate, crc, len(payload), len(data), len(name_b), len(extra))
        self.buf.write(hdr + name_b + extra + payload)
        self.entries.append((name_b, method, crc, len(payload), len(data), offset, dostime, dosdate))

    def finish(self):
        cd_start = self.buf.tell()
        cd = b""
        for name_b, method, crc, csize, usize, offset, t, d in self.entries:
            cd += struct.pack("<IHHHHHHIIIHHHHHII", 0x02014b50, 20, 20 if method == 8 else 10,
                              0x0800, method, t, d, crc, csize, usize, len(name_b), 0, 0, 0, 0,
                              0, offset) + name_b
        eocd = struct.pack("<IHHHHIIH", 0x06054b50, 0, 0, len(self.entries), len(self.entries),
                           len(cd), cd_start, 0)
        return self.buf.getvalue() + cd + eocd


# --- signing --------------------------------------------------------------------
def make_key_and_cert(common_name="Scorched3D Mobile", years=30):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    import datetime
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Scorched3D Android port")])
    now = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=365 * years))
            .sign(key, hashes.SHA256()))
    return key, cert


def _mf_line(text):
    """JAR manifest lines are limited to 72 bytes; continue with a space."""
    b = text.encode("utf-8")
    out = [b[:72]]
    b = b[72:]
    while b:
        out.append(b" " + b[:71])
        b = b[71:]
    return b"\r\n".join(out) + b"\r\n"


def jar_sign_entries(files, key, cert):
    """files: list of (name, data).  Returns [(name, data)] for META-INF."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.serialization import pkcs7
    main = _mf_line("Manifest-Version: 1.0") + _mf_line("Created-By: s3d-apk-tools") + b"\r\n"
    sections = []
    for name, data in files:
        sec = _mf_line("Name: " + name) + _mf_line(
            "SHA-256-Digest: " + base64.b64encode(hashlib.sha256(data).digest()).decode()) + b"\r\n"
        sections.append((name, sec))
    mf = main + b"".join(s for _, s in sections)
    sf = (_mf_line("Signature-Version: 1.0") + _mf_line("Created-By: s3d-apk-tools") +
          _mf_line("SHA-256-Digest-Manifest: " + base64.b64encode(hashlib.sha256(mf).digest()).decode()) +
          _mf_line("SHA-256-Digest-Manifest-Main-Attributes: " +
                   base64.b64encode(hashlib.sha256(main).digest()).decode()) +
          _mf_line("X-Android-APK-Signed: 2") + b"\r\n")
    for name, sec in sections:
        sf += _mf_line("Name: " + name) + _mf_line(
            "SHA-256-Digest: " + base64.b64encode(hashlib.sha256(sec).digest()).decode()) + b"\r\n"
    rsa_block = (pkcs7.PKCS7SignatureBuilder().set_data(sf)
                 .add_signer(cert, key, hashes.SHA256())
                 .sign(serialization.Encoding.DER,
                       [pkcs7.PKCS7Options.DetachedSignature, pkcs7.PKCS7Options.NoCapabilities]))
    return [("META-INF/MANIFEST.MF", mf), ("META-INF/CERT.SF", sf), ("META-INF/CERT.RSA", rsa_block)]


APK_SIG_BLOCK_MAGIC = b"APK Sig Block 42"
V2_BLOCK_ID = 0x7109871A
SIG_RSA_PKCS1_SHA256 = 0x0103


def _lp(b):
    return struct.pack("<I", len(b)) + b


def _find_eocd(apk):
    for i in range(len(apk) - 22, max(-1, len(apk) - 22 - 65536), -1):
        if apk[i:i + 4] == b"PK\x05\x06":
            return i
    raise ValueError("no EOCD")


def _chunked_digest(sections):
    digests = []
    for sec in sections:
        for i in range(0, len(sec), 1 << 20):
            chunk = sec[i:i + (1 << 20)]
            digests.append(hashlib.sha256(b"\xa5" + struct.pack("<I", len(chunk)) + chunk).digest())
    return hashlib.sha256(b"\x5a" + struct.pack("<I", len(digests)) + b"".join(digests)).digest()


def v2_sign(apk, key, cert):
    """Insert an APK Signature Scheme v2 block into an (aligned, v1-signed) zip."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    eocd_off = _find_eocd(apk)
    cd_off = struct.unpack_from("<I", apk, eocd_off + 16)[0]
    cd_size = struct.unpack_from("<I", apk, eocd_off + 12)[0]
    assert cd_off + cd_size == eocd_off, "zip has data between central directory and EOCD"
    contents, cd, eocd = apk[:cd_off], apk[cd_off:eocd_off], apk[eocd_off:]
    # the EOCD's central directory offset is digested as the offset of the signing block
    eocd_for_digest = bytearray(eocd)
    struct.pack_into("<I", eocd_for_digest, 16, cd_off)
    digest = _chunked_digest([contents, cd, bytes(eocd_for_digest)])

    cert_der = cert.public_bytes(serialization.Encoding.DER)
    signed_data = (_lp(_lp(struct.pack("<I", SIG_RSA_PKCS1_SHA256) + _lp(digest))) +
                   _lp(_lp(cert_der)) + _lp(b""))
    signature = key.sign(signed_data, padding.PKCS1v15(), hashes.SHA256())
    pubkey = key.public_key().public_bytes(serialization.Encoding.DER,
                                           serialization.PublicFormat.SubjectPublicKeyInfo)
    signer = _lp(signed_data) + _lp(_lp(struct.pack("<I", SIG_RSA_PKCS1_SHA256) + _lp(signature))) + _lp(pubkey)
    v2_value = _lp(_lp(signer))
    pair = struct.pack("<QI", 4 + len(v2_value), V2_BLOCK_ID) + v2_value
    block_size = len(pair) + 8 + 16
    block = struct.pack("<Q", block_size) + pair + struct.pack("<Q", block_size) + APK_SIG_BLOCK_MAGIC
    new_eocd = bytearray(eocd)
    struct.pack_into("<I", new_eocd, 16, cd_off + len(block))
    return contents + block + cd + bytes(new_eocd)


def v2_verify(apk):
    """Independent re-implementation of the v2 verification steps.
    Returns the signer certificate (DER) or raises."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    eocd_off = _find_eocd(apk)
    cd_off = struct.unpack_from("<I", apk, eocd_off + 16)[0]
    if apk[cd_off - 16:cd_off] != APK_SIG_BLOCK_MAGIC:
        raise ValueError("no APK signing block")
    size_footer = struct.unpack_from("<Q", apk, cd_off - 24)[0]
    block_off = cd_off - size_footer - 8
    size_header = struct.unpack_from("<Q", apk, block_off)[0]
    if size_header != size_footer:
        raise ValueError("signing block sizes differ")
    p, end, v2 = block_off + 8, cd_off - 24, None
    while p < end:
        ln, pid = struct.unpack_from("<QI", apk, p)
        if pid == V2_BLOCK_ID:
            v2 = apk[p + 12:p + 8 + ln]
        p += 8 + ln
    if v2 is None:
        raise ValueError("no v2 signature")

    def take(b, o):
        n = struct.unpack_from("<I", b, o)[0]
        return b[o + 4:o + 4 + n], o + 4 + n

    signers, _ = take(v2, 0)
    signer, _ = take(signers, 0)
    signed_data, o = take(signer, 0)
    sigs, o = take(signer, o)
    pubkey_der, o = take(signer, o)
    sig_entry, _ = take(sigs, 0)
    alg = struct.unpack_from("<I", sig_entry, 0)[0]
    sig, _ = take(sig_entry, 4)
    if alg != SIG_RSA_PKCS1_SHA256:
        raise ValueError("unexpected algorithm %x" % alg)
    pub = serialization.load_der_public_key(pubkey_der)
    pub.verify(sig, signed_data, padding.PKCS1v15(), hashes.SHA256())
    digests, o = take(signed_data, 0)
    certs, o = take(signed_data, o)
    dig_entry, _ = take(digests, 0)
    dalg = struct.unpack_from("<I", dig_entry, 0)[0]
    digest, _ = take(dig_entry, 4)
    cert_der, _ = take(certs, 0)
    cert = x509.load_der_x509_certificate(cert_der)
    if cert.public_key().public_bytes(serialization.Encoding.DER,
                                      serialization.PublicFormat.SubjectPublicKeyInfo) != pubkey_der:
        raise ValueError("certificate does not match public key")
    if dalg != alg:
        raise ValueError("digest algorithm mismatch")
    eocd_for_digest = bytearray(apk[eocd_off:])
    struct.pack_into("<I", eocd_for_digest, 16, block_off)
    actual = _chunked_digest([apk[:block_off], apk[cd_off:eocd_off], bytes(eocd_for_digest)])
    if actual != digest:
        raise ValueError("content digest mismatch")
    return cert_der
