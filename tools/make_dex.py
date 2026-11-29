#!/usr/bin/env python3
"""Writes the tiny DEX file the Android backend loads at run time.

The APK has no Java code (a NativeActivity), but some Android APIs only talk
back through Java objects: Wi-Fi Direct through listener interfaces, a
Bluetooth search through a BroadcastReceiver, the on-screen keyboard through
a text editor view and its InputConnection.  Classes whose callback methods
are native (registered by platform/android/android_net.c) do:

  public class org.scorched3d.NativeHandler implements java.lang.reflect.InvocationHandler {
      public long tag;
      public NativeHandler() { super(); }
      public native Object invoke(Object proxy, java.lang.reflect.Method m, Object[] args);
  }
  public class org.scorched3d.NativeReceiver extends android.content.BroadcastReceiver {
      public long tag;
      public NativeReceiver() { super(); }
      public native void onReceive(android.content.Context c, android.content.Intent i);
  }
  public class org.scorched3d.NativeTextView extends android.view.View {
      public NativeTextView(android.content.Context c) { super(c); }
      public native boolean onCheckIsTextEditor();
      public native android.view.inputmethod.InputConnection onCreateInputConnection(
          android.view.inputmethod.EditorInfo info);
  }
  public class org.scorched3d.NativeInputConnection
          extends android.view.inputmethod.BaseInputConnection {
      public NativeInputConnection(android.view.View v, boolean fullEditor) { super(v, fullEditor); }
      public native boolean commitText(CharSequence text, int newCursorPosition);
      public native boolean setComposingText(CharSequence text, int newCursorPosition);
      public native boolean finishComposingText();
      public native boolean deleteSurroundingText(int before, int after);
      public native boolean deleteSurroundingTextInCodePoints(int before, int after);
      public native boolean sendKeyEvent(android.view.KeyEvent event);
      public native boolean performEditorAction(int action);
  }

(java.lang.reflect.Proxy turns a NativeHandler into any listener interface.)
A constructor only passes its arguments on to the super class constructor.
The first two classes are one DEX (s3d_helper_dex), the keyboard's two a
second one (s3d_text_dex), loaded separately.

  make_dex.py helper.dex [header.h [text.dex]]
The DEX format (version 035) is written directly, following
https://source.android.com/docs/core/runtime/dex-format - every section,
the map list and both checksums.

  make_dex.py out.dex [out.h]     (the .h holds the bytes as a C array)
"""
import hashlib
import struct
import sys
import zlib

NO_INDEX = 0xFFFFFFFF
ACC_PUBLIC, ACC_NATIVE, ACC_CONSTRUCTOR = 0x1, 0x100, 0x10000

CLASSES = [
    {
        'name': 'Lorg/scorched3d/NativeHandler;',
        'super': 'Ljava/lang/Object;',
        'interfaces': ['Ljava/lang/reflect/InvocationHandler;'],
        'fields': [('tag', 'J')],
        'native': [('invoke', 'Ljava/lang/Object;',
                    ['Ljava/lang/Object;', 'Ljava/lang/reflect/Method;', '[Ljava/lang/Object;'])],
    },
    {
        'name': 'Lorg/scorched3d/NativeReceiver;',
        'super': 'Landroid/content/BroadcastReceiver;',
        'interfaces': [],
        'fields': [('tag', 'J')],
        'native': [('onReceive', 'V', ['Landroid/content/Context;', 'Landroid/content/Intent;'])],
    },
]

# the on-screen keyboard's classes: a DEX of their own, so that a phone that
# will not take them still has the two above (Wi-Fi Direct, Bluetooth search)
TEXT_CLASSES = [
    {
        'name': 'Lorg/scorched3d/NativeTextView;',
        'super': 'Landroid/view/View;',
        'ctor': ['Landroid/content/Context;'],
        'interfaces': [],
        'fields': [],
        'native': [('onCheckIsTextEditor', 'Z', []),
                   ('onCreateInputConnection', 'Landroid/view/inputmethod/InputConnection;',
                    ['Landroid/view/inputmethod/EditorInfo;'])],
    },
    {
        'name': 'Lorg/scorched3d/NativeInputConnection;',
        'super': 'Landroid/view/inputmethod/BaseInputConnection;',
        'ctor': ['Landroid/view/View;', 'Z'],
        'interfaces': [],
        'fields': [],
        'native': [('commitText', 'Z', ['Ljava/lang/CharSequence;', 'I']),
                   ('setComposingText', 'Z', ['Ljava/lang/CharSequence;', 'I']),
                   ('finishComposingText', 'Z', []),
                   ('deleteSurroundingText', 'Z', ['I', 'I']),
                   ('deleteSurroundingTextInCodePoints', 'Z', ['I', 'I']),
                   ('sendKeyEvent', 'Z', ['Landroid/view/KeyEvent;']),
                   ('performEditorAction', 'Z', ['I'])],
    },
]


