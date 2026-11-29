#!/usr/bin/env python3
"""load_report.py <log.txt of a run with S3D_TEST_LOAD=1> [<file glcount wrote with GLCOUNT_SECONDS=1>] [csv]

What the game did in every part of tests/headless_load.txt (or any script with "log PHASE <name>" marks): for the
seconds between two marks, the frames it drew, the rate it asked for, the CPU time of its own thread and of the
whole process for a frame - and, with tests/tools/glcount.c in the run, the draw calls, the corners and the
textures sent.  The last three columns are the same work for a second at the rate the game asked for: what a phone
that keeps that rate is given to do.

The test build draws in software, so "process" time (mostly Mesa's rasteriser) stands for what a GPU would do:
good for comparing one way of drawing with another, not for milliseconds on a phone.
"""
import re, sys

log = sys.argv[1]
counts = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != 'csv' else None
csv = 'csv' in sys.argv[2:]
per_sec = {}
if counts:
    for line in open(counts, errors='replace'):
        m = re.match(r'SEC (\d+) draws (\d+) vertices (\d+) binds (\d+) programs (\d+) texsub (\d+) bufdata (\d+) teximage (\d+) texpixels (\d+)', line)
        if m:
            v = [int(x) for x in m.groups()]
            per_sec[v[0]] = v[1:]
phases, order = {}, []
phase, skip = None, False
for line in open(log, errors='replace'):
    m = re.search(r'\[headless\] frame \d+: PHASE (\S+)', line)
    if m:
        phase = None if m.group(1) == '-' else m.group(1)
        skip = True          # (the second in which the mark fell belongs to both sides)
        if phase and phase not in phases:
            phases[phase] = []
            order.append(phase)
        continue
    m = re.search(r'\[load\] sec (\d+) \(x(\d+)\): frames (\d+) \(to \d+\), asked (-?\d+) fps, game thread (\d+) ms CPU, process (\d+) ms CPU', line)
    if not m:
        continue
    sec, span, frames, asked, thread, process = [int(x) for x in m.groups()]
    if skip:
        skip = False
        continue
    if phase is None:
        continue
    gl = [0] * 8
    for s in range(sec, sec + span):
        for i, x in enumerate(per_sec.get(s, [0] * 8)):
            gl[i] += x
    phases[phase].append((span, frames, asked, thread, process, gl))
head = ('part', 'secs', 'frames/s', 'asked', 'thread ms/frame', 'process ms/frame', 'draws/frame', 'corners/frame',
        'textures sent', 'thread ms/s asked', 'process ms/s asked', 'draws/s asked')
rows = []
for name in order:
    data = phases[name]
    secs = sum(d[0] for d in data)
    frames = sum(d[1] for d in data)
    if not secs or not frames:
        rows.append((name, secs, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
        continue
    # (the rate asked for: what most of the part's seconds had)
    rates = {}
    for d in data:
        rates[d[2]] = rates.get(d[2], 0) + d[0]
    asked = max(rates, key=rates.get)
    thread = sum(d[3] for d in data) / frames
    process = sum(d[4] for d in data) / frames
    draws = sum(d[5][0] for d in data) / frames
    corners = sum(d[5][1] for d in data) / frames
    textures = sum(d[5][6] for d in data)
    rate = asked if asked > 0 else 60
    rows.append((name, secs, frames / secs, asked, thread, process, draws, corners, textures,
                 thread * rate, process * rate, draws * rate))
if csv:
    print(','.join(head))
    for r in rows:
        print(','.join(str(round(x, 2)) if isinstance(x, float) else str(x) for x in r))
else:
    print('%-14s %4s %8s %5s %9s %9s %8s %9s %5s | %9s %10s %9s' % (
        'part', 'secs', 'frames/s', 'asked', 'thread', 'process', 'draws', 'corners', 'tex', 'thread', 'process', 'draws'))
    print('%-14s %4s %8s %5s %9s %9s %8s %9s %5s | %9s %10s %9s' % (
        '', '', '', 'fps', 'ms/frame', 'ms/frame', '/frame', '/frame', 'sent', 'ms/s', 'ms/s', '/s'))
    for r in rows:
        print('%-14s %4d %8.1f %5d %9.2f %9.2f %8.0f %9.0f %5d | %9.0f %10.0f %9.0f' % r)
