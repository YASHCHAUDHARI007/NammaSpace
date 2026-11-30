# NAMMA SPACE

**Team StackOverHack · TM-CF2EE972EFB · Round 2**

[Hosted app](https://nammaspace-brown.vercel.app/) · [Round 2 branch](https://github.com/YASHCHAUDHARI007/NammaSpace/tree/round2-submission) · [Submission files](submission/README.md) · [Third-party credits](THIRD_PARTY_NOTICES.md)

## Current Round 2 state (1 December 2026)

The default view places Gaussian splat reconstructions on Floor 1. Rooms 501, 503, 504, and 505 and the corridor have separate captures. **Room 502 was not captured. It uses a labelled approximate copy of Room 501.**

Use **Floor map** to search by room number, alias, or a small typing error. Try `503`, `lift`, and `nearest stairs`. Select a destination for walking distance, estimated walking time, and turn instructions. Open a room's scan from its route. POIs are defined in source configuration; there is no general interface for creating and saving new tags.

Spark 2 is the default splat renderer, with GaussianSplats3D as a fallback. The standing camera height is 1.6 m. The floor route engine uses a 0.1 m occupancy grid, Dijkstra walking distances, and line-of-sight smoothing. The scene-local route engine uses A*. First-person movement uses circle-versus-box collision with sliding. Configured plan/proxy metadata supplies collision; the splats do not supply physical surfaces. Individual Floor 1 room configurations have no furniture colliders.

The current local corridor and Rooms 503 and 505 use dense LiDAR depth supervision and pose refinement. Room 501 keeps its depth-supervised model. Room 504 keeps the COLMAP/video model registered to the LiDAR frame. See [the experiment record](docs/ghosting-analysis-2026-11-30.md) for evidence and limits. The earlier sections below describe the original viewer foundations; use this section for the current floor and renderer.

Run `npm ci`, `npm test`, `npm run build`, and `npm run start`. Dependencies are in `package.json` and `package-lock.json`. No API key is required for the included viewer. On 1 December 2026, 33 tests passed and 3 legacy placement tests were skipped. The production build passed.

`tests/fixtures/sample-room-scan.glb` and `tests/fixtures/sample-capture.splat` are small synthetic test inputs. They are not original capture evidence. `public/scenes/` contains actual reconstruction assets. Full retraining needs external original captures and cluster data; this checkout does not contain the complete training pipeline and inputs. Older guides may refer to absent historical scripts.

People, exposure changes, ghosting, and incomplete coverage remain. LiDAR-based scale is not a surveyed accuracy guarantee. No measured mobile frame-rate result is supplied. The hosted page responds publicly, but its final asset version must be checked against the submitted snapshot. The [submission status](submission/README.md) lists pending evidence and the branch-link requirement.

---

### *Your space, reimagined.*
**IIT Bombay Techfest 2026–27 | Indoor 3D Digital Twin & Spatial Navigation Platform**

**Namma Space** is a web-based indoor spatial computing platform for viewing smartphone-captured indoor environments as interactive, navigable 3D digital twins. Built with **Next.js App Router**, **React**, and **Three.js**, it pairs a modular 3D asset ingestion layer (`.glb` meshes and `.splat` 3D Gaussian Splats) with first-person movement, Circle-vs-AABB sliding collision physics, and obstacle-aware A* floor pathfinding.

---

## 1. Key Capabilities (Round 1 + Round 2 Architecture Foundations)

- **Three Modular Scene Modes (`src/viewer/sceneLoader.js`):**
  1. **Procedural Baseline (`mode: 'demo'`):** Full-scale `10m × 8m × 3.2m` reference interior built with Three.js geometry (work table, modular L-sofa, coffee table, walnut storage cabinet, central calibration plinth, and east telemetry console). Clearly labeled as manual baseline geometry—never misrepresented as AI output.
  2. **Reconstructed Mesh Pipeline (`mode: 'glb'`):** Loads standard binary glTF 2.0 (`.glb` / `.gltf`) scans via Three.js `GLTFLoader` + `DRACOLoader` with real byte-transfer progress and explicitly configured AABB collision volumes.
  3. **3D Gaussian Splat Pipeline (`mode: 'splat'`):** Validates standard 32-byte `.splat` files, then renders them through `@mkkellogg/gaussian-splats-3d` with anisotropic scale, quaternion rotation, RGBA opacity, depth sorting, and explicit proxy collision bounds.
- **Instant Local Asset Import:** Click **"Import Asset"** (or **"Import .glb / .splat"** on the Welcome screen) to load any `.glb`, `.gltf`, or `.splat` file directly from your device without modifying code.
- **First-Person Spatial Controller (`src/viewer/controls.js`):**
  - `PointerLockControls` mouse look + drag-to-look fallback and mobile touch D-pad.
  - Normalized horizontal movement vector so diagonal `W+A` / `W+D` movement is never faster than straight movement.
  - Standing eye-height constraint (`1.5m`, the capture height) with look limited to 35° down / 45° up and configurable walking speed (`Slow 2.0m/s`, `Normal 3.2m/s`, `Fast 4.8m/s`, plus `Shift` pace boost).
  - Automatic key release on `ESC`, pointer-lock exit, window blur, or tab switch.
- **Deterministic Collision & Obstacle-Aware A* Wayfinding (`src/viewer/collision.js`):**
  - Circle-vs-AABB horizontal collision resolution with smooth wall and furniture sliding.
  - Live toggleable **Collider Wireframes** (`Colliders` button in the header) to inspect room boundaries and furniture collision volumes.
  - Searchable **Points of Interest (POIs)** with real 2D walkable-grid **A* pathfinding** and line-of-sight smoothing that routes around furniture obstacles.

---

## 2. Project Structure

```text
src/
  app/
    layout.jsx           # HTML shell, global CSS, metadata, fonts, and theme color
    page.jsx             # Server-rendered home route
  components/
    Header.jsx            # Brand bar, scene switcher, POI search, collider & SOP toggles
    WelcomeOverlay.jsx    # "Step inside." entry modal with provenance & control guide
    ViewerControls.jsx    # Pointer-lock toggle, speed selector, reset view, mobile D-pad
    LoadingState.jsx      # Real byte-progress loading overlay (no fake percentages)
    ErrorState.jsx        # Actionable error diagnostics with 1-click baseline fallback
  viewer/
    createScene.js        # WebGL stage setup, procedural demo room, POI & A* route visuals
    SceneViewer.jsx       # React Three.js lifecycle, resize, raycasting, telemetry loop
    sceneLoader.js        # Modular loader for 'demo', 'glb', and 'splat' modes
    controls.js           # First-person WASD + PointerLock + drag fallback controller
    collision.js          # Circle-vs-AABB collision solver & 2D walkable grid A* pathfinder
  config/
    scenes.js             # Viewer registry: real reconstructions only (spawn, roomBounds, colliders, POIs)
    fixtureScenes.js      # Synthetic demo/GLB/splat scenes used only by the test suite
  styles/
    global.css            # Design tokens (Warm Ivory, Deep Forest Green, Muted Sage, Charcoal)
    viewer.css            # Translucent glass overlays, typography, responsive & mobile rules
  App.jsx                 # Client-side application state & layout orchestrator
next.config.mjs           # Next.js and output tracing configuration
public/
  scenes/
    nammaspace-classroom.splat # Gaussian-splat scan of the classroom (COLMAP poses + Brush training)
tests/fixtures/
  sample-room-scan.glb    # Generated glTF 2.0 test mesh (not shown in the viewer)
  sample-capture.splat    # Synthetic 32-byte `.splat` test asset (2,153 splats)
docs/
  capture-sop.md          # Smartphone room capture Standard Operating Procedure
  reconstruction-workflow.md # Guide for Polycam/Luma/Nerfstudio/COLMAP -> Namma Space
  architecture.md         # System architecture & Round 2 extension design
```

---

## 3. Local Setup & Commands

### Prerequisites
- **Node.js** `>= 18.18.0` and **npm** `>= 9.0.0`

### Install & Run Development Server
```bash
npm ci
npm run dev
```
Open `http://localhost:3000` in Chrome, Edge, Firefox, or Safari.

### Tests, Production Build & Startup
```bash
npm test
npm run build
npm run start
```
The App Router prerenders the page shell. The interactive application is a Client Component, and the WebGL viewport loads only in the browser. The existing styles, scene registry, and assets remain in place.

---

## 4. How to Capture & Import Your Own Reconstructed Room

1. **Capture the Room:** Follow [`docs/capture-sop.md`](./docs/capture-sop.md) to record overlapping perimeter and interior passes using a smartphone.
2. **Reconstruct to `.glb` or `.splat`:** Follow [`docs/reconstruction-workflow.md`](./docs/reconstruction-workflow.md) using Polycam, Luma AI, RealityCapture, or COLMAP + Nerfstudio.
3. **Load into Namma Space:**
   - **Quick Browser Test:** Click **Import Asset** in the bottom-left Scene Information panel and select a `.glb`, `.splat`, or self-contained `.gltf` file. A `.gltf` that references separate buffers or textures needs those files at resolvable URLs; for local import, package the scene as `.glb` instead.
   - **Permanent Configuration:** Copy your file into `public/models/` or `public/scenes/` and add an entry in [`src/config/scenes.js`](./src/config/scenes.js).

---

## 5. Deployment

Next.js writes its production output to `.next/`. The old Vite SPA rewrite was removed because it would route Next.js assets and pages to a nonexistent `index.html`.

- **Vercel:** Import the repository as a Next.js project. Use `npm ci` and `npm run build`; keep the framework's default output settings.
- **Other Node hosts:** Run `npm ci`, `npm run build`, then `npm run start`. Use a Next.js-compatible platform integration when deploying to a managed static host.

---

## Asset format and spatial calibration

The included GLB and `.splat` assets are generated demonstration fixtures. They are not evidence of a smartphone reconstruction. The supported `.splat` format is the standard 32-byte little-endian layout: float32 XYZ position (bytes 0–11), float32 XYZ scale (12–23), uint8 RGBA (24–27), and uint8 quaternion WXYZ (28–31, mapped from bytes with `(value - 128) / 128`). The installed `@mkkellogg/gaussian-splats-3d` 0.4.7 parser handles covariance, rotation, opacity, and depth sorting; the loader rejects incomplete or invalid records. Other splat containers and PLY files require an explicit import pipeline.

Imported assets use placeholder navigation bounds. Before enabling trustworthy navigation, measure the reconstructed scene's origin, orientation, floor height, and scale in meters. Set `spawn`, `roomBounds`, `colliders`, `pois`, and each POI `waypoint` in the same world coordinate frame. The viewer does not infer physical walkability from arbitrary mesh bounds or radiance splats. Toggle **Colliders** to inspect the proxies, then walk every boundary and route in the browser.
-Team- Stack over hack
