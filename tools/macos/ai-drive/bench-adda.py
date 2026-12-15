#!/usr/bin/env python3
"""Run the verified dockside route with MSC and Direct AIR compiler profiles."""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time

REPO = Path(__file__).resolve().parents[3]
ROUTE = Path(__file__).with_name("routes") / "dockside-stanier.txt"
NOON_ROUTE = ROUTE.with_name("dockside-stanier-noon.txt")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SUMMARY = re.compile(r"\b(frame|gpu_ms|gpu_errors|skipped|drawable)=([\d.x]+)")
ZERO_TRAFFIC = re.compile(r"^population +crowd density .*?, traffic density 0 \(")
ARTIFACTS = ("bin/xinput1_4.dll", "mods/ViceHook.dll", "mods/Seat.asi")
PROFILES = {"A": "baseline", "B": "baseline", "D": "direct-air", "O": "direct-air"}
spec = importlib.util.spec_from_file_location("console_route", Path(__file__).with_name("console-route.py"))
console_route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(console_route)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def win(path):
    return "Z:" + str(path).replace("/", "\\")


def detail(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def guard_idle():
    processes = subprocess.check_output(["ps", "-ax", "-o", "comm="], text=True)
    if any(Path(p.strip()).name.lower() in ("winmac.exe", "game_scarlett_master.exe")
           for p in processes.splitlines()):
        raise RuntimeError("Another WinMac title process is active")


def stage_launcher(args):
    out = args.out
    mac = out / "tools/macos"
    mac.mkdir(parents=True, exist_ok=True)
    for name in ("repro-native.sh", "play-main-mac.sh", "rays.sh", "rays-compute.sh"):
        shutil.copy2(REPO / "tools/macos" / name, mac / name)
    source = (REPO / "tools/macos/winmac.sh").read_text()
    a = source.index('if [ "${WINMAC_DIAGNOSTICS:-0}"')
    b = source.index("# WINMAC_SET", a)
    source = source[:a] + ': "${WINMAC_BENCH_EXE:?missing staged runtime}"\n' + source[b:]
    source = source.replace("$target_dir/$TARGET/release/winmac.exe", "$WINMAC_BENCH_EXE")
    launcher = mac / "winmac.sh"
    launcher.write_text(source)
    launcher.chmod(0o700)
    (out / "shaders").symlink_to(REPO / "shaders", target_is_directory=True)
    (out / "target").mkdir(exist_ok=True)
    (out / "target/metal").symlink_to(args.bridge.resolve(), target_is_directory=True)


def stage_saves(seed, data, recorded):
    # WinMac writes new save blobs and manifests in new version directories.
    # Give each immutable file its own directory entry so Wine can remove old
    # versions without resolving a symlink to the seed.
    linked = {}
    for relative, expected in sorted(recorded.items()):
        parts = Path(relative).parts
        if len(parts) < 5 or parts[1] != "saves":
            continue
        if not re.fullmatch(r"v[1-9][0-9]*", parts[-2]) or not re.fullmatch(r"manifest|[0-9]+", parts[-1]):
            raise ValueError(f"Unexpected save fixture layout: {relative}")
        src = seed / relative
        if digest(src) != expected:
            raise ValueError(f"Saved benchmark input changed: {relative}")
        dst = data / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.link(src, dst)
        linked[relative] = expected
    if not linked:
        raise ValueError("No versioned benchmark save files found")
    return linked


def environment(args, run, variant):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("WINMAC", "WINE", "MTL_", "DYLD_", "D3DM", "CX_", "ROSETTA_"))
           and k not in ("RAYS", "BRIDGE_DIR", "CARGO_TARGET_DIR")}
    install = args.install
    wine = install / "runtime/wine-cx/bin/wine"
    cache = args.opt_cache if variant in ("D", "O") else args.stock_cache
    manifest = {"B": args.stock_manifest, "D": args.optimized_manifest}.get(variant, "")
    msc = wine.parent.parent / "lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
    env.update(WINE=str(wine), WINEPREFIX=str(args.out / "prefix"), BRIDGE_DIR="metal",
               WINMAC_CONFIG=win(install / "config.toml"), WINMAC_GAME_DIR=win(args.game.parent),
               WINMAC_DATA_DIR=win(run / "data"), WINMAC_CACHE_DIR=win(cache / "cache"),
               WINMAC_METAL_CACHE=str(cache / "metal-cache"), WINMAC_MSC_LIB=str(msc),
               WINMAC_HELPER_DXC=str(install / "runtime/dxc-d3dmetal"),
               DXC_LIB=str(msc.with_name("libdxcompiler.dylib")), WINMAC_BENCH_EXE=str(run / "bin/winmac.exe"),
               WINMAC_GPU="metal", WINMAC_METAL="0", WINMAC_PREWARM="0", WINMAC_CONSOLE="series-s", RAYS="1",
               WINMAC_OUTPUT="1920x1080", WINMAC_METAL_DRAWABLE="1920x1080", WINMAC_UPSCALER_MODE="balanced",
               WINMAC_FIDELITYFX_METALFX="temporal", WINMAC_METALFX_FG="0", WINMAC_FRAME_HZ="60",
               WINMAC_METAL_DISPLAY_SYNC="0", WINMAC_KEYS="menu:Enter", WINMAC_LOG="info",
               WINMAC_HOST_PADS="0", WINMAC_MOUSE_PAD="0", WINEDLLOVERRIDES="xinput1_4=n,b",
               WINMAC_WORKLOAD_STATS="1",
               WINMAC_DIRECT_AIR="experimental" if variant in ("B", "D") else "0",
               WINMAC_DIRECT_AIR_DIR=str(manifest))
    if variant == "O":
        env["WINMAC_SHARED_OPTS_DXIL"] = str(args.shared_opts_dxil)
        if args.shared_opts_range_air:
            env["WINMAC_SHARED_OPTS_RANGE_AIR"] = str(args.shared_opts_range_air)
    if args.legacy_route:
        env["WINMAC_SEAT_GATE"] = win(run / "seat.now")
    else:
        env.update(WINMAC_TRAFFIC_DENSITY="0", WINMAC_AI_GATE=win(run / "drive.now"),
                   WINMAC_AI_ROUTE=win(run / "route.txt"), WINMAC_AI_EVENTS=win(run / "events.txt"))
    return env


