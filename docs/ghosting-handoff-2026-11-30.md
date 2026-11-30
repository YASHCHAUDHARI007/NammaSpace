# Handoff: Floor 1 ghosting work in progress (30 November 2026, 14:55 UTC)

This file lets a new Claude session continue from where the last one stopped. Read it first, then the addendum in [ghosting-analysis-2026-11-30.md](ghosting-analysis-2026-11-30.md), which has the full reasoning and numbers. The user switched accounts because of model limits; nothing else changed.

## Where things stand

**The question.** Why do the Floor 1 Gaussian-splat rooms ghost, and what removes the ghosting? The rooms were trained from Polycam LiDAR keyframes with ARKit poses.

**What is established**, with details in the doc:
1. **Codex's audit** (lines 1–63 of the analysis doc, written by ChatGPT/Codex over SSH) found that the trained models render surfaces 31–63 cm in front of the LiDAR depth in Room 503, Room 501 and the corridor. Room 505 is only 8 cm off.
2. **Pose drift is not the main cause.**
   - Only Room 504's Polycam export has refined `corrected_cameras`. The other rooms were trained on raw ARKit poses, in metres.
   - Measured drift in those rooms is 2.9–6.0 cm, far too small to explain 31–63 cm. On Room 504, raw poses measure 8.4 cm and corrected poses 2.7 cm, which shows the metric works.
   - The evidence is in `docs/evidence/ghosting-2026-11-30/drift-checks.txt` and `drift-slices.jpg`.
3. **The splats fill space the LiDAR sees as empty**, but why Room 505 avoids this is still open. The candidates are people in the frames, textureless corridor walls, and Room 503's MCMC mode. **A dense LiDAR depth loss is the direct test, and it is running now.**

**Running on `nst-n6` at handoff.** Each run uses its baseline's exact settings plus `--depth_dir … --dense_depth_lambda 0.01`. Results go to `~/nammaspace/floor1/analysis/drift-2026-11-30/runs/<run>/`.

| Run | Baseline | Progress at 14:54 UTC | Estimated finish (UTC, shrinks as others finish) | Baseline depth discrepancy |
| --- | --- | --- | --- | ---: |
| `kf_corr6_depth` | `kf_corr5` | 12,418 / 20,000 | ~15:35 | 63 cm |
| `kf_501_depth` | `kf_501g` | 3,996 / 20,000 | ~16:30–17:00 | 37 cm |
| `kf_503_depth` | `kf_503` (MCMC) | 3,821 / 15,000 | ~15:45 | 31 cm |
| `kf_505_depth` | `kf_505` | 3,521 / 15,000 | ~15:40 | 8 cm |
| `kf_504_depth` | `kf_504` (Polycam corrected poses) | 960 / 15,000 | ~16:05 | — |

`kf_504_depth.failed1` and `kf_504_depth.failed2` are two earlier start-up failures caused by the thread limit described below. Ignore them.

**Watchers on `nst-n6`.** They run detached, so they do not depend on any Claude session. When the runs finish, they compare each new model with its baseline:
- `after-run-corridor.log`: corridor results, also written to `compare-depth.json`.
- `after-run-501.log`: Room 501 results, also written to `compare-depth-501.json`.
- `after-run-rooms.log`: 503, 505 and 504 results, also written to `compare-depth-rooms.json`.

The logs are in the analysis folder. Each one ends with:
- **Depth lines**, one per model: the median absolute depth error, its 90th percentile, and the share of pixels rendered more than 15 cm in front of the LiDAR. These come from 12 fixed validation cameras against confidence-255 LiDAR depth, using a copy of Codex's `check_preexport_depth.py`.
- **Validation scores**: each run's `val_step*.json` (PSNR, `cc_psnr`, LPIPS) and `num_GS`.

## Next steps

