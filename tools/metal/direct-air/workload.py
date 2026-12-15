"""Build an active workload manifest from a completed manual run."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

MADE = re.compile(r"(compute|render) pipeline made handle=(0x[0-9a-f]+) shaders=\[([^\]]+)\](?: threads=\[([^\]]+)\])?")
STAGES = re.compile(r"\b(\w+) ([0-9a-f]{16})\b")
COUNTS = re.compile(r"shader workload handle=(0x[0-9a-f]+) dispatch=(\d+) indirect_dispatch_slots=(\d+) draw=(\d+) indirect_draw_slots=(\d+)")
INTERVAL = re.compile(r"shader workload interval start_ms=(\d+) end_ms=(\d+)")
GPU = re.compile(r"by pipeline (0x[0-9a-f]+): ([\d.]+) ms in \d+ encoders \((\d+) with other pipelines too\)")
OPTION = re.compile(r"shader workload: effective translation options hash=([0-9a-f]{64}) options=(Options \{.*\})")
VARIANT = re.compile(r"exact compute variant handle=(0x[0-9a-f]+) variant=(\S+)")
AIR = re.compile(r"direct-air selected shader=([0-9a-f]{16}) handle=(0x[0-9a-f]+)")
COMPLETE = re.compile(r"direct-air completed direct=(\d+) indirect_slots=(\d+)")
ANSI_SGR = re.compile(r"\x1b\[[0-9;]*m")
FIELDS = ("dispatch", "indirect_dispatch_slots", "draw", "indirect_draw_slots")


def collect(run, start, duration):
    counts = defaultdict(Counter)
    mapping = defaultdict(set)
    options = defaultdict(set)
    variants = defaultdict(set)
    backend = defaultdict(set)
    gpu = defaultdict(float)
    air_total = Counter()
    intervals = set()
    include = start == 0 and duration is None
    interval = (0, 0)
    with (run / "game.log").open(errors="replace") as stream:
        for line in stream:
            if "\x1b" in line:
                line = ANSI_SGR.sub("", line)
            if m := MADE.search(line):
                _, handle, shaders, threads = m.groups()
                mapping[handle].add((tuple(STAGES.findall(shaders)), tuple(map(int, threads.split(", "))) if threads else ()))
            elif m := OPTION.search(line):
                options[m[1][:16]].add(m[2])
            elif m := VARIANT.search(line):
                variants[m[1]].add(m[2])
            elif m := AIR.search(line):
                backend[m[2]].add(m[1])
            elif m := INTERVAL.search(line):
                interval = tuple(map(int, m.groups()))
                low, high = interval
                include = low >= start * 1000 and (duration is None or high <= (start + duration) * 1000)
            elif include and (m := COUNTS.search(line)):
                if interval[1] > interval[0]:
                    intervals.add(interval)
                counts[m[1]].update(dict(zip(FIELDS, map(int, m.groups()[1:]), strict=True)))
            elif include and (m := GPU.search(line)) and m[3] == "0":
                gpu[m[1]] += float(m[2])
            elif include and (m := COMPLETE.search(line)):
                air_total.update(dispatch=int(m[1]), indirect_dispatch_slots=int(m[2]))

    entries = []
    unresolved = Counter()
    for handle, values in counts.items():
        identities = mapping[handle]
        if len(identities) != 1:
            unresolved.update(values)
            continue
        stages, threads = next(iter(identities))
        seen = []
        for stage, shader in stages:
            native = run / "containers" / f"{shader}.cdxil"
            paths = sorted(run.glob(f"{shader}.{stage}.*.dxil"))
            seen.append(dict(stage=stage, shader=shader, source=str(native) if native.is_file() else None,
                             variants=[str(p) for p in paths], options=sorted(options[shader])))
        entries.append(dict(handle=handle, stages=seen, threads=threads or None, operations=dict(values),
                            gpu_ms_pure_compute=round(gpu[handle], 3) if handle in gpu else None,
                            direct_air=sorted(backend[handle]), compute_variants=sorted(variants[handle])))
    return dict(log=str(run / "game.log"), whole_intervals_ms=sorted(intervals),
                pipelines=entries, ambiguous_or_unknown_operations=dict(unresolved),
                direct_air_completed=dict(air_total))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="manual run directory with game.log")
    parser.add_argument("--skip", type=float, default=0, help="seconds after workload counting began")
    parser.add_argument("--seconds", type=float, help="duration in seconds, using whole reporting intervals")
    args = parser.parse_args()
    manifest = collect(args.run, args.skip, args.seconds)
    file = args.run / "workload.json"
    file.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(manifest['pipelines'])} active pipelines logged to {file}")
    print(f"Direct AIR completed {manifest['direct_air_completed']}")


if __name__ == "__main__":
    main()