def corridor_distance(point, polyline):
    result = math.inf
    for a, b in zip(polyline, polyline[1:]):
        ab = [y-x for x, y in zip(a, b)]
        sq = sum(v*v for v in ab)
        t = max(0, min(1, sum((p-x)*v for p, x, v in zip(point, a, ab))/sq)) if sq else 0
        result = min(result, math.dist(point, [x+t*v for x, v in zip(a, ab)]))
    return result


def score(lines, start, end, *, require_no_skips=False):
    summaries = []
    for line in lines:
        if "metal frame summary" not in line:
            continue
        stamp = re.match(r"(\d{4}-\S+Z)\s", line)
        if not stamp:
            continue
        when = dt.datetime.fromisoformat(stamp[1][:-1] + "+00:00").timestamp()
        fields = dict(SUMMARY.findall(line))
        if start <= when <= end:
            summaries.append((when, int(fields["frame"]), float(fields["gpu_ms"]),
                              int(fields["gpu_errors"]), int(fields["skipped"]), fields["drawable"]))
    if len(summaries) < 3 or any(row[3] or row[5] != "1920x1080" for row in summaries):
        raise ValueError("Incomplete route summaries, GPU errors, or drawable mismatch")
    if require_no_skips and any(row[4] for row in summaries[1:]):
        raise ValueError("Pipeline work was skipped inside the scored route")
    total_gpu_ms = 0
    for a, b in zip(summaries, summaries[1:]):
        count = b[1]-a[1]
        if b[0] <= a[0] or count <= 0:
            raise ValueError("Frame summaries did not advance")
        total_gpu_ms += count*b[2]
    frames = summaries[-1][1]-summaries[0][1]
    seconds = summaries[-1][0]-summaries[0][0]
    return dict(frames=frames, scored_seconds=seconds, fps=frames/seconds, gpu_ms=total_gpu_ms/frames,
                skipped=sum(row[4] for row in summaries[1:]))


