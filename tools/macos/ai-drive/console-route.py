#!/usr/bin/env python3
"""Drive a saved route through the live-tested ViceHook console and seating probe."""
import argparse
import ast
import json
import math
from pathlib import Path
import re
import sys
import time


class Console:
    def __init__(self, mods):
        self.mods = mods

    def send(self, *commands):
        log = self.mods / "ViceConsole.log"
        offset = log.stat().st_size
        pending = self.mods / "ViceConsole.next"
        pending.write_text("\n".join(commands) + "\n")
        pending.replace(self.mods / "ViceConsole.run")
        done = re.compile(r"> " + re.escape(commands[-1]) + r"\r?\n\[[^\]]+\] .+\r?\n")
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            with log.open("rb") as stream:
                stream.seek(offset)
                fragment = stream.read().decode(errors="replace")
            if done.search(fragment):
                return re.findall(r"\$\d+ = ([^\r\n]+)", fragment)
            time.sleep(0.1)
        raise RuntimeError(f"ViceHook did not complete {commands[-1]}")


def coordinates(text):
    value = ast.literal_eval(text)
    if len(value) != 3 or not all(math.isfinite(v) for v in value):
        raise ValueError(f"Invalid position: {text}")
    return value


def route(path):
    parameters, *points = (line.split() for line in path.read_text().splitlines() if line.strip())
    model, heading, speed = parameters
    if int(model, 16) != 0x72373068D9E0599E or len(points) != 2:
        raise ValueError("This seating probe and runner expect the two-endpoint Stanier route")
    heading, speed = float(heading), float(speed)
    start, end = (tuple(map(float, point)) for point in points)
    if any(len(p) != 3 or not all(map(math.isfinite, p)) for p in (start, end)):
        raise ValueError("Invalid route endpoints")
    if not math.isfinite(heading) or not 2 <= speed <= 25 or math.dist(start, end) < 25:
        raise ValueError("Invalid route heading, speed, or length")
    return heading, speed, start, end


def prepare(console, seat_gate, starting_pose):
    heading, start = starting_pose
    on_foot, pos = console.send(
        "IS_PED_IN_ANY_VEHICLE me false false false", "GET_ENTITY_COORDS me false")
    if on_foot != "false":
        raise ValueError("The restored route save must place the player on foot")
    seat_gate.touch(exist_ok=False)
    deadline = time.monotonic() + 40
    log = console.mods / "ViceHook.log"
    while time.monotonic() < deadline:
        if log.is_file() and "seat-probe callback returned" in log.read_text(errors="replace"):
            break
        time.sleep(0.25)
    else:
        raise RuntimeError("Seating probe did not return")
    target = " ".join(map(str, start))
    pose, facing, velocity, ped, driver = console.send(
        f"SET_ENTITY_COORDS veh {target} false false false false -1.0",
        f"SET_ENTITY_HEADING veh {heading}",
        "SET_VEHICLE_FORWARD_SPEED veh 0.0 false", "WAIT 2000",
        "GET_ENTITY_COORDS veh false", "GET_ENTITY_HEADING veh", "GET_ENTITY_SPEED veh",
        "PLAYER_PED_ID", "GET_PED_IN_VEHICLE_SEAT veh -1",
    )
    if (math.dist(coordinates(pose), start) >= 1 or abs(float(facing) - heading) >= 0.05
            or float(velocity) >= 1 or ped != driver or not driver.startswith("entity ")):
        raise ValueError("Restored start pose, speed, or driver mismatch")
    return {"restored_position": coordinates(pos), "position": coordinates(pose),
            "heading": float(facing), "speed": float(velocity)}


def drive(console, end, speed, observe, timeout=200):
    goal = " ".join(map(str, end))
    try:
        frame, = console.send(
            f"TASK_VEHICLE_DRIVE_TO_COORD me veh {goal} {speed} 1 0 786603 7.5 -1.0",
            "SET_DRIVE_TASK_DRIVING_STYLE me 786603",
            f"SET_DRIVE_TASK_CRUISE_SPEED me {speed}", "GET_FRAME_COUNT")
        begin = time.monotonic_ns()
        observe({"event": "start", "ns": begin, "game_frame": int(frame)})
        deadline = time.monotonic() + timeout
        last_progress = time.monotonic()
        anchor = None
        while time.monotonic() < deadline:
            pos, velocity, ped, driver, game_frame = console.send(
                "GET_ENTITY_COORDS veh false", "GET_ENTITY_SPEED veh",
                "PLAYER_PED_ID", "GET_PED_IN_VEHICLE_SEAT veh -1", "GET_FRAME_COUNT")
            pos = coordinates(pos)
            when = time.monotonic_ns()
            remaining = math.dist(pos, end)
            valid_driver = ped == driver and driver.startswith("entity ")
            observe({"event": "position", "ns": when, "game_frame": int(game_frame),
                     "pos": pos, "speed": float(velocity), "remaining": remaining,
                     "driver": valid_driver})
            if not valid_driver:
                raise RuntimeError("Lost driver before arrival")
            if remaining < 10:
                return begin, when
            if anchor is None or math.dist(pos, anchor) > 4:
                anchor = pos
                last_progress = time.monotonic()
            if time.monotonic() - last_progress > 35:
                raise RuntimeError("No route progress for 35 seconds")
            time.sleep(1.75)
        raise RuntimeError("Route did not finish before the watchdog expired")
    finally:
        failed = sys.exc_info()[0] is not None
        try:
            console.send("CLEAR_PED_TASKS me false false", "SET_VEHICLE_FORWARD_SPEED veh 0.0 false")
        except (OSError, RuntimeError) as error:
            if not failed:
                raise
            print(f"ViceHook route cleanup failed: {error}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("mods", "seat-gate", "route", "events"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    heading, speed, start, end = route(args.route)
    console = Console(args.mods)
    with args.events.open("x", buffering=1) as events:
        def record(data):
            events.write(json.dumps(data) + "\n")
        record({"event": "pose", **prepare(console, args.seat_gate, (heading, start))})
        begin, finish = drive(console, end, speed, record)
        record({"event": "completed", "start_ns": begin, "end_ns": finish})


if __name__ == "__main__":
    main()
