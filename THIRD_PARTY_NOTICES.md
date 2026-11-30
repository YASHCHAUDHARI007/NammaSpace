# Third-party credits

Project code uses the MIT license in `LICENSE`. Third-party software keeps its own license. This table records direct runtime packages installed on 1 December 2026. The lockfile records transitive dependencies.

| Software | Version | Role | Declared license | Source |
| --- | --- | --- | --- | --- |
| Next.js | 15.5.28 | Web app and build | MIT | https://github.com/vercel/next.js |
| React / React DOM | 18.3.1 | User interface | MIT | https://github.com/facebook/react |
| Three.js | 0.180.0 | WebGL, camera, and mesh loading | MIT | https://github.com/mrdoob/three.js |
| Spark | 2.4.0 | Default splat renderer with level of detail | MIT | https://github.com/sparkjsdev/spark |
| GaussianSplats3D | 0.4.7 | Splat parsing, conversion, and fallback rendering | MIT | https://github.com/mkkellogg/GaussianSplats3D |
| Lucide React | 0.468.0 | Interface icons | ISC | https://github.com/lucide-icons/lucide |

Retain the license notices supplied with these packages when distributing them. The packaged app contains source and lockfiles. `npm ci` installs the libraries and their notices.

## Reconstruction and capture credits

- [gsplat](https://github.com/nerfstudio-project/gsplat): Gaussian splat training. The dense LiDAR depth integration is recorded in `scripts/training/` and `docs/ghosting-analysis-2026-11-30.md`.
- [COLMAP / PyCOLMAP](https://github.com/colmap/colmap): camera reconstruction for the video pipeline.
- [FFmpeg](https://ffmpeg.org/): frame extraction, media inspection, and submission-video assembly. Its build options affect its license. Check the actual binary before redistribution.
- [Nerfstudio](https://github.com/nerfstudio-project/nerfstudio) and [VGGT](https://github.com/facebookresearch/vggt): earlier experiments documented in the historical guides. Not every Floor 1 model uses these tools.
- [Polycam](https://poly.cam/) and Apple ARKit: LiDAR capture, keyframes, depth/confidence maps, intrinsics, and camera poses. These are external capture products, not project-owned open-source code.

Use each upstream license file for the exact training checkout. These links are credits, not permission to relicense upstream code, weights, or captured data.

## Data provenance

The `.glb` and `.splat` files in `tests/fixtures/` are synthetic. The Floor 1 `.ksplat` assets are reconstructions described in the scene configuration and experiment records. Room 502 reuses Room 501 and has no separate capture. Original recordings will be supplied by the team.