def normalize_log(path):
    return ANSI.sub("", path.read_text(errors="replace")).splitlines() if path.is_file() else []


def noon_window(events, lines):
    marks = {}
    for line in events.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] in ("departure", "start", "end", "result"):
            event, stamp, detail = fields
            if event in marks:
                raise ValueError(f"Duplicate benchmark marker: {event}")
            marks[event] = (int(stamp), detail)
    if "result" not in marks:
        return None
    if marks["result"][1] != "complete":
        raise ValueError(f"BenchDrive rejected the run: {marks['result'][1]}")
    required = {"departure": "noon_clear", "start": "road_gate", "end": "complete"}
    if any(marks.get(event, (0, ""))[1] != detail for event, detail in required.items()):
        raise ValueError("Missing noon, road gate, or arrival marker")
    if not any(ZERO_TRAFFIC.match(line) for line in lines):
        raise ValueError("WinMac did not confirm traffic density 0")
    departure, start, end, result = (marks[key][0] / 1000 for key in ("departure", "start", "end", "result"))
    if not departure < start < end <= result:
        raise ValueError("Invalid benchmark marker order")
    return departure, start, end


def drive_at_noon(run, proc, log):
    if not any(ZERO_TRAFFIC.match(line) for line in normalize_log(log)):
        raise ValueError("WinMac did not confirm traffic density 0")
    console = console_route.Console(run / "mods")
    seated, raw_position = console.send("IS_PED_IN_ANY_VEHICLE me false false false",
                                        "GET_ENTITY_COORDS me false")
    position = console_route.coordinates(raw_position)
    if seated != "false" or math.dist(position, (-2031.115, -5676.591, 3.024)) >= 4:
        raise ValueError("Expected the on-foot dockside save")
    (run / "drive.now").touch(exist_ok=False)
    events = run / "events.txt"
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Launcher exited with status {proc.returncode}")
        if events.is_file():
            content = events.read_text(errors="replace")
            if re.search(r"^result .*\n", content, re.M):
                window = noon_window(content, normalize_log(log))
                if window is None:
                    raise ValueError("Malformed BenchDrive result marker")
                return window, dict(restored_position=position)
        time.sleep(.25)
    raise RuntimeError("BenchDrive did not finish before the route timeout")


def drive_legacy(run, references):
    console = console_route.Console(run / "mods")
    heading, speed, start, finish = console_route.route(ROUTE)
    pose = console_route.prepare(console, run / "seat.now", (heading, start))
    if math.dist(pose["restored_position"], (-2031.115, -5676.591, 3.024)) >= 4:
        raise ValueError("Unexpected restored dockside save position")
    time.sleep(5)
    points = []
    offset = time.time_ns()-time.monotonic_ns()
    with (run / "route.jsonl").open("x", buffering=1) as trace:
        def observe(row):
            points.append(row)
            trace.write(json.dumps(row)+"\n")
        begin, end = console_route.drive(console, finish, speed, observe, timeout=240)
    path = [row for row in points if row["event"] == "position"]
    length = sum(math.dist(a["pos"], b["pos"]) for a,b in zip(path,path[1:]))
    deviation = max(min(corridor_distance(row["pos"], line) for line in references) for row in path)
    if len(path)<20 or length<800 or deviation>=35 or any(b["game_frame"]<=a["game_frame"] for a,b in zip(path,path[1:])):
        raise ValueError(f"Route validity check failed: {len(path)} samples, {length:.1f} m, {deviation:.1f} m off reference")
    start_s, end_s = (begin+offset)/1e9, (end+offset)/1e9
    return (start_s, start_s, end_s), dict(pose=pose, distance_m=length, off_reference_m=deviation)


