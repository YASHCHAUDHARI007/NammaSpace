"""Synthetic check for polycam-depth-for-gsplat.py: a fake Polycam export inside a known 6 x 3 x 8 m box room.

    uv run --python cpython-3.12-macos-aarch64-none --with numpy --with opencv-python-headless \
        python -I scripts/training/test-polycam-depth-for-gsplat.py

Depth is the exact z-depth to the box walls from the true poses. corrected_cameras holds the true poses;
cameras (raw ARKit) has every other frame shifted 10 cm in x, like drift. The test checks that
back-projection lands on the walls (camera axes, K scaling, pixel centres, 16-bit read), that depths masks
low confidence, range and depth steps, that poses reports the shift and that slice draws the side walls twice.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "polycam-depth-for-gsplat.py")
spec = importlib.util.spec_from_file_location("poly", SCRIPT)
poly = importlib.util.module_from_spec(spec)
spec.loader.exec_module(poly)

LO, HI = np.array([-3.0, 0.0, -4.0]), np.array([3.0, 3.0, 4.0])
W, H, DW, DH = 1024, 768, 256, 192
K = np.array([[740.0, 0, 515.0], [0, 740.0, 381.0], [0, 0, 1]])


def look(yaw, centre):
    """ARKit camera-to-world looking along yaw (radians about +y), level."""
    T = np.eye(4)
    fwd = np.array([np.sin(yaw), 0, -np.cos(yaw)])
    right = np.cross(fwd, [0, 1, 0])
    T[:3, :3] = np.stack([right, [0, 1, 0], -fwd], 1)
    T[:3, 3] = centre
    return T


def box_depth(T):
    """Exact z-depth (metres) to the inside of the box for every depth pixel."""
    s = DW / W
    v, u = np.mgrid[0:DH, 0:DW] + 0.5
    d = np.stack([(u - K[0, 2] * s) / (K[0, 0] * s), (v - K[1, 2] * s) / (K[1, 1] * s), np.ones_like(u)], -1)
    # Written out instead of reusing FLIP, so a wrong axis convention in the script fails: an OpenCV ray
    # (x right, y down, z forward) is x * ARKit right - y * ARKit up - ARKit back.
    right, up, back = T[:3, 0], T[:3, 1], T[:3, 2]
    dw = d[..., :1] * right - d[..., 1:2] * up - d[..., 2:] * back
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(dw > 0, (HI - T[:3, 3]) / dw, (LO - T[:3, 3]) / dw)
    return np.nanmin(np.where(t > 0, t, np.inf), -1)


def write_camera(path, T):
    j = {f"t_{r}{c}": T[r, c] for r in range(3) for c in range(4)}
    j.update(fx=K[0, 0], fy=K[1, 1], cx=K[0, 2], cy=K[1, 2], width=W, height=H, world_mapping_status="mapped")
    with open(path, "w") as f:
        json.dump(j, f)


def main():
    tmp = tempfile.mkdtemp()
    kf = os.path.join(tmp, "keyframes")
    for d in ("cameras", "corrected_cameras", "depth", "confidence", "images"):
        os.makedirs(os.path.join(kf, d))
    n = 12
    truth = {}
    for i in range(n):
        stem = f"{51000000000 + i * 1000}"
        T = look(2 * np.pi * i / n, [np.cos(i) * 1.5, 1.4, np.sin(i) * 2.0])
        truth[stem] = T
        z = box_depth(T)
        conf = np.full((DH, DW), 255, np.uint8)
        conf[:20, :20] = 54
        cv2.imwrite(os.path.join(kf, "depth", stem + ".png"), np.round(z * 1000).astype(np.uint16))
        cv2.imwrite(os.path.join(kf, "confidence", stem + ".png"), conf)
        write_camera(os.path.join(kf, "corrected_cameras", stem + ".json"), T)
        drifted = T.copy()
        drifted[0, 3] += 0.10 if i % 2 else 0.0
        write_camera(os.path.join(kf, "cameras", stem + ".json"), drifted)
        open(os.path.join(kf, "images", stem + ".jpg"), "w").close()
    open(os.path.join(kf, "images", "no_depth.jpg"), "w").close()

    # Back-projection with the true poses lands on the walls (to mm rounding), far range kept.
    worst = 0.0
    for stem, T in truth.items():
        m = poly.read_depth(kf, stem, 255, 0.3, 20.0, 0.5)
        p = poly.backproject(m, K, T, W)
        to_wall = np.minimum(np.abs(p - LO), np.abs(p - HI)).min(1)
        worst = max(worst, to_wall.max())
    assert worst < 0.002, f"back-projected points are {worst * 1000:.1f} mm off the walls"

    # depths: metres, confidence/range/step masks, same relative names, missing depth skipped.
    out = os.path.join(tmp, "depths")
    r = subprocess.run([sys.executable, "-I", SCRIPT, "depths", "--keyframes", kf, "--images",
                        os.path.join(kf, "images"), "--out", out], capture_output=True, text=True, check=True)
    assert f"{n}/{n + 1} images got depth" in r.stdout, r.stdout
    stem = next(iter(truth))
    m = np.load(os.path.join(out, stem + ".npy"))
    z = box_depth(truth[stem])
    assert m.dtype == np.float32 and m.shape == (DH, DW)
    assert (m[:20, :20] == 0).all(), "confidence 54 must be dropped at --min-conf 255"
    assert (m[z > 4.0] == 0).all(), "depth beyond --far must be 0"
    ok = m > 0
    assert ok.mean() > 0.3 and np.abs(m[ok] - z[ok]).max() < 0.001, "kept depth must equal the true depth"

    # poses: corrected vs raw shows the 10 cm shift; slice draws both sets.
    r = subprocess.run([sys.executable, "-I", SCRIPT, "poses", "--keyframes", kf], capture_output=True, text=True, check=True)
    line = next(x for x in r.stdout.splitlines() if x.startswith("corrected vs raw"))
    assert "max 0.0 cm" not in line and "world_mapping_status mapped: 12 frames" in r.stdout, r.stdout
    e, s = poly.residuals(np.array([T[:3, 3] for T in truth.values()]), np.array([T[:3, 3] for T in truth.values()]) * 2)
    assert abs(s - 2) < 1e-9 and e.max() < 1e-9
    # poses --model: a training model built from the true poses at 2 units per metre is matched to
    # corrected_cameras with scale 2 and no residual. Skipped when pycolmap is not installed.
    try:
        import pycolmap
    except ImportError:
        print("skipped poses --model (no pycolmap)")
    else:
        rec = pycolmap.Reconstruction()
        rec.add_camera_with_trivial_rig(pycolmap.Camera(model="PINHOLE", width=W, height=H, params=[740, 740, 515, 381], camera_id=1))
        for i, (stem, T) in enumerate(truth.items()):
            R_cw = (T[:3, :3] @ poly.lidar.FLIP).T
            image = pycolmap.Image(name=f"images/{stem}.jpg", camera_id=1, image_id=i + 1)
            rec.add_image_with_trivial_frame(image, pycolmap.Rigid3d(pycolmap.Rotation3d(R_cw), -R_cw @ (2 * T[:3, 3])))
        model = os.path.join(tmp, "sparse")
        os.makedirs(model)
        rec.write(model)
        r = subprocess.run([sys.executable, "-I", SCRIPT, "poses", "--keyframes", kf, "--model", model],
                           capture_output=True, text=True, check=True)
        assert "model vs corrected_cameras (12 frames): scale 2.0000 model units per metre, residual median 0.0 cm" in r.stdout, r.stdout
        raw_line = next(x for x in r.stdout.splitlines() if x.startswith("model vs cameras"))
        assert "max 0.0 cm" not in raw_line, r.stdout  # the drifted raw set does not fit the model
        print(r.stdout.strip())

    # revisit: true poses agree with themselves to mm; the drifted raw set does not. Skipped without scipy.
    try:
        import scipy  # noqa: F401
    except ImportError:
        print("skipped revisit (no scipy)")
    else:
        med = {}
        for cams in ("cameras", "corrected_cameras"):
            r = subprocess.run([sys.executable, "-I", SCRIPT, "revisit", "--keyframes", kf, "--cameras", cams, "--far", "20",
                                "--block", "2", "--every", "1"], capture_output=True, text=True, check=True)
            med[cams] = float(r.stdout.split("median ")[-1].split(" cm")[0])
        # True poses still give ~2 cm: the gap between two samplings of the same wall at --stride 2.
        assert med["corrected_cameras"] < 2.5 and med["cameras"] > med["corrected_cameras"] + 3, med

    walls = {}
    for cams in ("cameras", "corrected_cameras"):
        png = os.path.join(tmp, cams + ".png")
        subprocess.run([sys.executable, "-I", SCRIPT, "slice", "--keyframes", kf, "--cameras", cams, "--out", png,
                        "--far", "20"], capture_output=True, text=True, check=True)
        g = cv2.imread(png).max(2)
        rows = g[g.shape[0] // 4 : 3 * g.shape[0] // 4]  # side walls only, away from the end walls
        walls[cams] = np.nonzero((rows > 30).sum(0) > rows.shape[0] // 4)[0]
    assert len(walls["corrected_cameras"]) == 2, walls  # x = -3 and x = 3, one 2 cm column each
    assert len(walls["cameras"]) == 4 and np.ptp(walls["cameras"][:2]) == 5, walls  # each doubled, 10 cm apart
    print("ok: back-projection on walls (max %.2f mm), depths masks, poses shift, slice doubles drifted walls"
          % (worst * 1000))


if __name__ == "__main__":
    main()
