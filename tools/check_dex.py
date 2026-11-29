#!/usr/bin/env python3
"""Checks a DEX file against the rules of the format (version 035) the way a
runtime's loader does before using it, and prints what is in it:

  - header: magic, size, endianness, Adler-32 checksum and SHA-1 signature
  - the map list: every section listed once, in offset order, no overlaps,
    aligned, inside the file / data section; counts and offsets match the
    header
  - string data (valid lengths, NUL terminated, ASCII), ids sorted and unique
    (strings by contents, types/protos/fields/methods by their indices)
  - shorty descriptors agree with the prototypes
  - class definitions: indices valid, class data decoded, method/field index
    deltas positive, code items present exactly for non-native/non-abstract
    methods, constructors flagged, every instruction decoded with valid
    method references and register numbers below registers_size

  check_dex.py file.dex
"""
import hashlib
import struct
import sys
import zlib

errors = []


def err(msg):
    errors.append(msg)


def uleb(buf, pos):
    result = shift = 0
    for i in range(5):
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7
    err('uleb128 too long at %#x' % pos)
    return result, pos


def main():
    d = open(sys.argv[1], 'rb').read()
    if d[:4] != b'dex\n' or d[7] != 0 or d[4:7] not in (b'035', b'037', b'038', b'039'):
        err('bad magic %r' % d[:8])
    (checksum,) = struct.unpack_from('<I', d, 8)
    if checksum != zlib.adler32(d[12:]) & 0xFFFFFFFF:
        err('Adler-32 checksum wrong')
    if d[12:32] != hashlib.sha1(d[32:]).digest():
        err('SHA-1 signature wrong')
    (file_size, header_size, endian, link_size, link_off, map_off,
     n_str, o_str, n_type, o_type, n_proto, o_proto, n_field, o_field,
     n_meth, o_meth, n_cls, o_cls, data_size, data_off) = struct.unpack_from('<20I', d, 32)
    if file_size != len(d):
        err('file_size %d != %d' % (file_size, len(d)))
    if header_size != 0x70 or endian != 0x12345678:
        err('header size / endian tag')
    if link_size or link_off:
        err('link section unexpected')
    if data_size % 4:
        err('data_size not a multiple of 4')
    if data_off + data_size > len(d):
        err('data section past the end')
    # (Android: "offset should be zero when size is zero")
    for (what, n, o) in (('string_ids', n_str, o_str), ('type_ids', n_type, o_type),
                         ('proto_ids', n_proto, o_proto), ('field_ids', n_field, o_field),
                         ('method_ids', n_meth, o_meth), ('class_defs', n_cls, o_cls)):
        if (n == 0) != (o == 0):
            err('%s: size %d with offset %#x' % (what, n, o))

    # ---- map list
    (n_map,) = struct.unpack_from('<I', d, map_off)
    if map_off % 4:
        err('map not aligned')
    entries = [struct.unpack_from('<HHII', d, map_off + 4 + 12 * i) for i in range(n_map)]
    names = {0: 'header', 1: 'string_id', 2: 'type_id', 3: 'proto_id', 4: 'field_id', 5: 'method_id',
             6: 'class_def', 0x1000: 'map_list', 0x1001: 'type_list', 0x2000: 'class_data',
             0x2001: 'code', 0x2002: 'string_data'}
    seen = set()
    last = -1
    for (t, _, n, o) in entries:
        if t in seen:
            err('map type %#x twice' % t)
        seen.add(t)
        if t not in names:
            err('unknown map type %#x' % t)
        if n == 0:
            err('empty section %s in the map' % names.get(t))
        if o <= last:
            err('map not in offset order at %s' % names.get(t))
        last = o
        if t >= 0x1000 and not (data_off <= o < data_off + data_size):
            err('%s outside the data section' % names.get(t))
        if t in (0x1000, 0x1001, 0x2001) and o % 4:
            err('%s not 4-aligned' % names.get(t))
    expect = {0: (1, 0), 1: (n_str, o_str), 2: (n_type, o_type), 3: (n_proto, o_proto),
              4: (n_field, o_field), 5: (n_meth, o_meth), 6: (n_cls, o_cls), 0x1000: (1, map_off)}
    for (t, _, n, o) in entries:
        if t in expect and expect[t] != (n, o):
            err('map entry %s %s != header %s' % (names[t], (n, o), expect[t]))
    for t in expect:
        if expect[t][0] and t not in seen:
            err('map lacks %s' % names[t])

    # ---- strings
    strings = []
    for i in range(n_str):
        (so,) = struct.unpack_from('<I', d, o_str + 4 * i)
        ln, p = uleb(d, so)
        end = d.index(b'\0', p)
        raw = d[p:end]
        if any(b >= 0x80 or b == 0 for b in raw):
            err('non-ASCII string %d (checker only handles ASCII)' % i)
        s = raw.decode('ascii', 'replace')
        if len(s) != ln:
            err('string %d length %d != %d' % (i, ln, len(s)))
        strings.append(s)
    for a, b in zip(strings, strings[1:]):
        if not a < b:
            err('strings not sorted/unique: %r %r' % (a, b))

    types = [struct.unpack_from('<I', d, o_type + 4 * i)[0] for i in range(n_type)]
    for i, t in enumerate(types):
        if t >= n_str:
            err('type %d string index' % i)
    for a, b in zip(types, types[1:]):
        if not a < b:
            err('type ids not sorted')
    tname = [strings[t] for t in types]

    def type_list(off):
        if off == 0:
            return []
        if off % 4:
            err('type list not aligned')
        (n,) = struct.unpack_from('<I', d, off)
        return [struct.unpack_from('<H', d, off + 4 + 2 * i)[0] for i in range(n)]

    def shorty(t):
        return 'L' if t[0] in 'L[' else t

    protos = []
    for i in range(n_proto):
        sh, ret, po = struct.unpack_from('<III', d, o_proto + 12 * i)
        params = type_list(po)
        want = shorty(tname[ret]) + ''.join(shorty(tname[p]) for p in params)
        if strings[sh] != want:
            err('proto %d shorty %r != %r' % (i, strings[sh], want))
        protos.append((ret, params))
    for a, b in zip(protos, protos[1:]):
        if not (a[0], a[1]) < (b[0], b[1]):
            err('protos not sorted/unique')

    fields = [struct.unpack_from('<HHI', d, o_field + 8 * i) for i in range(n_field)]
    for a, b in zip(fields, fields[1:]):
        if not (a[0], a[2], a[1]) < (b[0], b[2], b[1]):
            err('field ids not sorted')
    methods = [struct.unpack_from('<HHI', d, o_meth + 8 * i) for i in range(n_meth)]
    for a, b in zip(methods, methods[1:]):
        if not (a[0], a[2], a[1]) < (b[0], b[2], b[1]):
            err('method ids not sorted')

    def mname(i):
        c, p, n = methods[i]
        ret, params = protos[p]
        return '%s->%s(%s)%s' % (tname[c], strings[n], ''.join(tname[x] for x in params), tname[ret])

    def fname(i):
        c, t, n = fields[i]
        return '%s->%s:%s' % (tname[c], strings[n], tname[t])

    # ---- classes
    for ci in range(n_cls):
        (cls, acc, sup, itf, src, ann, cdo, sv) = struct.unpack_from('<8I', d, o_cls + 32 * ci)
        print('class %s extends %s implements %s (flags %#x)' % (
            tname[cls], tname[sup] if sup != 0xFFFFFFFF else '-',
            [tname[t] for t in type_list(itf)], acc))
        if src != 0xFFFFFFFF and src >= n_str:
            err('source file index')
        p = cdo
        ns, p = uleb(d, p)
        ni, p = uleb(d, p)
        nd, p = uleb(d, p)
        nv, p = uleb(d, p)
        idx = 0
        for k in range(ns + ni):
            diff, p = uleb(d, p)
            fa, p = uleb(d, p)
            if k in (0, ns):
                idx = diff
            else:
                if diff == 0:
                    err('field index delta 0')
                idx += diff
            if fields[idx][0] != cls:
                err('field of another class')
            print('   field %s (flags %#x)' % (fname(idx), fa))
        for k in range(nd + nv):
            diff, p = uleb(d, p)
            ma, p = uleb(d, p)
            co, p = uleb(d, p)
            if k in (0, nd):
                idx = diff
            else:
                if diff == 0:
                    err('method index delta 0')
                idx += diff
            if methods[idx][0] != cls:
                err('method of another class')
            name = strings[methods[idx][2]]
            direct = k < nd
            if name == '<init>' and not (ma & 0x10000 and direct):
                err('constructor not flagged / not direct')
            native = bool(ma & 0x100)
            if native != (co == 0):
                err('code item presence wrong for %s' % mname(idx))
            print('   %s %s (flags %#x)%s' % ('direct' if direct else 'virtual', mname(idx), ma,
                                              ' native' if native else ''))
            if co:
                if co % 4:
                    err('code item not aligned')
                regs, ins, outs, tries, dbg, n = struct.unpack_from('<HHHHII', d, co)
                insns = struct.unpack_from('<%dH' % n, d, co + 16)
                ret, params = protos[methods[idx][1]]
                want_ins = 1 + sum(2 if tname[x] in ('J', 'D') else 1 for x in params)
                if ins != want_ins:
                    err('ins_size %d != %d' % (ins, want_ins))
                if regs < ins:
                    err('registers < ins')
                pc = 0
                while pc < n:
                    op = insns[pc] & 0xFF
                    if op == 0x70 or op == 0x71:  # invoke-direct/static 35c
                        a = insns[pc] >> 12
                        g = (insns[pc] >> 8) & 0xF
                        mi = insns[pc + 1]
                        regs_used = [(insns[pc + 2] >> (4 * j)) & 0xF for j in range(min(a, 4))] + ([g] if a == 5 else [])
                        if mi >= n_meth:
                            err('method index out of range')
                        if any(r >= regs for r in regs_used):
                            err('register out of range')
                        if a > outs:
                            err('outs_size too small')
                        print('      %04x: invoke-%s {%s}, %s' % (pc, 'direct' if op == 0x70 else 'static',
                              ', '.join('v%d' % r for r in regs_used), mname(mi)))
                        pc += 3
                    elif op == 0x0E:
                        if insns[pc] >> 8:
                            err('return-void with operand')
                        print('      %04x: return-void' % pc)
                        pc += 1
                    else:
                        err('opcode %#x not handled by the checker' % op)
                        break
                if pc != n:
                    err('instructions overrun the code item')
    if errors:
        for e in errors:
            print('ERROR:', e)
        sys.exit(1)
    print('OK: %d bytes, %d strings, %d types, %d protos, %d fields, %d methods, %d classes' % (
        len(d), n_str, n_type, n_proto, n_field, n_meth, n_cls))


if __name__ == '__main__':
    main()