def trial(args, label, variant, recorded, references):
    guard_idle()
    run = args.out / label
    run.mkdir()
    linked = stage_saves(args.prior / "seed", run / "data", recorded["seed"])
    for name in ARTIFACTS if args.legacy_route else ARTIFACTS[:-1]:
        src = args.mods / name
        if digest(src) != recorded["setup"][src.name]:
            raise ValueError(f"Benchmark plugin changed: {src}")
        target = run / name
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(src, target)
    if not args.legacy_route:
        shutil.copy2(args.driver, run / "mods/BenchDrive.asi")
        shutil.copy2(NOON_ROUTE, run / "route.txt")
    shutil.copy2(args.winmac, run / "bin/winmac.exe")
    env = environment(args, run, variant)
    (run / "settings.json").write_text(json.dumps({k: v for k,v in env.items() if k.startswith(("WINMAC", "WINE")) or k == "RAYS"}, indent=2))
    log = run / "game.log"
    mods = run / "mods"
    result = dict(label=label, variant=variant, valid=False)
    if not args.legacy_route:
        result.update(driver_sha256=digest(mods / "BenchDrive.asi"), route_sha256=digest(run / "route.txt"))
    proc = None
    detail(f"{label}: launching {variant}")
    try:
        with log.open("xb") as stream:
            proc = subprocess.Popen([REPO / "tools/macos/compiler-profile.sh", PROFILES[variant],
                                     args.out / "tools/macos/repro-native.sh", args.game],
                                    env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic()+args.start_timeout
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"Launcher exited with status {proc.returncode}")
            vf = mods / "ViceHook.log"
            lines = normalize_log(log)
            if (vf.is_file() and "script ticks:" in vf.read_text(errors="replace")
                    and (mods / "ViceConsole.log").is_file()
                    and any("MetalFX temporal scaler" in line and "1120x624 -> 1920x1080" in line for line in lines)
                    and any("frame interval override" in line and "16.666666ms" in line for line in lines)):
                break
            time.sleep(2)
        else:
            raise RuntimeError("Game, 60 Hz clock, MetalFX scaler or ViceHook startup timed out")
        detail(f"{label}: gameplay ready, starting route")
        if args.legacy_route:
            window, route_info = drive_legacy(run, references)
        else:
            window, route_info = drive_at_noon(run, proc, log)
        result.update(route_info)
        departure, start_s, end_s = window
        time.sleep(3)
        lines = normalize_log(log)
        measurement = score(lines, start_s, end_s,
                            require_no_skips=not args.legacy_route and not label.startswith("warm-"))
        stamp = 0
        air = [0,0]
        shared_before = shared_end = 0
        misses = 0
        for line in lines:
            if match := re.match(r"(\d{4}-\S+Z)\s", line):
                stamp = dt.datetime.fromisoformat(match[1][:-1]+"+00:00").timestamp()
            if match := re.search(r"shared-opts completed total=(\d+)", line):
                if stamp < start_s:
                    shared_before = max(shared_before, int(match[1]))
                if stamp <= end_s:
                    shared_end = max(shared_end, int(match[1]))
            if start_s <= stamp <= end_s:
                if match := re.search(r"direct-air completed direct=(\d+) indirect_slots=(\d+)", line):
                    air[0] += int(match[1])
                    air[1] += int(match[2])
                if "shader translated" in line and "cached=false" in line:
                    misses += 1
        if not any(air) and variant in ("B", "D"):
            raise ValueError(f"No Direct AIR completions observed within the {variant} route")
        if any(air) and variant in ("A", "O"):
            raise ValueError(f"Direct AIR unexpectedly executed in {variant}")
        if variant == "O":
            result["guarded_msc_counter_delta"] = shared_end - shared_before
            if result["guarded_msc_counter_delta"] <= 0:
                raise ValueError("No guarded MSC completions observed within the scored route")
        result.update(valid=True, route_seconds=end_s-departure, score_window_seconds=end_s-start_s,
                      direct_air_dispatches=air[0], direct_air_indirect_slots=air[1], route_shader_cache_misses=misses,
                      **measurement)
        detail(f"{label}: {result['fps']:.2f} FPS, {result['route_seconds']:.1f}s, {misses} in-route shader cache misses")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        result["error"] = str(error)
        detail(f"{label}: {error}")
    finally:
        if proc:
            cleanup = subprocess.run([args.install/"runtime/wine-cx/bin/wineserver", "-k"], env=env,
                                     capture_output=True, timeout=20)
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=10)
            if cleanup.returncode:
                raise RuntimeError("The isolated benchmark wineserver did not shut down")
        for path, expected in linked.items():
            if digest(args.prior / "seed" / path) != expected:
                raise RuntimeError("The benchmark save seed changed")
        (run / "result.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "prior", "mods", "winmac", "bridge", "game", "stock-cache"):
        parser.add_argument("--"+name, type=lambda x: Path(x).resolve(), required=True)
    for name in ("stock-manifest", "opt-cache", "optimized-manifest", "shared-opts-dxil", "shared-opts-range-air"):
        parser.add_argument("--"+name, type=lambda x: Path(x).resolve())
    parser.add_argument("--install", type=Path, default=Path.home()/"WinMac")
    driver = parser.add_mutually_exclusive_group(required=True)
    driver.add_argument("--driver", type=lambda p: Path(p).resolve(), help="BenchDrive.asi built from this checkout")
    driver.add_argument("--legacy-route", action="store_true", help="use the historic console-driven workload")
    parser.add_argument("--cooldown", type=float, default=30)
    parser.add_argument("--start-timeout", type=float, default=420)
    parser.add_argument("--runs", nargs="+", default=["warm-A", "warm-D", "A1", "D1", "D2", "A2"])
    args = parser.parse_args()
    if args.out.is_relative_to(REPO):
        parser.error("use private output outside the checkout")
    if args.driver and not args.driver.is_file():
        parser.error("build BenchDrive.asi with tools/macos/ai-drive/build.sh")
    if len(args.runs) != len(set(args.runs)) or any(
        not re.fullmatch(r"(?:warm-(?:[0-9]+-)?[ABDO]|[ABDO][0-9]+(?:-[a-z0-9]+)?)", label)
        for label in args.runs
    ):
        parser.error("each run must have a unique label, such as warm-A, warm-2-B, A1, or B2-retry")
    variants = [label[-1] if label.startswith("warm-") else label[0] for label in args.runs]
    if "B" in variants and (not args.stock_manifest or not (args.stock_manifest/"manifest-v1.json").is_file()):
        parser.error("B requires --stock-manifest pointing to the stock manifest directory")
    if "D" in variants and (not args.opt_cache or not args.optimized_manifest
                            or not (args.optimized_manifest/"manifest-v1.json").is_file()):
        parser.error("D requires --opt-cache and --optimized-manifest")
    if "O" in variants and (not args.opt_cache or not args.shared_opts_dxil or not args.shared_opts_dxil.is_file()):
        parser.error("O requires --opt-cache and --shared-opts-dxil")
    if args.shared_opts_range_air and not args.shared_opts_range_air.is_file():
        parser.error("--shared-opts-range-air must be a generated MSC guard library")
    args.out.mkdir(parents=True, exist_ok=True)
    if not (args.out/"tools").exists():
        stage_launcher(args)
    recorded = json.loads((args.prior/"manifest.json").read_text())
    references=[]
    if args.legacy_route:
        if digest(ROUTE)!=recorded["setup"][ROUTE.name]:
            raise ValueError("Route digest differs from the recorded live route")
        _, _, start, finish = console_route.route(ROUTE)
        for label in ("A1", "B1"):
            path = (args.prior/label/"route.jsonl").read_text().splitlines()
            references.append([start, *(tuple(row["pos"]) for row in map(json.loads,path) if row["event"]=="position"), finish])
    results=[]
    for index, (label, variant) in enumerate(zip(args.runs, variants)):
        if index:
            time.sleep(args.cooldown)
        result = trial(args, label, variant, recorded, references)
        results.append(result)
        (args.out/"sequence.json").write_text(json.dumps(results,indent=2)+"\n")
        if not result["valid"]:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