1. **Read the three logs once they're complete.** Check `runs/<run>/status` for `exit=0`.
2. **Add a results table to the doc's addendum.** The section "Corridor run with dense depth" lists the runs.
3. **Choose by depth consistency first.** RGB scores do not track geometry here: the corridor has the best `cc_psnr` but the worst depth error. Also check LPIPS. Then visually compare renders from the same cameras.
4. **If depth loss helps,** try λ 0.05 on the corridor. Then consider exporting a winner for the web viewer. The existing exporter is `floor1/pipeline/kfexport.sh` → `to_web.py`, but it expects `runs/kf_<name>`. Adapt the paths rather than writing into `floor1/runs/`. Ask the user before replacing any shipped asset.
5. **Not yet done:**
   - Drop frames that contain people, and the blurriest frames, in Room 501.
   - Freeze a contiguous evaluation split.
   - Refine poses by COLMAP bundle adjustment seeded with the ARKit poses. This is secondary, and mostly concerns the corridor's far end.

## Cluster access

**Claude must never type the cluster passwords.** The user opens SSH ControlMaster sockets in their own terminal; Claude reuses them. Each socket lasts 8 hours from when it was opened (around 14:10–14:25 UTC on 30 Nov).

Check whether the sockets are still alive:

```bash
ssh -o ControlPath=~/.ssh/cm-nst -O check nst-cluster
```

```bash
ssh -o ControlPath=~/.ssh/cm-n6 -O check yashchoudhari@nst-n6
```

If either is gone, ask the user to reopen it and type the password themselves. First the login node:

```bash
ssh -o ControlMaster=yes -o ControlPath=~/.ssh/cm-nst -o ControlPersist=8h -fN nst-cluster
```

Then `n6` through it. Type the password promptly, because a slow answer ends with "Broken pipe":

```bash
ssh -o ControlMaster=yes -o ControlPath=~/.ssh/cm-n6 -o ControlPersist=8h -o ProxyCommand='ssh -o ControlPath=~/.ssh/cm-nst -W %h:%p nst-cluster' -fN yashchoudhari@nst-n6
```

To run commands: `ssh -o ControlPath=~/.ssh/cm-n6 yashchoudhari@nst-n6 '...' < /dev/null`.

**Gotchas on `nst-n6`:**
- **Thread limit.** The account allows only 1,024 processes and threads (`ulimit -u`). An uncapped trainer uses about 190, and about 870 were in use at handoff. Start any extra job with `OMP_NUM_THREADS=2 OPENCV_FOR_THREADS_NUM=1`, or it fails with "can't start new thread".
- **Killing processes.** Kill by exact PID. A `pkill -f` pattern also matches the remote `bash -c` running it and ends the session.
- **Launching in the background.** Use `cd …; setsid nohup cmd > log 2>&1 < /dev/null &`, with `;` and not `&&` before it. SSH may still hang, so wrap the call in `timeout` and verify afterwards.
- **Python environments.**
  - `~/nammaspace/venv/bin/python` has OpenCV and scipy, plus the *old* pycolmap. It is the trainer environment.
  - `~/opt/pcm/bin/python` has the official pycolmap but no OpenCV. For `poses --model`, add the venv's OpenCV with `PYTHONPATH=…/drift-2026-11-30/cvlink`.
- **Leave alone:**
  - `~/nammaspace/gsplat-src` (gsplat 1.5.3, which the pipeline uses). The depth loss is in the copy `drift-2026-11-30/gsplat-depth/examples`, applied by `scripts/training/port-dense-depth-gsplat-1.5.3.py`.
  - `floor1/runs/*` (the baselines).
  - `floor1/web/*` (the shipped assets).
- The GPU is an RTX PRO 4000 with 24 GB, of which about 11 GB was in use at handoff.

## In the repo, all uncommitted

- `docs/ghosting-analysis-2026-11-30.md`: Codex's audit plus Claude's addendum.
- `docs/evidence/ghosting-2026-11-30/`: Codex's `audit-facts.json` and `validation-contact.jpg`, plus Claude's `drift-checks.txt` and `drift-slices.jpg`.
- `scripts/training/polycam-depth-for-gsplat.py`: commands `poses`, `slice`, `revisit` and `depths`.
- `scripts/training/test-polycam-depth-for-gsplat.py`: a synthetic self-check. Run it with:

  ```bash
  uv run --python cpython-3.12-macos-aarch64-none --with numpy --with opencv-python-headless --with pycolmap --with scipy python -I scripts/training/test-polycam-depth-for-gsplat.py
  ```

- `scripts/training/port-dense-depth-gsplat-1.5.3.py`.
- This file.

The user has not asked for a commit yet. Ask before committing.
