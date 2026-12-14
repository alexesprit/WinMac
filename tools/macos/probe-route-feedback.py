"""Offline feasibility probe. Synthetic road, clock and vehicle. Uses no game data."""
import math
from dataclasses import dataclass


def road(x):
    return 4 * math.sin(x / 22)


def clip(value, limit):
    return min(limit, max(-limit, value))


@dataclass
class Result:
    outcome: str
    gates: int
    max_error: float


def drive(hz, *, tape=None, heading_bias=0.0, stall=False, fault=None):
    """Compare steering sampled from a wall-time tape with live lookahead steering."""
    dt = 1 / hz
    x, y, heading = 0.0, road(0), heading_bias
    commands = []
    gates = 0
    progress_x = last_progress = worst = 0.0
    # This road has no crossings. Gates are spaced along its increasing x axis.
    for frame in range(40 * hz):
        wall = frame * dt
        sim_dt = min(dt, 1 / 15)
        if stall and 3 <= wall < 3.8:
            sim_dt = 0
        if tape is None:
            desired = math.atan2(road(x + 6) - y, 6)
            steer = clip(2 * (desired - heading), 0.8)
        else:
            steer = tape[min(int(wall * 30), len(tape) - 1)]
        commands.append(steer)
        if fault == "collision" and wall >= 5:
            return Result("collision", gates, worst), commands
        if fault != "blocked" or wall < 5:
            heading += steer * sim_dt
            x += 7 * math.cos(heading) * sim_dt
            y += 7 * math.sin(heading) * sim_dt
        if fault == "wrong road" and frame == 5 * hz:
            y += 12
        error = abs(y - road(x))
        worst = max(worst, error)
        if error > 4:
            return Result("outside corridor", gates, worst), commands
        if x > progress_x + 1:
            progress_x, last_progress = x, wall
        if wall - last_progress > 3:
            return Result("no progress", gates, worst), commands
        if x >= 15 * (gates + 1):
            gates += 1
            if gates == 8:
                return Result("complete", gates, worst), commands
    return Result("timeout", gates, worst), commands


if __name__ == "__main__":
    baseline, tape = drive(30)
    assert baseline.outcome == "complete"
    for hz in (12, 20, 30, 60):
        for mode in ("wall tape", "feedback"):
            result, _ = drive(hz, tape=tape if mode == "wall tape" else None,
                              heading_bias=math.radians(4), stall=True)
            print(f"{hz:2d} Hz  {mode:9}  {result.outcome:17}  "
                  f"{result.gates}/8 gates  peak lateral offset {result.max_error:.2f} m")
            if mode == "feedback":
                assert result.outcome == "complete"
    for fault, reason in (("collision", "collision"), ("blocked", "no progress"),
                          ("wrong road", "outside corridor")):
        result, _ = drive(20, fault=fault)
        assert result.outcome == reason
        print(f"{fault}: {reason} at {result.gates}/8 gates")
