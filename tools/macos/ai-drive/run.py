"""Run one AI drive in a fresh data directory and Wine prefix on macOS."""
import argparse
import datetime
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time


def wine_path(path):
    return "Z:" + str(path.resolve()).replace("/", "\\")


def metrics(log, start_ms, end_ms):
    """Only use full intervals bounded by two in-route Metal summaries."""
    rows = []
    for line in log.splitlines():
        if "metal frame summary" not in line:
            continue
        line = re.sub(r"\x1b\[[0-9;]*m", "", line)
        stamp = re.match(r"(\d{4}-\S+Z)\s", line)
        if not stamp:
            continue
        when = datetime.datetime.fromisoformat(stamp[1][:-1] + "+00:00").timestamp()
        if start_ms <= when * 1000 <= end_ms:
            fields = dict(re.findall(r"\b(frame|gpu_ms|gpu_errors|skipped)=([\d.]+)", line))
            rows.append((when, int(fields["frame"]), float(fields["gpu_ms"]),
                         int(fields["gpu_errors"]), int(fields["skipped"])))
    if len(rows) < 2:
        raise ValueError("insufficient_in_route_summaries")
    frames = rows[-1][1] - rows[0][1]
    seconds = rows[-1][0] - rows[0][0]
    gpu_total = 0.0
    for before, after in zip(rows, rows[1:]):
        count = after[1] - before[1]
        if count <= 0 or after[0] <= before[0]:
            raise ValueError("nonmonotonic_summary")
        if after[3] or after[4]:
            raise ValueError("gpu_error_or_skipped_work")
        gpu_total += after[2] * count
    return dict(frames=frames, seconds=seconds, fps=frames/seconds, gpu_ms=gpu_total/frames)


def outcome(events, log, gated_route):
    marks = {}
    for line in events.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] in ("departure", "start", "end", "result"):
            marks[fields[0]] = (int(fields[1]), fields[2])
    reason = marks["result"][1]
    if reason != "complete":
        return {"status": reason}
    if marks["end"][1] != "complete":
        raise ValueError("missing_completion")
    if marks.get("departure", (0, ""))[1] != "noon_clear":
        return {"status": "environment_unconfirmed"}
    expected_start = "road_gate" if gated_route else "departure"
    if "start" not in marks or marks["start"][1] != expected_start:
        return {"status": "missing_score_start"}
    if not marks["departure"][0] <= marks["start"][0] < marks["end"][0]:
        return {"status": "invalid_score_window"}
    if not re.search(r"^population +crowd density [^\n]*, traffic density 0 \(", log, re.M):
        return {"status": "zero_traffic_hook_unconfirmed"}
    return dict(status="complete", **metrics(log, marks["start"][0], marks["end"][0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("seed", "prefix", "route", "out", "wineserver"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    a = parser.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command or not math.isfinite(a.timeout) or a.timeout <= 0:
        parser.error("a launch command and a positive finite timeout are required")
    out = a.out.resolve()
    if any((parent / ".winmac-root").exists() for parent in (out, *out.parents)):
        parser.error("benchmark saves and observations belong outside the checkout")
    sources = [a.seed.resolve(), a.prefix.resolve()]
    if any(out.is_relative_to(p) for p in sources):
        parser.error("use a new directory outside the input trees")
    if not any(a.seed.glob("*/saves")) or not (a.prefix/"drive_c").is_dir():
        parser.error("expected a data root with <title>/saves and a configured Wine prefix")
    if not a.route.is_file() or not os.access(a.wineserver, os.X_OK):
        parser.error("route or wineserver unavailable")
    out.mkdir(exist_ok=False)
    prefix = out / "prefix"
    events = out / "events.txt"
    logfile = out / "game.log"
    # Preserve Wine drive symlinks in the prefix. Copy save contents by value.
    subprocess.run(["cp", "-cR", str(a.prefix.resolve()), str(prefix)], check=True)
    shutil.copytree(a.seed, out / "data")
    shutil.copyfile(a.route, out / "route.txt")
    gated_route = "score" in (out / "route.txt").read_text().split()
    env = dict(os.environ, WINEPREFIX=str(prefix), WINMAC_DATA_DIR=wine_path(out/"data"),
               WINMAC_AI_ROUTE=wine_path(out/"route.txt"), WINMAC_AI_EVENTS=wine_path(events),
               WINMAC_METALFX_FG="0", WINMAC_TRAFFIC_DENSITY="0")
    previous = env.get("WINEDLLOVERRIDES", "")
    env["WINEDLLOVERRIDES"] = previous + (";" if previous else "") + "xinput1_4=n,b"
    deadline = time.monotonic() + a.timeout
    result = {"status": "timeout_before_plugin"}
    with logfile.open("xb") as sink:
        proc = subprocess.Popen(command, env=env, stdout=sink, stderr=subprocess.STDOUT,
                                start_new_session=True)
        try:
            while time.monotonic() < deadline:
                content = events.read_text() if events.exists() else ""
                if re.search(r"^result .*\n", content, re.M):
                    try:
                        result = outcome(content, logfile.read_text(errors="replace"), gated_route)
                    except (KeyError, ValueError) as exc:
                        result = {"status": "invalid_metrics", "detail": str(exc)}
                    break
                if proc.poll() is not None:
                    result = {"status": "launcher_exited", "code": proc.returncode}
                    break
                if content:
                    result = {"status": "timeout_after_plugin"}
                time.sleep(.25)
        finally:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                cleanup = subprocess.run([str(a.wineserver.resolve()), "-k"], env=env, timeout=15)
                if cleanup.returncode:
                    result["cleanup_exit"] = cleanup.returncode
            except subprocess.TimeoutExpired:
                result["cleanup_timeout"] = True
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=5)
    (out/"result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return int(result["status"] != "complete" or "cleanup_exit" in result or "cleanup_timeout" in result)


if __name__ == "__main__":
    raise SystemExit(main())
