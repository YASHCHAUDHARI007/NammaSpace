#!/usr/bin/env python3
"""Polycam keyframes -> gsplat dense depth, plus two pose-drift checks (docs/ghosting-analysis-2026-11-30.md, addendum).

The Floor 1 keyframe models train on a Polycam raw export: keyframes/{images,cameras,depth,confidence}, and
corrected_images/corrected_cameras when Polycam refined the poses after capture. Poses are ARKit camera-to-world
(metres, y up); depth is 16-bit millimetres at a lower resolution than the images.

    python polycam-depth-for-gsplat.py poses  --keyframes KF [--model DATA/sparse/0]
    python polycam-depth-for-gsplat.py slice  --keyframes KF --cameras cameras --out raw.png
    python polycam-depth-for-gsplat.py slice  --keyframes KF --cameras corrected_cameras --out corrected.png
    python polycam-depth-for-gsplat.py revisit --keyframes KF --cameras cameras
    python polycam-depth-for-gsplat.py depths --keyframes KF --images DATA/images --out DATA/depths

poses: how far Polycam's corrected poses are from the raw ARKit ones (per world_mapping_status when the JSON has it),
and with --model which set the training model was built from and at what scale (depths assumes 1.0 = metres).
slice: top-down picture of every frame's confident depth, back-projected with one pose set and coloured by capture
time. One wall drawn as parallel lines of different colours is pose drift: fix poses before adding depth loss,
or the loss pins the doubled surfaces in place.
revisit: the same question as a number. For sampled frames, the median distance from their depth points to the
surfaces seen by frames far apart in capture order (needs scipy).
depths: <image path without extension>.npy per training image, for gsplat-dense-depth.patch (--depth_dir): metres,
0 where unmeasured (confidence below --min-conf, outside --near..--far, or next to a depth step over --edge-m).

Needs numpy and opencv-python; poses --model also needs pycolmap (>= 3.10).
"""
import argparse
import glob
import importlib.util
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("lidar", os.path.join(HERE, "lidar-depth-for-gsplat.py"))
lidar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lidar)  # reuse FLIP, umeyama, colmap_pose


def load_camera(path):
    """(camera-to-world 4x4 in ARKit camera axes, K at image resolution, image width, raw JSON)."""
    with open(path) as f:
        j = json.load(f)
    T = np.eye(4)
    T[:3] = [[j[f"t_{r}{c}"] for c in range(4)] for r in range(3)]
    K = np.array([[j["fx"], 0, j["cx"]], [0, j["fy"], j["cy"]], [0, 0, 1.0]])
    return T, K, j["width"], j


def load_cameras(kf, name):
    paths = sorted(glob.glob(os.path.join(kf, name, "*.json")), key=lambda p: os.path.basename(p))
    return {os.path.splitext(os.path.basename(p))[0]: load_camera(p) for p in paths}


def read_depth(kf, stem, min_conf, near, far, edge_m):
    """Depth in metres with 0 where unmeasured, or None if the frame has no depth/confidence PNG."""
    d = cv2.imread(os.path.join(kf, "depth", stem + ".png"), cv2.IMREAD_UNCHANGED)
    c = cv2.imread(os.path.join(kf, "confidence", stem + ".png"), cv2.IMREAD_UNCHANGED)
    if d is None or c is None:
        return None
    if d.dtype != np.uint16:
        sys.exit(f"{stem}: depth PNG is {d.dtype}, expected 16-bit millimetres")
    m = d.astype(np.float32) / 1000.0
    k = np.ones((3, 3), np.uint8)
    step = cv2.dilate(m, k) - cv2.erode(m, k) > edge_m  # also drops pixels next to holes (0)
    return np.where((c >= min_conf) & (m >= near) & (m <= far) & ~step, m, 0).astype(np.float32)


def backproject(m, K, T, image_w, stride=1):
    """World points (N, 3) of the measured pixels of depth map m; K is at image width image_w."""
    s = m.shape[1] / image_w  # pixel centres at +0.5, as in COLMAP, so K scales by s alone
    v, u = np.mgrid[0 : m.shape[0] : stride, 0 : m.shape[1] : stride]
    z = m[v, u]
    keep = z > 0
    u, v, z = u[keep] + 0.5, v[keep] + 0.5, z[keep]
    p = np.stack([(u - K[0, 2] * s) / (K[0, 0] * s) * z, (v - K[1, 2] * s) / (K[1, 1] * s) * z, z])
    return (T[:3, :3] @ lidar.FLIP @ p).T + T[:3, 3]


