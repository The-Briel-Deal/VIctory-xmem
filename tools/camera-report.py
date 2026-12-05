#!/usr/bin/env python3
"""Per-phase figures of a tools/camera-test.sh run, from its play log.

Usage: camera-report.py LOG SETTLE STILL TURN AFTER

The phases count from the log's "scripted world ready" line: settle (the
world streams in, left out of the comparison), still, turn (the camera turns),
after (still again). For each: frames per second from the 5-second frame
lines, long frames (50 ms and more) per minute, those over 100 ms, the share
of long-frame time no counter explains (the title's side), the texture MB a
frame line counts, and, when the run logged them, the texture ledger's uploads.
"""

import datetime
import re
import sys

ANSI = re.compile(r"\x1b\[[0-9;]*m")
FIELD = re.compile(r"(\w+)=([\d.]+)")


def when(line):
    try:
        return datetime.datetime.fromisoformat(line[:26])
    except ValueError:
        return None


def main():
    log, *spans = sys.argv[1:]
    settle, still, turn, after = map(float, spans)
    lines = [ANSI.sub("", l) for l in open(log, errors="replace")]
    ready = next((when(l) for l in lines if "scripted world ready" in l), None)
    if ready is None:
        print("no 'scripted world ready' line: the world was never detected")
        return 1
    bounds = []
    at = 0.0
    for name, length in [("settle", settle), ("still", still), ("turn", turn), ("after", after)]:
        bounds.append((name, at, at + length))
        at += length
    phases = {name: {"fps": [], "tex": [], "long": [], "staged": []} for name, _, _ in bounds}

    def phase(t):
        s = (t - ready).total_seconds()
        return next((name for name, lo, hi in bounds if lo <= s < hi), None)

    for line in lines:
        t = when(line)
        if t is None:
            continue
        p = phase(t)
        if p is None:
            continue
        v = dict(FIELD.findall(line))
        if "stats: frame " in line:
            phases[p]["fps"].append(float(v["fps"]))
            phases[p]["tex"].append(float(v.get("texture_mb", 0)))
        elif "long frame" in line:
            ms = float(v["ms"])
            known = sum(float(v[k]) for k in ("preparing_ms", "gpu_wait_ms", "copy_ms", "texture_ms"))
            phases[p]["long"].append((ms, ms - known))
        elif "uploads recorded per frame: staged" in line:
            m = re.search(r"staged ([\d.]+) ([\d.]+) MB", line)
            if m:
                phases[p]["staged"].append((float(m.group(1)), float(m.group(2))))

    def mean(xs):
        return sum(xs) / len(xs) if xs else float("nan")

    print(f"world ready at {ready:%H:%M:%S} UTC; phases from there: "
          + ", ".join(f"{n} {lo:.0f}-{hi:.0f} s" for n, lo, hi in bounds))
    head = f"{'phase':7} {'fps':>5} {'min':>5} {'long/min':>8} {'>100ms/min':>10} {'unexpl.':>7} {'tex MB/fr':>9}"
    extra = any(phases[n]["staged"] for n in phases)
    if extra:
        head += f" {'uploads/fr':>10} {'up MB/fr':>8}"
    print(head)
    for name, lo, hi in bounds:
        p = phases[name]
        minutes = (hi - lo) / 60
        long = p["long"]
        total = sum(ms for ms, _ in long)
        unexplained = sum(max(o, 0) for _, o in long)
        row = (f"{name:7} {mean(p['fps']):5.1f} {min(p['fps'], default=float('nan')):5.1f} "
               f"{len(long) / minutes:8.1f} {sum(ms > 100 for ms, _ in long) / minutes:10.1f} "
               f"{(100 * unexplained / total if total else 0):6.0f}% {mean(p['tex']):9.1f}")
        if extra:
            row += f" {mean([n for n, _ in p['staged']]):10.1f} {mean([mb for _, mb in p['staged']]):8.1f}"
        print(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
