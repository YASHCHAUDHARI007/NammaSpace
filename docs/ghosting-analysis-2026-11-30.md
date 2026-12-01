# Ghosting analysis of the current Floor 1 models

Checked on 30 November 2026 in `/home/yashchoudhari/nammaspace` on `nst-n6`, through `nst-cluster`. This is the current training workspace. The five server exports match the five assets in the local viewer by SHA-256. The GPU was idle at the start and after the diagnostic renders.

The main problem is in the reconstruction. Saved validation renders already contain blurred furniture, doubled edges, and distorted ceilings. The source frames also contain people and large exposure changes. The strongest next step is to clean the inputs and train with the existing per-frame LiDAR depth. Repeating the same image-only training with more splats does not address these causes.

The checked facts and per-frame measurements are in [audit-facts.json](evidence/ghosting-2026-11-30/audit-facts.json). The following sheet shows three saved validation views per model. Each pair has the source image on the left and the training render on the right.

![Source images and saved validation renders](evidence/ghosting-2026-11-30/validation-contact.jpg)

These are the current model sources and their saved RGB validation results:

| Viewer asset | Server run | Input images | Strategy | Steps | PSNR ↑ | LPIPS ↓ |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| Room 501 | `kf_501g` | 2,028 LiDAR keyframes | Default densification | 20,000 | 13.48 | 0.705 |
| Corridor | `kf_corr5` | 1,128 LiDAR keyframes | Default densification | 20,000 | 19.12 | 0.448 |
| Room 503 | `kf_503` | 546 LiDAR keyframes | MCMC | 15,000 | 18.32 | 0.496 |
| Room 505 | `kf_505` | 636 LiDAR keyframes | Default densification | 15,000 | 20.28 | 0.430 |
| Room 504 | `504i` | 1,062 registered video images | MCMC | 10,000 | 24.83 | 0.227 |

The data and validation cameras differ between rows. These numbers describe each run; they do not prove that one training strategy is better. Room 502 uses a copy of Room 501 and has no independent reconstruction.

All five saved configs have `pose_opt: false` and `depth_loss: false`. The four keyframe pipelines use LiDAR points to initialize the splats. They do not constrain the trained splats to the depth images. The current viewer description also calls all keyframe models MCMC models, although three of the shipped runs used default densification.

The keyframe converter writes camera poses and 400,000 initial points, but no feature observations or tracks. Its reported zero reprojection error therefore does not measure pose accuracy. The trainer's existing `depth_loss` reads sparse COLMAP tracks. With these keyframe models, those tracks are empty and the patched trainer gives them zero depth loss. Enabling that flag alone will not use the PNG depth maps.

The source export already has the needed paired data: 1,024 × 768 RGB images, 256 × 192 depth PNGs in millimetres, confidence PNGs, intrinsics, and camera poses. Direct depth supervision is simpler here than the separate-video/Stray Scanner alignment proposed in the older research report. The observed confidence values are 0, 54, and 255. Use 255 for the first conservative depth experiment.

The converter keeps every frame with its default `min-blur` value of zero. The inspected training path has no person masks. Room 501 includes seated people and a frame dominated by dark clothing. A corridor frame includes a person close to the lens. Consecutive Room 501 images also show a large exposure change. These observations support filtering or masking dynamic content and checking exposure before another run.

Many metadata records have `world_mapping_status: limited`: 1,120 of 2,028 in Room 501 and 798 of 1,128 in the corridor. This is a mapping-state field, not proof of lost tracking. Do not reject all of these frames on that field alone.

A small pose check used SIFT matches, confident source depth, geometric outlier rejection, and adjacent-frame PnP. Only 4–13 of 20 attempted pairs per room had enough usable matches. Median reprojection discrepancies were about 1.4–2.5 pixels at 512-pixel image width. This supports testing constrained pose refinement, but it cannot establish long-route drift or identify all bad cameras.

A second check compared rendered expected camera-z depth with the paired LiDAR depth. It sampled 12 validation cameras per room. It kept confidence-255 depth between 0.3 and 4 m, excluded local depth discontinuities, and required rendered alpha above 0.9. The table reports the median of the per-frame statistics.

| Current exported model | Frames with enough valid pixels | Median absolute depth discrepancy | 90th-percentile discrepancy | Pixels rendered over 15 cm in front of LiDAR |
| --- | ---: | ---: | ---: | ---: |
| Room 501 | 12 | 37 cm | 83 cm | 88% |
| Corridor | 12 | 63 cm | 128 cm | 97% |
| Room 503 | 12 | 31 cm | 56 cm | 77% |
| Room 505 | 12 | 8 cm | 22 cm | 17% |
| Room 504 | 11 | 13 cm | 50 cm | 20% |

These are consistency checks against the available LiDAR, not independent measurements of the physical room. Expected depth averages Gaussian contributions. Depth noise, dynamic content, alignment, and missing thin surfaces can affect it. Room 504 uses video cameras for training, so its depth comparison uses a separate LiDAR camera sequence. The LiDAR initialization also contains data from the nominal validation frames. Treat these measurements as diagnostics, not a blind reconstruction benchmark.

The coordinate check found agreement between converted cameras and the aligned source poses to within approximately `1e-4` in matrix entries for the four keyframe models. Native training PLYs were also rendered with the same effective 5 cm near plane in metres. Room 501 had a 37 cm median depth discrepancy before export; the corridor had 64 cm. The exported values are 37 cm and 63 cm. Thus the large discrepancy is already present in training and is not explained by export filtering. An initial comparison used different effective near planes in normalized coordinates; the saved final measurements correct that mismatch.

