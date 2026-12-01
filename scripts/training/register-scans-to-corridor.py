#!/usr/bin/env python3
"""Register each room scan to the corridor scan across their shared wall.

Rooms are placed on the floor plan by matching doors (src/floor/floor1.js), and the plan is a sketch, so
on 1 Dec 2026 room and corridor scans were 0.1-0.5 m out across their shared walls (504 overlapped the
corridor by 0.26 m) and, on the whole floor, showed through each other. The room's LiDAR sees one face of
its door wall and the corridor's sees the other, a wall thickness apart. In 1 m stretches along that wall
(the doorway skipped) this finds both faces, then moves the room across the wall until the median gap is
--wall-thickness. Door-matched placement along the wall is kept: the doorways see too little of each
other to register through (tried first; 0-800 overlapping points per door).

    python register-scans-to-corridor.py --lidar floor1/lidar --placements placements.json --out shifts.json

placements.json: {"corridor": {lidar, origin, rotationDeg},
                  "rooms": [{sceneId, lidar, origin, rotationDeg, rect: {minX..maxY}, door: {center, side}}]}
Clouds: <lidar>/<name>_pts.npy in the scan's own frame (metres, y up, floor at 0), as the viewer draws it.
A scan point (x, z) sits at plan = origin + R(rotationDeg) [x, z]. Rooms with fewer than --min-stretches
stretches where both faces are found are left alone. Needs numpy.
"""
import argparse
import json
import os

import numpy as np

Y_BAND = (0.3, 2.2)  # walls and furniture; no floor or ceiling
VOXEL = 0.02


def rot(deg):
    t = np.radians(deg)
    return np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])


def to_plan(P, placement):
    """Scan points (N, 3) -> plan points (N, 2)."""
    return np.asarray(placement["origin"]) + P[:, [0, 2]] @ rot(placement["rotationDeg"]).T


def load_plan(path, placement, step):
    P = np.load(path, mmap_mode="r")[::step]
    P = np.asarray(P[(P[:, 1] > Y_BAND[0]) & (P[:, 1] < Y_BAND[1])], dtype=np.float64)
    Q = to_plan(P, placement)
    return Q[np.unique(np.floor(Q / VOXEL).astype(np.int64), axis=0, return_index=True)[1]]


def door_geometry(door):
    """Plan axis normal to the door wall (0 = x, 1 = plan y) and the outward sign from the room."""
    return (0 if door["side"] in ("W", "E") else 1), (-1 if door["side"] in ("W", "N") else 1)


def peak(v, lo, hi):
    """Densest 1 cm bin of v in (lo, hi): the wall face. None if too few points."""
    v = v[(v > lo) & (v < hi)]
    if len(v) < 40:
        return None
    h, e = np.histogram(v, bins=np.arange(lo, hi + 0.01, 0.01))
    return float(e[h.argmax()] + 0.005)


def gaps(R, C, room):
    """Corridor face minus room face (outward from the room, metres) per 1 m stretch of the door wall."""
    axis, out = door_geometry(room["door"])
    other, w0, r = 1 - axis, room["door"]["center"][axis], room["rect"]
    lo, hi = (r["minX"], r["maxX"]) if other == 0 else (r["minY"], r["maxY"])
    found = []
    for a0 in np.arange(lo, hi - 0.5, 1.0):
        if abs(a0 + 0.5 - room["door"]["center"][other]) < 1.2:
            continue  # the doorway
        sr, sc = R[(R[:, other] >= a0) & (R[:, other] < a0 + 1)], C[(C[:, other] >= a0) & (C[:, other] < a0 + 1)]
        rf, cf = peak((sr[:, axis] - w0) * out, -0.7, 0.4), peak((sc[:, axis] - w0) * out, -0.7, 0.7)
        if rf is not None and cf is not None:
            found.append(cf - rf)
    return np.array(found)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lidar", required=True)
    ap.add_argument("--placements", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--step", type=int, default=10, help="use every Nth LiDAR point")
    ap.add_argument("--wall-thickness", type=float, default=0.20)
    ap.add_argument("--min-stretches", type=int, default=5)
    a = ap.parse_args()
    cfg = json.load(open(a.placements))
    C = load_plan(os.path.join(a.lidar, cfg["corridor"]["lidar"] + "_pts.npy"), cfg["corridor"], a.step)
    result = {}
    for room in cfg["rooms"]:
        path = os.path.join(a.lidar, room["lidar"] + "_pts.npy")
        g = gaps(load_plan(path, room, a.step), C, room)
        if len(g) < a.min_stretches:
            result[room["sceneId"]] = {"stretches": len(g), "moved": False}
            print(room["sceneId"], f"only {len(g)} stretches with both faces; left as is")
            continue
        axis, out = door_geometry(room["door"])
        delta = (float(np.median(g)) - a.wall_thickness) * out  # moving the room by d along out shrinks the gap by d
        moved = {**room, "origin": list(room["origin"])}
        moved["origin"][axis] = round(room["origin"][axis] + delta, 3)
        g1 = gaps(load_plan(path, moved, a.step), C, moved)
        result[room["sceneId"]] = {
            "stretches": len(g),
            "moved": True,
            "axis": "x" if axis == 0 else "y",
            "move_m": round(delta, 3),
            "origin": moved["origin"],
            "gap_before_m": {"median": round(float(np.median(g)), 3), "p10": round(float(np.percentile(g, 10)), 3), "p90": round(float(np.percentile(g, 90)), 3)},
            "gap_after_m": {"median": round(float(np.median(g1)), 3), "p10": round(float(np.percentile(g1, 10)), 3), "p90": round(float(np.percentile(g1, 90)), 3)},
        }
        print(room["sceneId"], json.dumps(result[room["sceneId"]]))
    json.dump(result, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
