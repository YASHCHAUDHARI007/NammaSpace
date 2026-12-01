"""Synthetic check for register-scans-to-corridor.py: a room and a corridor sharing a 0.2 m wall.

    uv run --python cpython-3.12-macos-aarch64-none --with numpy python -I scripts/training/test-register-scans-to-corridor.py

The room's east (door) wall face is at x = 13.9 and the corridor's west face at x = 14.1, with a
doorway, posters on the corridor side and desks in the room. The room scan is placed 0.3 m too far
east (it overlaps the corridor) and a second room is placed with too little shared wall to measure.
The tool must move the first room back to a 0.2 m gap and leave the second alone.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "register-scans-to-corridor.py")
rng = np.random.default_rng(0)


def wall(x0, y0, x1, y1, n):
    """3D points (x, height, plan y) on a vertical wall from (x0, y0) to (x1, y1)."""
    s = rng.random(n)
    return np.stack([x0 + (x1 - x0) * s, rng.uniform(0.3, 2.2, n), y0 + (y1 - y0) * s], 1)


def drop(P, y0, y1):
    return P[(P[:, 2] < y0) | (P[:, 2] > y1)]


def main():
    room = np.concatenate([
        drop(wall(13.9, 0, 13.9, 20, 40000), 9.4, 10.6), wall(5, 0, 5, 20, 20000),
        wall(5, 0, 13.9, 0, 10000), wall(5, 20, 13.9, 20, 10000),
        *[wall(12.8, y, 13.3, y, 800) for y in np.arange(1.5, 19, 2.0)],  # desks near the wall
    ])
    corr = np.concatenate([
        drop(wall(14.1, -5, 14.1, 25, 60000), 9.4, 10.6), wall(16.5, -5, 16.5, 25, 60000),
        *[wall(14.15, y, 14.15, y + 0.6, 1500) for y in (3.2, 13.7)],  # posters: false faces 5 cm out
    ])
    tmp = tempfile.mkdtemp()
    np.save(os.path.join(tmp, "room_pts.npy"), room.astype(np.float32))
    np.save(os.path.join(tmp, "corr_pts.npy"), corr.astype(np.float32))
    rect = {"minX": 5.0, "maxX": 14.0, "minY": 0.0, "maxY": 20.0}
    cfg = {
        "corridor": {"lidar": "corr", "origin": [0.0, 0.0], "rotationDeg": 0.0},
        "rooms": [
            # Placed 0.3 m too far east: its face lands at 14.2, behind the corridor's 14.1.
            {"sceneId": "room", "lidar": "room", "origin": [0.3, 0.0], "rotationDeg": 0.0, "rect": rect,
             "door": {"center": [14.0, 10.0], "side": "E"}},
            # Its door wall faces nothing the corridor scanned: too few stretches, left alone.
            {"sceneId": "far", "lidar": "room", "origin": [0.0, 40.0], "rotationDeg": 0.0,
             "rect": {"minX": 5.0, "maxX": 14.0, "minY": 40.0, "maxY": 60.0}, "door": {"center": [14.0, 50.0], "side": "E"}},
        ],
    }
    json.dump(cfg, open(os.path.join(tmp, "placements.json"), "w"))
    subprocess.run([sys.executable, "-I", SCRIPT, "--lidar", tmp, "--placements", os.path.join(tmp, "placements.json"),
                    "--out", os.path.join(tmp, "shifts.json"), "--step", "1"], check=True, capture_output=True, text=True)
    out = json.load(open(os.path.join(tmp, "shifts.json")))
    r = out["room"]
    assert r["moved"] and abs(r["gap_before_m"]["median"] + 0.1) < 0.02, r  # overlapping by 0.1 m
    assert abs(r["move_m"] + 0.3) < 0.02 and abs(r["origin"][0]) < 0.02, r  # back to its true place
    assert abs(r["gap_after_m"]["median"] - 0.2) < 0.02, r
    assert out["far"] == {"stretches": 0, "moved": False}, out["far"]
    print(f"ok: gap {r['gap_before_m']['median']:+.2f} -> {r['gap_after_m']['median']:+.2f} m (true 0.20), "
          f"move {r['move_m']:+.3f} m (true -0.300); unmeasurable room left alone")


if __name__ == "__main__":
    main()