Export removes many low-opacity splats: 210,515 of 450,353 in the corridor and 286,089 of 666,036 in Room 501 are below opacity 0.02. A controlled opacity-only render produced nearly the same median depth discrepancies. Increasing the opacity cutoff or deleting large splats is therefore not supported as the main fix. A larger near plane can hide some nearby artifacts, but it also clips real furniture.

The next experiments should proceed in this order:

1. **Freeze an evaluation set.** Use a complete route or contiguous capture section outside training. Split before point-cloud fusion. Keep static RGB references, confident depth references, and fixed viewer views along the intended walking route. Record thin furniture, door frames, ceilings, and near-camera objects separately.
2. **Clean the source set.** Mask people in both RGB and depth. Remove frames dominated by people or severe blur. Check focus changes and repeated views. Keep enough overlap around each object. Use sharp alternative video frames where they can be registered reliably. Review exposure outliers; bilateral-grid correction cannot recover clipped highlights or missing background.
3. **Add native per-frame depth supervision.** Load each matching depth and confidence PNG. Convert millimetres to metres. Scale intrinsics to the depth resolution. Apply the same scene normalization to measured and rendered depth. Start with confidence 255, the 0.3–4 m range, and edge exclusion. Use a robust depth loss and log its magnitude and valid-pixel count. Confirm that the loss is nonzero and has gradients before a full run. Do not copy sparse-depth loss weights without checking their units and magnitude.
4. **Test pose refinement with constraints.** First validate RGB/depth alignment on static features. Use ARKit poses as priors during feature matching and bundle adjustment, or test small regularized pose updates in the trainer. Preserve the LiDAR metric frame. Check loop closure and held-out feature residuals. Avoid unconstrained camera motion that can reduce image loss while damaging scale or alignment.
5. **Compare controlled runs.** Begin with the corridor and Room 501. Compare cleaned RGB training, cleaned RGB plus depth, and that same setup plus constrained pose refinement. Keep the split, seed, resolution, export, and evaluation views fixed. Select by depth consistency, LPIPS on static pixels, and visible edge stability. A lower RGB loss alone is insufficient.
6. **Add missing views where the evidence requires them.** Check where the camera route lacks coverage around chair backs, desk edges, and the intended viewer height. Capture those areas from overlapping viewpoints in an empty room. Keep all furniture fixed. Restrict navigation to supported views if a recapture is not available.

Keep the current checkpoints and web exports as the baseline. Write each experiment to a new run directory. Compare native PLY, aligned PLY, and browser output at the same cameras before replacing an asset. More GPU memory is useful only when it supports a validated increase in resolution or model capacity. It does not supply missing geometry constraints.

The server evidence is saved under `/home/yashchoudhari/nammaspace/floor1/analysis/ghosting-2026-11-30/`. It includes the pose-check script, rendered-depth scripts, per-frame JSON results, the source/render contact sheet, and the config snapshot. This analysis used diagnostic renders and left the existing training runs, captures, and shipped assets intact. Ghosting remains to be reduced and validated by the controlled experiments above.

## Addendum, 30 November 2026 (evening): pose drift is measured and is not the main cause

The checks were run on `nst-n6` in `floor1/analysis/drift-2026-11-30/` with the new tool `scripts/training/polycam-depth-for-gsplat.py`. They read the raw captures and the training models and changed no existing run, capture or asset. No training ran. The outputs are copied to [drift-checks.txt](evidence/ghosting-2026-11-30/drift-checks.txt) and [drift-slices.jpg](evidence/ghosting-2026-11-30/drift-slices.jpg).

### Which poses the models use

`floor1/pipeline/kf_to_colmap.py` already prefers Polycam's `keyframes/corrected_cameras`, which are refined after capture, when they exist. Only the Room 504 export has them. The corridor, 501, 503 and 505 exports contain only the raw ARKit `cameras`, so those models were trained on raw ARKit poses. `poses --model` confirms this: each model matches its raw poses to within 0.2 cm, at a scale of 1.0000, so the models are in metres.

Room 504 shows how far raw ARKit can drift on this floor with this phone and app. Polycam's corrected camera centres differ from the raw ones by a median of 10.3 cm, a 90th percentile of 33 cm, and up to 49 cm.

### How much the ghosting rooms drift

**`revisit`** measures drift directly. For a sample of frames, it takes the median distance from each frame's confident LiDAR points to the same surfaces as seen by frames at least 100 frames away in capture order. With consistent poses, the result is the depth-noise and sampling floor. Drift adds to it.

**`slice`** shows the same thing as a picture. A top-down view of all back-projected depth, coloured by capture time, shows drift as walls and furniture drawn more than once.

| Capture and poses | Revisit distance, median of frames | 90th percentile | Depth discrepancy of the trained model |
| --- | ---: | ---: | ---: |
| Room 504, Polycam corrected | 2.7 cm | 17 cm | — |
| Room 504, raw ARKit | 8.4 cm | 24 cm | —¹ |
| Room 503, raw ARKit | 2.9 cm | 13 cm | 31 cm |
| Room 505, raw ARKit | 3.5 cm | 18 cm | 8 cm |
| Room 501, raw ARKit | 4.1 cm | 17 cm | 37 cm |
| Corridor, raw ARKit | 6.0 cm | 23 cm | 63 cm |

¹ The shipped Room 504 model, `504i`, was trained on video cameras, not on either keyframe pose set. Its 13 cm discrepancy is therefore not comparable with these rows.

`revisit` only sees surfaces that the capture returns to:
- In the corridor, 62 of about 226 sampled frames had no surface seen 100+ frames apart.
- Drift beyond the 0.5 m search radius is dropped.
- Slow drift along a route that never loops back does not show up.

That kind of drift also produces no local disagreement between frames, so it does not change the conclusion below. Still, 6 cm is not an upper bound for the whole corridor.