def residuals(src, dst):
    """Per-point distance after the best similarity src -> dst, in src units (metres), and the scale."""
    s, R, t = lidar.umeyama(src, dst)
    return np.linalg.norm(s * src @ R.T + t - dst, axis=1) / s, s


def summary(e):
    return f"median {np.median(e) * 100:.1f} cm, p90 {np.percentile(e, 90) * 100:.1f} cm, max {e.max() * 100:.1f} cm"


def poses(a):
    sets = {n: load_cameras(a.keyframes, n) for n in ("cameras", "corrected_cameras")}
    sets = {n: c for n, c in sets.items() if c}
    for n, c in sets.items():
        print(f"{n}: {len(c)} frames")
    if len(sets) == 2:
        raw, cor = sets["cameras"], sets["corrected_cameras"]
        common = sorted(set(raw) & set(cor))
        e, s = residuals(np.array([cor[k][0][:3, 3] for k in common]), np.array([raw[k][0][:3, 3] for k in common]))
        print(f"corrected vs raw camera centres ({len(common)} frames, after similarity fit, scale {s:.4f}): {summary(e)}")
        status = [raw[k][3].get("world_mapping_status") for k in common]
        for st in sorted({x for x in status if x is not None}):
            sel = np.array([x == st for x in status])
            print(f"  world_mapping_status {st}: {sel.sum()} frames, {summary(e[sel])}")
    if a.model:
        import pycolmap

        rec = pycolmap.Reconstruction(a.model)
        colmap = {os.path.splitext(os.path.basename(im.name))[0]: lidar.colmap_pose(im)[1] for im in rec.images.values()}
        for n, c in sets.items():
            common = sorted(set(c) & set(colmap))
            if len(common) < 3:
                print(f"model vs {n}: only {len(common)} image names match")
                continue
            e, s = residuals(np.array([c[k][0][:3, 3] for k in common]), np.array([colmap[k] for k in common]))
            print(f"model vs {n} ({len(common)} frames): scale {s:.4f} model units per metre, residual {summary(e)}")


def slice_(a):
    cams = load_cameras(a.keyframes, a.cameras)
    if not cams:
        sys.exit(f"no camera JSON in {os.path.join(a.keyframes, a.cameras)}")
    eye = np.median([T[1, 3] for T, *_ in cams.values()])
    pts, order = [], []
    for i, (stem, (T, K, w, _)) in enumerate(cams.items()):
        m = read_depth(a.keyframes, stem, a.min_conf, a.near, a.far, a.edge_m)
        if m is None:
            continue
        p = backproject(m, K, T, w, a.stride)
        p = p[(p[:, 1] > eye + a.band[0]) & (p[:, 1] < eye + a.band[1])]
        pts.append(p)
        order.append(np.full(len(p), i / max(len(cams) - 1, 1), np.float32))
    p, t = np.concatenate(pts), np.concatenate(order)
    lo = p[:, [0, 2]].min(0)
    ij = ((p[:, [0, 2]] - lo) / a.cell).astype(int)
    h, w = ij[:, 1].max() + 1, ij[:, 0].max() + 1
    count, tsum = np.zeros((h, w)), np.zeros((h, w))
    np.add.at(count, (ij[:, 1], ij[:, 0]), 1)
    np.add.at(tsum, (ij[:, 1], ij[:, 0]), t)
    hue = cv2.applyColorMap((255 * tsum / np.maximum(count, 1)).astype(np.uint8), cv2.COLORMAP_TURBO)
    light = np.clip(np.log1p(count) / np.log1p(np.percentile(count[count > 0], 99)), 0, 1)[..., None]
    cv2.imwrite(a.out, (hue * light).astype(np.uint8))
    print(f"{a.out}: {len(cams)} frames, {len(p)} points in y {eye + a.band[0]:.2f}..{eye + a.band[1]:.2f} m, "
          f"{w}x{h} px at {a.cell * 100:.0f} cm (x right, z down; colour = capture order, blue first)")