def uleb(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def shorty_char(t):
    return 'L' if t[0] in 'L[' else t


def mutf8(s):
    # only ASCII names here: MUTF-8 is the same bytes
    assert all(0 < ord(c) < 0x80 for c in s)
    return s.encode('ascii')


def build(CLASSES):
    # ---- collect the ids --------------------------------------------------
    protos = set()   # (return, (params...))
    methods = set()  # (class, name, proto)
    fields = set()   # (class, name, type)
    types = set()
    strings = set()

    def proto_of(ret, params):
        p = (ret, tuple(params))
        protos.add(p)
        types.add(ret)
        types.update(params)
        strings.add(shorty_char(ret) + ''.join(shorty_char(x) for x in params))
        return p

    for c in CLASSES:
        types.update([c['name'], c['super']] + c['interfaces'])
        init = proto_of('V', c.get('ctor', []))
        methods.add((c['name'], '<init>', init))
        methods.add((c['super'], '<init>', init))  # super(...) call
        for (n, ret, params) in c['native']:
            methods.add((c['name'], n, proto_of(ret, params)))
        for (n, t) in c['fields']:
            fields.add((c['name'], n, t))
            types.add(t)
    for (cl, n, p) in methods:
        strings.add(n)
    for (cl, n, t) in fields:
        strings.add(n)
    strings.update(types)

    # sorted as the format wants: strings by their (UTF-16) contents, the rest
    # by the indices they refer to
    strings = sorted(strings)
    sidx = {s: i for i, s in enumerate(strings)}
    types = sorted(types, key=lambda t: sidx[t])
    tidx = {t: i for i, t in enumerate(types)}
    protos = sorted(protos, key=lambda p: (tidx[p[0]], [tidx[x] for x in p[1]]))
    pidx = {p: i for i, p in enumerate(protos)}
    fields = sorted(fields, key=lambda f: (tidx[f[0]], sidx[f[1]], tidx[f[2]]))
    fidx = {f: i for i, f in enumerate(fields)}
    methods = sorted(methods, key=lambda m: (tidx[m[0]], sidx[m[1]], pidx[m[2]]))
    midx = {m: i for i, m in enumerate(methods)}

    # ---- layout -------------------------------------------------------------
    HEADER = 0x70
    off = HEADER
    string_ids_off = off; off += 4 * len(strings)
    type_ids_off = off; off += 4 * len(types)
    proto_ids_off = off; off += 12 * len(protos)
    field_ids_off = off; off += 8 * len(fields)
    method_ids_off = off; off += 8 * len(methods)
    class_defs_off = off; off += 32 * len(CLASSES)
    data_off = off  # (already 4-aligned)

    data = bytearray()

    def here():
        return data_off + len(data)

    def align4():
        while len(data) % 4:
            data.append(0)

    # code items: the constructors, "invoke-direct {v0, ...}, super.<init>(...)V;
    # return-void" - `this` and the arguments are the last (here: all) registers
    def wide(t):
        return t in ('J', 'D')

    code_offs = {}
    for c in CLASSES:
        align4()
        code_offs[c['name']] = here()
        params = c.get('ctor', [])
        assert not any(wide(t) for t in params)
        nregs = 1 + len(params)
        assert nregs <= 5
        sup = midx[(c['super'], '<init>', ('V', tuple(params)))]
        regs = list(range(nregs)) + [0] * (5 - nregs)  # C, D, E, F, G
        insns = [(nregs << 12) | (regs[4] << 8) | 0x70, sup,
                 regs[0] | (regs[1] << 4) | (regs[2] << 8) | (regs[3] << 12), 0x000E]
        data += struct.pack('<HHHHII', nregs, nregs, nregs, 0, 0, len(insns))
        data += struct.pack('<%dH' % len(insns), *insns)
    code_count = len(CLASSES)
    code_start = code_offs[CLASSES[0]['name']]

    # type lists: proto parameters and interface lists (each distinct list once)
    lists = []
    for p in protos:
        if p[1] and p[1] not in lists:
            lists.append(p[1])
    for c in CLASSES:
        t = tuple(c['interfaces'])
        if t and t not in lists:
            lists.append(t)
    list_offs = {}
    align4()
    type_list_start = here()
    for l in lists:
        align4()
        list_offs[l] = here()
        data += struct.pack('<I', len(l))
        data += struct.pack('<%dH' % len(l), *[tidx[t] for t in l])
    align4()

    # string data
    string_data_start = here()
    string_offs = []
    for s in strings:
        string_offs.append(here())
        data += uleb(len(s)) + mutf8(s) + b'\0'

    # class data
    class_data_start = here()
    class_data_offs = {}
    for c in CLASSES:
        class_data_offs[c['name']] = here()
        inst = sorted(fidx[(c['name'], n, t)] for (n, t) in c['fields'])
        direct = [midx[(c['name'], '<init>', ('V', tuple(c.get('ctor', []))))]]
        virtual = sorted(midx[(c['name'], n, (r, tuple(ps)))] for (n, r, ps) in c['native'])
        data += uleb(0) + uleb(len(inst)) + uleb(len(direct)) + uleb(len(virtual))
        prev = 0
        for i, f in enumerate(inst):
            data += uleb(f - prev if i else f) + uleb(ACC_PUBLIC)
            prev = f
        data += uleb(direct[0]) + uleb(ACC_PUBLIC | ACC_CONSTRUCTOR) + uleb(code_offs[c['name']])
        prev = 0
        for i, m in enumerate(virtual):
            data += uleb(m - prev if i else m) + uleb(ACC_PUBLIC | ACC_NATIVE) + uleb(0)
            prev = m

    # map list
    align4()
    map_off = here()
    entries = [
        (0x0000, 1, 0),
        (0x0001, len(strings), string_ids_off),
        (0x0002, len(types), type_ids_off),
        (0x0003, len(protos), proto_ids_off),
        (0x0004, len(fields), field_ids_off),
        (0x0005, len(methods), method_ids_off),
        (0x0006, len(CLASSES), class_defs_off),
        (0x2001, code_count, code_start),
        (0x1001, len(lists), type_list_start),
        (0x2002, len(strings), string_data_start),
        (0x2000, len(CLASSES), class_data_start),
        (0x1000, 1, map_off),
    ]
    # (a section without items is not in the map, and its offset in the
    # header is 0: Android's verifier insists on both)
    entries = [e for e in entries if e[1] > 0]
    entries.sort(key=lambda e: e[2])
    data += struct.pack('<I', len(entries))
    for (t, n, o) in entries:
        data += struct.pack('<HHII', t, 0, n, o)
    align4()

    # ---- the id sections -----------------------------------------------------
    ids = bytearray()
    for i, s in enumerate(strings):
        ids += struct.pack('<I', string_offs[i])
    for t in types:
        ids += struct.pack('<I', sidx[t])
    for p in protos:
        shorty = shorty_char(p[0]) + ''.join(shorty_char(x) for x in p[1])
        ids += struct.pack('<III', sidx[shorty], tidx[p[0]], list_offs[p[1]] if p[1] else 0)
    for (cl, n, t) in fields:
        ids += struct.pack('<HHI', tidx[cl], tidx[t], sidx[n])
    for (cl, n, p) in methods:
        ids += struct.pack('<HHI', tidx[cl], pidx[p], sidx[n])
    for c in CLASSES:
        itf = tuple(c['interfaces'])
        ids += struct.pack('<IIIIIIII', tidx[c['name']], ACC_PUBLIC, tidx[c['super']],
                           list_offs[itf] if itf else 0, NO_INDEX, 0,
                           class_data_offs[c['name']], 0)
    assert HEADER + len(ids) == data_off

    file_size = data_off + len(data)
    header = bytearray(b'dex\n035\0')
    header += b'\0' * 4 + b'\0' * 20  # checksum, signature (below)
    header += struct.pack('<III', file_size, HEADER, 0x12345678)
    header += struct.pack('<II', 0, 0)  # link
    header += struct.pack('<I', map_off)
    header += struct.pack('<II', len(strings), string_ids_off)
    header += struct.pack('<II', len(types), type_ids_off)
    header += struct.pack('<II', len(protos), proto_ids_off)
    header += struct.pack('<II', len(fields), field_ids_off if fields else 0)
    header += struct.pack('<II', len(methods), method_ids_off)
    header += struct.pack('<II', len(CLASSES), class_defs_off)
    header += struct.pack('<II', len(data), data_off)
    assert len(header) == HEADER

    dex = bytearray(header + ids + data)
    dex[12:32] = hashlib.sha1(bytes(dex[32:])).digest()
    dex[8:12] = struct.pack('<I', zlib.adler32(bytes(dex[12:])) & 0xFFFFFFFF)
    return bytes(dex)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    dex = build(CLASSES)
    text = build(TEXT_CLASSES)
    with open(sys.argv[1], 'wb') as f:
        f.write(dex)
    if len(sys.argv) > 3:
        with open(sys.argv[3], 'wb') as f:
            f.write(text)
    if len(sys.argv) > 2:
        with open(sys.argv[2], 'w') as f:
            f.write('/* Generated by tools/make_dex.py - do not edit. */\n')
            for name, data in (('s3d_helper_dex', dex), ('s3d_text_dex', text)):
                f.write('static const unsigned char %s[%d] = {\n' % (name, len(data)))
                for i in range(0, len(data), 16):
                    f.write('\t' + ', '.join('0x%02x' % b for b in data[i:i + 16]) + ',\n')
                f.write('};\n')


if __name__ == '__main__':
    main()