![Top-down depth slices coloured by capture time](evidence/ghosting-2026-11-30/drift-slices.jpg)

The metric separates good poses from drifting ones: Room 504's raw poses give 8.4 cm, and its corrected poses give 2.7 cm. In the slices, the raw 504 walls fan out and the chairs appear twice, while the corrected ones tighten.

The ghosting rooms drift much less than raw 504, at 2.9–6.0 cm. Their slices show single walls with small coloured fringes. The corridor drifts most, and its far end is visibly doubled. Even so, 3–6 cm of drift cannot produce median depth discrepancies of 31–63 cm. Room 503 drifts least, yet its discrepancy is 31 cm. **Pose drift is real but secondary.**

The large discrepancies are therefore in the trained splats: 77–97% of pixels render more than 15 cm in front of the LiDAR, in space it sees as empty. Why Room 503, Room 501 and the corridor do this while Room 505 does not is still open. Room 505 had no free-space constraint either. The data points to three candidates:
- people in Room 501 and the corridor;
- long, textureless corridor walls;
- Room 503's MCMC training against Room 505's default densification.

A dense depth loss penalises splats in front of measured surfaces, so a corridor run with it is the direct test. This revises the earlier version of this addendum, which put pose refinement first. The order of steps 3 and 4 above stands.

Two more observations bear on choosing between runs:
- RGB scores do not track geometry here. The corridor has the best colour-corrected validation PSNR of the ARKit rooms, 23.5, yet the worst depth discrepancy. Room 501 is at 19.1 and Room 505 at 21.7. Choose between runs by depth consistency first, as step 5 says.
- `kf_504`, trained on Polycam's corrected poses, reaches only a colour-corrected PSNR of 20.5, against 26.1 for the video model `504i`. Its training settings were not checked, so this suggests, but does not show, that corrected poses alone do not make a good keyframe model.

### Depth maps are ready for the corridor

`depths` wrote one map for each of the 1,128 corridor training images to `floor1/analysis/drift-2026-11-30/depths/corridor/` (216 MB). A median of 66% of pixels per map are measured. Each map keeps confidence 255 only, between 0.3 and 4 m, and away from depth steps over 10 cm. File names match the training images (`<timestamp>.npy`).

### Corridor run with dense depth

All of this is under `floor1/analysis/drift-2026-11-30/` on `nst-n6`.

1. **Port.** `scripts/training/gsplat-dense-depth.patch` targets gsplat 1.6.0 and does not apply to the cluster's 1.5.3 (`937e299`). `scripts/training/port-dense-depth-gsplat-1.5.3.py` applies the same loader and loss by exact-text edits. It was run in a copy, `gsplat-depth/examples`. The pipeline's own `gsplat-src` is unchanged.

   A CPU load of real corridor samples checked the depth maps: they arrive at the full 1024 × 768 image size, with medians of 1.6–3.2 m after undoing the world scale of 0.1013.
2. **Smoke test.** 300 steps exited cleanly. `train/dense_depthloss` was 1.2, 3.5 and 1.1 at steps 0, 100 and 200, with 80–96% of pixels valid in those frames. At λ 0.01 the depth term adds about 6–13% of the total loss.
3. **Full run `runs/kf_corr6_depth`.** It started at 14:28 UTC with the `kftrain7.sh` settings for `kf_corr5` plus `--depth_dir depths/corridor --dense_depth_lambda 0.01`, using `run_corr6_depth.sh`. At step 100, `train/dense_depthloss` was 4.10. By step 1,200 it averaged 0.92, and the RGB L1 also fell.
   **Room 501 in parallel, `runs/kf_501_depth`.** It started at 14:35 UTC with the `kf_501g` settings plus `--depth_dir depths/501`, using `run_501_depth.sh`. `depths` wrote maps for all 2,028 images, with a median of 60% of pixels measured. At step 100, `train/dense_depthloss` was 0.76, with 68% of pixels valid. Both runs share the GPU, using 6.3 of 24 GB. `compare_depth_501.py` and `after_run_501.sh` compare it with `kf_501g`.
   **Rooms 503, 505 and 504 in parallel**, using `run_room_depth.sh` with each baseline's own settings plus the depth flags:

   | Run | Baseline settings | Steps | Depth maps | `train/dense_depthloss` at step 100 |
   | --- | --- | ---: | --- | ---: |
   | `kf_503_depth` | MCMC, opacity_reg 0.01, cap 1.5M | 15,000 | 546 maps, median 47% of pixels measured | 0.11 |
   | `kf_505_depth` | default, opacity_reg 0.01, grow_grad2d 0.0004 | 15,000 | 636 maps, median 59% of pixels measured | 0.42 |
   | `kf_504_depth` | default, as 505; Polycam corrected poses | 15,000 | 988 maps, median 52% of pixels measured | 0.19 |

   The account is limited to 1,024 processes and threads (`ulimit -u`). Each uncapped run uses about 190 threads: about 93 in the trainer and 24 in each of four data-loader workers on 24 cores. The fifth run therefore failed twice with "can't start new thread". It now runs with `OMP_NUM_THREADS=2 OPENCV_FOR_THREADS_NUM=1` and uses about 30 threads. Cap the threads this way when running several trainers at once. `after_run_rooms.sh` and `compare_depth_rooms.py` compare these runs with `kf_503`, `kf_505` and `kf_504`.