def revisit(a):
    """Per sampled frame: median distance from its depth points to the same surfaces seen by frames at least one
    block away in capture order. Consistent poses give about the LiDAR noise; drift adds to it."""
    from scipy.spatial import cKDTree

    cams = load_cameras(a.keyframes, a.cameras)
    clouds = []
    for stem, (T, K, w, _) in cams.items():
        m = read_depth(a.keyframes, stem, a.min_conf, a.near, a.far, a.edge_m)
        if m is not None:
            clouds.append(backproject(m, K, T, w, a.stride).astype(np.float32))
    blocks = [range(i, min(i + a.block, len(clouds))) for i in range(0, len(clouds), a.block)]
    trees = [cKDTree(np.concatenate([clouds[i] for i in b])) for b in blocks]
    per = []
    for bi, b in enumerate(blocks):
        for i in b[:: a.every]:
            q = clouds[i][:: a.query_every]
            d = np.full(len(q), np.inf)
            for bj, tree in enumerate(trees):
                if abs(bj - bi) > 1:
                    d = np.minimum(d, tree.query(q, distance_upper_bound=a.overlap)[0])
            d = d[np.isfinite(d)]  # shortcut: drift beyond --overlap counts as unseen, so large drift is underestimated
            if len(d) >= 50:
                per.append(np.median(d))
    if not per:
        sys.exit("no frame overlaps a frame two blocks away; lower --block")
    per = np.array(per)
    print(f"{a.cameras}: {len(per)} sampled frames see surfaces also seen {a.block}+ frames apart; "
          f"per-frame median distance: {summary(per)}")


def depths(a):
    images = [p for p in glob.glob(os.path.join(a.images, "**", "*"), recursive=True) if os.path.isfile(p)]
    written, valid = 0, []
    for path in images:
        rel = os.path.splitext(os.path.relpath(path, a.images))[0]
        m = read_depth(a.keyframes, os.path.basename(rel), a.min_conf, a.near, a.far, a.edge_m)
        if m is None:
            continue
        out = os.path.join(a.out, rel + ".npy")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        np.save(out, m)
        written += 1
        valid.append((m > 0).mean())
    if not written:
        sys.exit(f"no image in {a.images} has a depth PNG of the same name in {a.keyframes}/depth")
    print(f"{written}/{len(images)} images got depth; measured pixels per map: median {np.median(valid):.0%}, "
          f"min {min(valid):.0%}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    po = sub.add_parser("poses", help="compare raw and corrected poses, and the training model's poses")
    sl = sub.add_parser("slice", help="top-down drift picture of back-projected depth")
    rv = sub.add_parser("revisit", help="measure pose drift between frames far apart in capture order")
    de = sub.add_parser("depths", help="write --depth_dir maps for gsplat-dense-depth.patch")
    for s in (po, sl, rv, de):
        s.add_argument("--keyframes", required=True, help="the Polycam export's keyframes folder")
    po.add_argument("--model", help="COLMAP model the trainer reads (DATA/sparse/0)")
    for s in (sl, rv):
        s.add_argument("--cameras", default="cameras", help="cameras (raw ARKit) or corrected_cameras")
    rv.add_argument("--stride", type=int, default=2, help="use every Nth depth pixel for the reference surfaces")
    rv.add_argument("--block", type=int, default=100, help="frames per block; a frame is compared with blocks 2+ away")
    rv.add_argument("--every", type=int, default=5, help="sample every Nth frame")
    rv.add_argument("--query-every", type=int, default=8, help="query every Nth point of a sampled frame")
    rv.add_argument("--overlap", type=float, default=0.5, help="ignore points with no other-block surface within this (m)")
    sl.add_argument("--out", required=True, help="PNG")
    sl.add_argument("--band", type=float, nargs=2, default=(-1.0, -0.2), help="height band in metres from median camera height")
    sl.add_argument("--cell", type=float, default=0.02, help="metres per pixel")
    sl.add_argument("--stride", type=int, default=2, help="use every Nth depth pixel")
    de.add_argument("--images", required=True, help="the trainer's image folder (DATA/images)")
    de.add_argument("--out", required=True, help="--depth_dir for the patched trainer")
    for s in (sl, rv, de):
        s.add_argument("--min-conf", type=int, default=255, help="confidence PNG value (observed: 0, 54, 255)")
        s.add_argument("--near", type=float, default=0.3)
        s.add_argument("--far", type=float, default=4.0)
        s.add_argument("--edge-m", type=float, default=0.1, help="drop pixels whose 3x3 depth range exceeds this")
    a = p.parse_args()
    {"poses": poses, "slice": slice_, "revisit": revisit, "depths": depths}[a.cmd](a)


if __name__ == "__main__":
    main()