4. **Compare with `kf_corr5`.** `compare_depth.py` is Codex's `check_preexport_depth.py`, pointed at both runs and writing to this folder. It renders each native training PLY at the same 12 validation cameras and compares it with confident LiDAR depth. `after_run.sh` runs it when training ends. Then try λ 0.05.

   **Pass condition, written at 15:08 UTC before any result.** The depth check is close to what these runs optimise. The validation frames are every 25th frame on the same path, their neighbours' LiDAR is now supervised, and the LiDAR initialisation already contains the validation frames' points. A large drop in depth discrepancy is therefore expected; it shows that the loss works, not that ghosting is gone. A run counts as an improvement only if all three hold:
   - its median depth discrepancy and its share of pixels more than 15 cm in front of the LiDAR both fall;
   - its LPIPS and colour-corrected PSNR are no worse than the baseline's, beyond noise of about 0.01 LPIPS and 0.3 dB;
   - renders from the same cameras show fewer doubled edges and floaters, both on the capture path and from viewpoints shifted off it.

   Room 505, at 8 cm already, is the control for how much image quality the depth term costs. Run λ 0.05 only if the corridor passes.

   **Corridor result: it passes.** `kf_corr6_depth` finished cleanly at 15:35 UTC. Both models were measured at the same 12 cameras on the same validation split:

   | | `kf_corr5` (baseline) | `kf_corr6_depth` (λ 0.01) |
   | --- | ---: | ---: |
   | Median absolute depth discrepancy | 64 cm | **3.0 cm** |
   | 90th-percentile discrepancy | 128 cm | 9.4 cm |
   | Pixels more than 15 cm in front of LiDAR | 97% | 1.7% |
   | Pixels more than 15 cm behind LiDAR | 0% | 0.04% |
   | PSNR / colour-corrected PSNR ↑ | 19.12 / 23.55 | 19.82 / 24.22 |
   | LPIPS / colour-corrected LPIPS ↓ | 0.448 / 0.420 | 0.420 / 0.401 |
   | Splats | 450,353 | 602,438 |

   Depth consistency improved by a factor of 20, and image quality rose instead of falling. The depth run also grew 34% more splats under the same densification settings. That may account for part of the image-quality gain, but not for the change in depth.

   The renders show the same thing. The validation sheet shows ground truth, baseline and depth run. `render_offset_views.py` renders each native PLY from 6 validation cameras, on the capture path and shifted 0.4 m right and 0.2 m up. It renders without the bilateral grid, as the web viewer does.
   - **Fixed.** The worst ghost was the blue door at the corridor's far end (validation image 18, camera 450), which the baseline smears into the middle of the corridor. The depth run puts it at the end of the corridor, on the path and off it. Off the path, the ceiling pipe (camera 675) stays sharp instead of dissolving, and the far corridor (camera 225) is crisper.
   - **Not fixed.** A person close to the lens (validation image 45, camera 1125) still becomes a smear off the path. Depth loss cannot remove a person who is in the images; those frames have to be dropped (step 5).
   - **New.** A dark-green floater appears at the bottom left of the stairs (camera 0), on the path and off it.

   ![Corridor validation views: ground truth, baseline, depth run](evidence/ghosting-2026-11-30/depth-corridor-val.jpg)

   ![Corridor native renders, on the path and shifted off it: baseline and depth run](evidence/ghosting-2026-11-30/depth-corridor-offset.jpg)

   The 3.0 cm median is below the corridor's 6.0 cm revisit distance, so the remaining discrepancy is at the level of the LiDAR's own consistency. A larger λ has little geometry left to gain. It can still show whether stronger weight removes floaters like the one on the stairs, and what it costs in image quality. **λ 0.05** has been running since 15:37 UTC as `runs/kf_corr7_depth`, with `run_corr7_depth.sh` and threads capped. `after_run_corr7.sh` compares it with both corridor runs in `after-run-corr7.log` and `compare-depth-corr7.json`, then renders `offset-corr6-vs-corr7.jpg`.

   **λ 0.05 gains nothing; keep λ 0.01.** `kf_corr7_depth` finished cleanly at 16:51 UTC:
   - **Depth.** A median of 2.9 cm against 3.0 cm, with 2.3% of pixels more than 15 cm in front, against 1.7%.
   - **Image quality.** Colour-corrected PSNR is 24.21 against 24.22, and LPIPS is 0.428 against 0.420.
   - **Splats.** 708,885 against 602,438.
   - **Renders.** It keeps the stair floater. It adds a green tint on the lift door and a streaky floater off the path at camera 900.

   As expected from the drift floor, more depth weight has nothing left to fix. `kf_corr6_depth` is the corridor candidate.

   **Rooms 503, 505 and 504: depth passes, the renders barely change.** All three finished cleanly by 15:59 UTC. Each was measured against its own baseline. These numbers come from the native training PLYs, so Room 503's baseline reads 35 cm here, against 31 cm for the exported model in Codex's table.

   | Room | Median depth discrepancy | >15 cm in front of LiDAR | Colour-corrected PSNR ↑ | LPIPS ↓ | Splats |
   | --- | --- | --- | --- | --- | --- |
   | 503 (MCMC) | 35 → **7.3 cm** | 65% → 16% | 19.84 → 20.02 | 0.496 → 0.486 | 1.5M → 1.5M |
   | 505 (control) | 8.4 → **2.6 cm** | 17% → 4.3% | 21.72 → 21.71 | 0.430 → 0.426 | 564k → 607k |
   | 504 (Polycam corrected poses) | 15 → **3.7 cm** | 48% → 10% | 20.53 → 20.45 | 0.584 → 0.580 | 523k → 568k |

   The first two conditions hold everywhere:
   - **No splat-count confound.** Room 503's MCMC cap holds both runs at exactly 1.5M splats, and depth still improves fivefold.
   - **No image-quality cost.** Room 505, the control, keeps its image quality to within 0.01 dB.

   The third condition fails for the rooms. In Room 503 both models show the same radial streaks and doubled chairs, on the path and off it (validation images 4 and 16, camera 400), while the ground-truth photos are sharp. The depth run is only slightly cleaner in places, such as the far wall in validation image 21. The sheets for 505 and 504 on the cluster (`offset-505.jpg`, `offset-504.jpg`, `val-*.jpg`) show the same. Room 504 streaks just as much despite Polycam's corrected poses.

   ![Room 503 validation views: ground truth, baseline, depth run](evidence/ghosting-2026-11-30/depth-503-val.jpg)

   ![Room 503 native renders, on the path and shifted off it: baseline and depth run](evidence/ghosting-2026-11-30/depth-503-offset.jpg)

   **Room 501: it passes.** `kf_501_depth` finished cleanly at 16:38 UTC:

   | | `kf_501g` (baseline) | `kf_501_depth` (λ 0.01) |
   | --- | ---: | ---: |
   | Median depth discrepancy | 37 cm | **3.4 cm** |
   | 90th-percentile discrepancy | 84 cm | 17 cm |
   | Pixels more than 15 cm in front of LiDAR | 89% | 11% |
   | PSNR / colour-corrected PSNR ↑ | 13.48 / 19.08 | 13.95 / 19.39 |
   | LPIPS / colour-corrected LPIPS ↓ | 0.705 / 0.626 | 0.691 / 0.626 |
   | Splats | 666,036 | 892,893 |

   The renders improve where the baseline had large near-camera floaters:
   - **Camera 800, validation image 32.** The baseline renders a flat blue-grey surface where the desk should be; the depth run shows the desk.
   - **Camera 0.** A brown smear covers half the baseline frame, and almost all of it off the path. The depth run shows the room and the lectern.

   What remains: exposure problems (camera 1200), people (validation images 16 and 81) and general softness. Like the corridor, Room 501's worst ghosts were splats in free space, and the depth loss removes them.

   ![Room 501 native renders, on the path and shifted off it: baseline and depth run](evidence/ghosting-2026-11-30/depth-501-offset.jpg)

   **What this means.** The 31–63 cm depth discrepancy in Codex's audit was real, and the depth loss removes it. It caused the far-field ghosts in the corridor and the near-camera floaters in Room 501. It is not what makes Rooms 503, 504 and 505 look doubled and smeared. That artefact is already in held-out views on the capture path, at a scale of a few pixels: chair legs drawn twice, edges streaked. This matches Codex's SIFT check, which found 1.4–2.5 px reprojection discrepancies at 512 px width between adjacent ARKit-posed frames, or about 3–5 px at the 1024 px training width. The LiDAR `revisit` metric cannot see this kind of error. It compares LiDAR with LiDAR under the same poses, so errors in RGB timing, rolling shutter or intrinsics leave it unchanged. Room 504 gives a pointer. The same room trained on 1,062 COLMAP-registered video frames (`504i`) reaches LPIPS 0.227, against 0.58 for either keyframe model. COLMAP registers cameras from the RGB images themselves. This is a hypothesis, not a measurement: `504i` also differs in its images and their sharpness.

   **Three checks on Room 503, no training (16:10 UTC):**
   - **Camera model: ruled out.** `cameras.txt` is PINHOLE with per-frame focal lengths, 480 distinct values over 546 frames. No shared or distorted camera model.
   - **Blur: partly.** Polycam's `blur_score` agrees with the variance of the Laplacian (r = 0.88), so the converter's existing `--min-blur` can filter by it. The median keyframe is only somewhat softer than Room 503's own video frames: a Laplacian variance of 417, against 534. The blurry tail is much heavier, with a 10th percentile of 121 against 246. Some of the lowest scores are real motion blur; others are blank whiteboards.
   - **Training views: the models cannot reproduce them.** `render_train_views.py` renders six training cameras whose source frames are among the sharpest quarter. Both models still smear the door and the chairs. On frame 126 they draw the ceiling grid twice, offset, although the source frame is sharp, with a Laplacian variance of 2,094. View extrapolation would leave training views sharp, so it is not the main cause. The training frames disagree with one another. Crisp doubled lines point to misalignment more than to blur, which would only soften them.

   **Next test: pose refinement with the depth loss, Room 503.** gsplat's `--pose_opt` learns a correction per training camera. The depth loss is computed at the corrected camera, so the LiDAR keeps the corrections tied to the measured geometry. The default `pose_opt_lr` of 1e-5, decaying to 1% over the run, can move a camera only by about a millimetre: each frame is sampled about 29 times in 15,000 steps. Fixing 3–5 px needs about 1 cm and 0.3°. Two runs therefore use the Room 503 depth settings with `--pose_opt` at learning rates of 1e-4 (`kf_503_pose4`) and 1e-3 (`kf_503_pose3`).

   **Pass condition for this test, written before launch.** gsplat evaluates validation views at their original ARKit poses, which pose refinement does not correct. Validation PSNR and LPIPS can therefore get worse even if the model gets sharper, so they do not decide this test. It passes if:
   - training-view renders of the same sharp frames lose the doubled grid and the smeared chairs;
   - the off-path sheet is cleaner than `kf_503_depth`'s;
   - the learned corrections are of the expected size, centimetres and fractions of a degree, not decimetres;
   - the depth discrepancy stays near 7 cm.

   **`kf_503_pose3` (lr 1e-3) diverged and was stopped at step 9,200 (16:44 UTC).** From step 3,000 its cameras wandered away from the measured geometry. Its TensorBoard `train/dense_depthloss` rose from 0.3 to 1–3, ten times the depth-only run's 0.16–0.31. Its image L1 rose from 0.086 to 0.137 instead of falling, and it slowed from 6.4 to 1.6 iterations per second. `kf_503_pose4` (lr 1e-4) kept its depth loss at the depth-only level (0.13–0.24) and fitted the training images better: an L1 of 0.041–0.048 against 0.046–0.058 over steps 7,000–10,000. A lower training loss alone can also come from overfitting, so the render checks above decide.

   **`kf_503_pose4` passes all four conditions.** It finished cleanly at 16:52 UTC.

   | Room 503 | `kf_503_depth` | `kf_503_pose4` (depth + `--pose_opt`, lr 1e-4) |
   | --- | ---: | ---: |
   | Median depth discrepancy | 7.3 cm | **6.6 cm** |
   | Pixels more than 15 cm in front / behind LiDAR | 16% / 6.7% | 13% / 3.8% |
   | Validation colour-corrected PSNR ↑ (at uncorrected poses) | 20.02 | 18.69 |
   | Validation LPIPS / colour-corrected LPIPS ↓ (at uncorrected poses) | 0.486 / 0.469 | **0.440 / 0.436** |
   | Learned camera corrections, median (p90, max) | — | 2.2 cm (3.6, 5.3) and 0.33° (0.61°, 0.95°) |

   1. **Training views.** The same six sharp training frames, rendered at their original, uncorrected poses, are now sharp. The ceiling grid in frames 126 and 266 is drawn once, the door in frame 1 shows its handle, and the chairs in frames 308 and 530 are crisp. The model itself has become consistent.
   2. **Off-path views.** The room through the door (camera 0), the chairs (camera 100) and the rows of desks (camera 525) are cleaner. The steepest ceiling view off the path (camera 200) still streaks, and the chairs at camera 400 are less doubled but still soft.
   3. **Correction size.** The corrections are the expected size: 0.33° is about 4 px at this focal length, inside the 3–5 px that Codex's SIFT check found.
   4. **Depth.** It improved slightly, from 7.3 to 6.6 cm.

   The PSNR drop is the expected artefact: validation views keep their ARKit poses, which are off by the same few pixels. LPIPS tolerates small shifts but penalises blur and doubling, and it improved by 0.046 despite the pose mismatch. For the web viewer this does not matter, because the viewer's camera is free; only the splats are exported.

   **Conclusion for Room 503.** The doubling came from ARKit camera poses that are off by about 2 cm and 0.3°, about 4 px. That is too small for the LiDAR revisit check to see, and large enough to draw every edge twice. Per-camera pose refinement, held to the LiDAR by the depth loss, removes most of it. The learning rate matters: 1e-3 diverged and 1e-4 worked.

   ![Room 503 training cameras: ground truth, depth only, depth plus pose refinement](evidence/ghosting-2026-11-30/pose-503-train.jpg)

   ![Room 503 native renders, on the path and shifted off it: depth only and depth plus pose refinement](evidence/ghosting-2026-11-30/pose-503-offset.jpg)

   The largest corrections fall on consecutive training frames, 135–143. That suggests one stretch of the capture where ARKit slipped, rather than noise.

   **The same recipe on the other four scenes (written at 16:56 UTC, before the 16:57 launch).** The pose learning rate acts in normalised units, and how often each camera is updated depends on the frame count. Each scene's rate is therefore chosen to keep its capacity to move cameras within 0.5–2× of what worked in Room 503. Capacity is lr × samples per frame for rotation, divided by the scene scale for translation.

   | Run | Depth-only baseline | Scale | Samples per frame | Pose lr | Rotation / translation capacity vs 503 |
   | --- | --- | ---: | ---: | ---: | --- |
   | `kf_505_pose4` | `kf_505_depth` | 0.215 | 24.6 | 1e-4 | 0.86× / 1.27× |
   | `kf_504_pose4` | `kf_504_depth` | 0.230 | 15.8 | 1e-4 | 0.55× / 0.77× |
   | `kf_501_pose` | `kf_501_depth` | 0.179 | 10.3 | 2e-4 | 0.72× / 1.28× |
   | `kf_corr_pose4` | `kf_corr6_depth` | 0.101 | 18.5 | 1e-4 | 0.65× / 2.0× |

   - **Pass condition.** The same four conditions as Room 503.
   - **Divergence rule.** At about step 4,000, compare each run's TensorBoard `train/dense_depthloss` with its depth-only run over the same steps. Stop the run, by exact PID, if the ratio is above about 3×. Room 503's lr 1e-3 run showed its failure this way by step 3,000–4,000. The corridor, at twice Room 503's translation capacity and least constrained along its own length, is the most likely to fail.
   - **What each run can show.**
     - **Room 504.** It already uses Polycam's corrected poses, which pass the 2.7 cm revisit check. If refinement still sharpens it, the few-pixel misalignment survives Polycam's correction. That would point to something specific to the RGB images, such as frame timing, rather than drift.
     - **Room 501.** It has people in its frames. Check whether its largest corrections fall on frames dominated by people; such corrections would fit a moving person rather than fix a pose.

   **Shipped at 17:08 UTC (22:38 IST), with the user's approval, before an 11 pm IST deadline.** `public/scenes/floor1-corridor.ksplat` is now `kf_corr6_depth`, `floor1-501.ksplat` (also shown as 502) is `kf_501_depth`, and `floor1-503.ksplat` is `kf_503_pose4`. Each was exported with the pipeline's usual `to_web.py --margin 0.3 --occ-crop 0.4 --max-n 1200000` and the ksplat converter, into `analysis/drift-2026-11-30/export/` on `nst-n6`. `floor1/web` there is unchanged. Rooms 504 (`504i`, the video model) and 505 are unchanged. All six assets load in the local viewer without console errors. The previous assets are in git history.

   `after_run_pose.sh` watches each run and writes `compare-depth-<run>.log` and `.json`, the validation scores, the correction sizes with the five largest, and `offset-<run>.jpg` and `train-<run>.jpg`.

   **Divergence check, 17:24 UTC.** Over the latest 1,500 steps, each run's dense depth loss divided by its depth-only run's was 0.62 for 505, 0.73 for 504, 1.07 for 501 and 0.65 for the corridor. None was near the 3× stop threshold.

   **Rooms 505 and 504 pass all four conditions.** Both finished cleanly, at 17:48 and 17:57 UTC. Validation scores are at the uncorrected poses, as for 503.

   | | 505: depth only → + pose | 504: depth only → + pose |
   | --- | --- | --- |
   | Median depth discrepancy | 2.6 → 3.0 cm | 3.7 → 3.5 cm |
   | Pixels more than 15 cm in front of LiDAR | 4.3% → 3.2% | 10% → 7.9% |
   | LPIPS / colour-corrected LPIPS ↓ | 0.426 / 0.415 → **0.391 / 0.385** | 0.580 / 0.566 → **0.530 / 0.522** |
   | Colour-corrected PSNR ↑ | 21.71 → 20.02 | 20.45 → 19.49 |
   | Corrections, median (p90, max) | 2.7 cm (4.4, 8.1), 0.30° (0.51°, 0.79°) | 2.1 cm (3.5, 4.8), 0.25° (0.43°, 0.67°) |
   | Splats | 606,677 → 757,731 | 568,375 → 744,145 |

   - **Training views.** The sharp training frames come out crisp.
     - **505:** the air-conditioner grille loses its doubled lines (frame 297), and the extinguisher, desks and rows of seats are sharp (frames 91, 389 and 635).
     - **504:** the gain is larger. The "BUILD" mural is readable instead of doubled (frame 895), the chairs are crisp instead of smeared (frames 221 and 790), and a wall smear disappears (frame 987).
   - **Off-path views.** These are cleaner too.
     - **504:** the chairs at cameras 175 and 775.
     - **505:** the desk and laptop at camera 250, the lectern at camera 375 and the room through the door at camera 0. A dark, person-shaped floater remains at 505's camera 625.
   - **Confound.** Unlike Room 503, which was held at a 1.5M-splat cap, both runs grew 25–31% more splats. That may account for part of the LPIPS gain, though not for the training views losing their doubled lines.
   - **Room 504 answers the open question.** It was trained on Polycam's corrected poses, which pass the 2.7 cm revisit check, and it still needed corrections of 2.1 cm and 0.25° and became much sharper. The few-pixel misalignment therefore survives Polycam's correction. It is specific to the RGB frames, for example frame timing or rolling shutter, rather than drift.
   - **What to ship.**
     - **505:** `kf_505_pose4` replaced the shipped `kf_505` in `public/scenes/floor1-505.ksplat` at 18:05 UTC (23:35 IST), with the user's approval. It was exported with the same `to_web.py` settings: 539,501 splats, 25.9 MB. It loads in the local viewer without errors and renders aligned at the spawn point.
     - **504:** the video model `504i` stays. Its LPIPS of 0.23, measured on its own validation frames, is far better than any keyframe model.

   **Corridor passes, modestly; Room 501 fails.** Both finished cleanly, at 18:10 and 18:21 UTC.

   | | Corridor: depth only → + pose (lr 1e-4) | 501: depth only → + pose (lr 2e-4) |
   | --- | --- | --- |
   | Median depth discrepancy | 3.0 → 3.7 cm | 3.4 → 4.6 cm |
   | Pixels more than 15 cm in front / behind LiDAR | 1.7% / 0.04% → 1.4% / 2.0% | 11.5% / 0.2% → 11.0% / 0.06% |
   | LPIPS / colour-corrected LPIPS ↓ | 0.420 / 0.401 → **0.398 / 0.384** | 0.691 / 0.626 → 0.708 / 0.647 (worse) |
   | Corrections, median (p90, max) | 3.4 cm (5.9, 12.2), 0.25° (0.45°, 0.77°) | 4.1 cm (7.0, 11.3), 0.43° (0.72°, 1.15°) |
   | Splats | 602,438 → 679,022 | 892,893 → 872,885 |

   - **Corridor.**
     - **Training views.** They are crisper: the poster text in frame 202 becomes readable, and the plants, doors and stairs in frames 442, 728 and 909 sharpen.
     - **Off-path views.** These are cleaner at cameras 225 and 450.
     - **Not fixed.** The stair floater and the person close to the lens remain.
     - **Correction size.** The largest corrections, about 10–12 cm, fall on late frames near the far end, where the drift slices already showed doubling.
   - **Room 501.**
     - **Training views.** These improve only marginally, and people in frames 1681 and 2008 still smear. Depth and LPIPS both got worse.
     - **Where the largest corrections fall.** Not on frames dominated by people. All five are near-black ceiling shots with only light strips, or one over-exposed white wall. Those frames give the image loss almost no texture to pin a pose, so the corrections wander there.
     - **What to try next.** Drop dark, over-exposed, blurred and people-dominated frames before pose refinement, or keep their poses fixed.
   - **What to ship.**
     - **Corridor:** `kf_corr_pose4` replaced `kf_corr6_depth` in `public/scenes/floor1-corridor.ksplat` at 18:27 UTC (23:57 IST), with the user's approval. It has 420,278 splats in 20.2 MB, and loads in the local viewer without errors; the whole floor is now 4.63M splats. Its alignment was not checked by screenshot, because the browser pane was hidden. It uses the same `to_web.py` settings and `align.json` as the depth-only corridor, which rendered aligned.
     - **501:** keeps `kf_501_depth`.

   ![Room 501's five most-corrected training frames: dark ceiling shots and an over-exposed wall](evidence/ghosting-2026-11-30/pose-501-top-corrected.jpg)

   ![Corridor training cameras: ground truth, depth only, depth plus pose refinement](evidence/ghosting-2026-11-30/pose-corridor-train.jpg)

   ![Room 504 training cameras: ground truth, depth only, depth plus pose refinement](evidence/ghosting-2026-11-30/pose-504-train.jpg)

   ![Room 505 training cameras: ground truth, depth only, depth plus pose refinement](evidence/ghosting-2026-11-30/pose-505-train.jpg)
5. **Clean the data as well.** People in Room 501 and blurred frames are still unaddressed. Drop those frames first; build masks only after confirming that the trainer applies a mask in its loss.
6. **Refine poses later.** For the corridor and Room 501, try COLMAP bundle adjustment seeded with the ARKit poses, or gsplat `--pose_opt`. The measured drift suggests a few centimetres to gain, mostly at the corridor's far end.

The frozen contiguous evaluation set from step 1 of the earlier list still needs a small change to how the dataset splits frames. Until then, compare runs on the same every-25th split.

## 1 December 2026: the remaining ghosting on the whole floor was the scans showing through each other

After the depth and pose fixes shipped, most of the ghosting still visible in the "Floor 1 (whole floor)" view came from compositing, not from the models. Two checks showed this:
- **The ghosting depends on the scans around it.** Loading the corridor scan alone, or hiding Room 502, removed the blue smear on the corridor wall at the corridor start.
- **LoD is not involved.** Changing Spark's `lodRenderScale` and `lodSplatScale` at a fixed camera made no visible difference.

**Cause.** Each scan is placed on the floor plan by matching its door to the sketched plan, and the sketch is not to scale: it draws Room 505 20 m wide, while LiDAR measures 14.4 m. Once every space is a real scan, the floor view draws no walls. Splat walls are not opaque at grazing angles, so:
- rooms showed through the corridor walls;
- a room's own wall, seen from behind, showed as a coloured smear;
- where scans overlapped, as at Room 504, the room's blue panels covered the corridor wall.

**Measurement.** `scripts/training/register-scans-to-corridor.py` compares the two LiDAR clouds along each room's door wall, in 1 m stretches with the doorway skipped. The room sees one face of the wall and the corridor scan the other, so the gap between them should be one wall thickness. Results are in [room-registration-2026-12-01.json](evidence/ghosting-2026-11-30/room-registration-2026-12-01.json).

| Room | Gap before (median) | Room moved across the wall | Gap after |
| --- | ---: | --- | ---: |
| 504 | −0.26 m (overlapping) | +0.46 m east | 0.10 m |
| 501 | 0.38 m | +0.175 m east | 0.14 m |
| 503 | 0.12 m | 0.08 m north | 0.20 m |
| 502 (copy of 501) | 0.10 m | 0.10 m west | 0.20 m |
| 505 | not measurable: the corridor reaches only its door | unchanged | — |

The target gap is 0.20 m. The face finder is noisy, because posters, cabinets and desks near a wall make false faces; the 10th–90th percentile spread is in the JSON. Before these moves, the corridor scan sat 0 m off the plan near 502, 0.2 m off near 501 and 0.45 m off near 504.

A single rotation and shift of the corridor placement could not explain this. The best fit implied a 2.8 cm wall, which is physically impossible, so the sketch rather than the corridor scan is wrong. Registering through the doorways was tried first: the scans saw only 0–800 points of each other through each door, too few to register on.

**Fix in the viewer.** In `src/floor/floor1.js`, the room placements are moved by the amounts in the table above, along the room's door-wall axis only. On the whole floor:
- each room scan's splats are clipped to its own measured walls plus 3 cm, using a mesh-scoped Spark `SplatEdit` box;
- each room is wrapped in a thin wall-coloured shell 5 cm outside those walls, open at its door.

The shell sits between the room's wall face and the corridor's, so neither scan shows through the other except at the door. Room labels behind walls are now hidden by the shells, as they were by the drawn walls before every room was scanned.

![The same three cameras before and after: corridor start, the view toward 502, and the corridor wall by 504](evidence/ghosting-2026-11-30/compositing-before-after.jpg)

**Room 504's back wall.** The clip box comes from each scene's `roomBounds`, and for 504 the north side, behind the stage, was 0.71 m short. The fused LiDAR keeps only points within 4 m of the phone and never reached that wall, so it gave −6.58. Polycam's RoomPlan puts the wall at −7.29, and the shipped 504i splats at −7.25. With the short bound, the clip removed the wall and the flat shell showed instead. The bound is now −7.29. Every other side of every room agrees with RoomPlan to within 0.15 m.

**Checks.**
- **Doors.** All five doors were viewed from the corridor looking in and from inside looking out. Each opening is clear, with no shell strip across it. The views were taken at low resolution, so a thin strip at an edge could still be missed.
- **Collisions.** A room's own wall colliders come from its scan and move with it, so no wall can be walked through. Inside 501, the sketch's wall now stops the visitor about 0.3 m short of the visible wall, up from 0.14 m.
- **Frame rate.** At the corridor start, after the chunks had loaded, the dev build ran at 8.5 fps before the change and 13.0 fps after it. Zero-opacity splats are skipped, and the shells cut overdraw.
- **Tests.** 35 tests pass. A synthetic self-check covers the registration tool.

**Still to do.**
- **Along-wall placement.** It is still door-matched, which is accurate to about ±0.2 m. Shell openings are 0.25 m wider than the door on each side to allow for that.
- **Collision walls.** They still follow the sketch, not the scans.
- **Room 505.** Its placement is unverified.
- **Model softness.** It remains where the models are soft off their capture paths: Room 501's dark, over-exposed and people frames, and the corridor's near-wall views. Retraining 501 on cleaned frames, and using video frames with LiDAR depth, are the next steps there.
