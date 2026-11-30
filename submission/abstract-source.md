# Namma Space technical abstract

<b>Team ID:</b> TM-CF2EE972EFB

<b>Team Name:</b> StackOverHack

Member name | College | Current year | Programme

MEMBER DETAILS PENDING | Required from team | Required | Required

NAMMA SPACE | ROUND 2 TECHNICAL ABSTRACT

A floor you can search
and walk through

Namma Space connects captured indoor 3D scenes to searchable places and walking routes. The browser combines Gaussian splat reconstructions with a configured floor plan. A visitor can explore a room, find a destination, inspect a route, and open the matching 3D scan.

Problem and approach

A visual scan alone does not define a safe walking route. Splats describe appearance, while walls, door gaps, and obstacle proxies describe where a user can move. We keep these representations separate and align both to the same floor coordinates.

Current scope

Floor 1 contains separate reconstructions for Rooms 501, 503, 504, and 505 and the corridor. Room 502 uses a labelled approximate copy of Room 501. It is not an independently captured room. The map includes room entrances, the lift lobby, stairs, and corridor destinations.

Reconstruction | Interaction | Navigation

Phone video and LiDAR captures | Browser 3D view; keyboard movement; mouse look | POI search; floor map; walking distance; turn instructions

<b>Review draft:</b> the complete member roster must be added before submission. The official sample has not yet been supplied, so exact filenames and the six link keys remain unconfirmed.

Room 504 in the current local production build. This is a rendered viewer frame, not a raw capture.

01 | CAPTURE AND RECONSTRUCTION

From source capture to browser asset

The Floor 1 pipeline uses phone video and Polycam LiDAR captures. LiDAR exports provide keyframe photos, ARKit camera poses, depth/confidence maps, and an initial point cloud. The Room 504 video pipeline uses COLMAP camera reconstruction and registration to its LiDAR room frame.

Stage | Implementation and evidence

Capture | Original source media, keyframes, depth maps, confidence maps, and camera metadata. Raw videos are pending for this package.

Camera and scale | Use ARKit poses for LiDAR keyframes. Use COLMAP poses for video. Align scan axes and scale to the room frame.

Gaussian training | Train gsplat with image losses. Use dense confidence-filtered LiDAR depth supervision for selected models. Add camera-pose refinement where the recorded comparison supports it.

Export and rendering | Crop and export models to .ksplat. Spark 2 builds a level-of-detail representation in the browser. GaussianSplats3D remains a fallback.

Model choices in this local snapshot

Space | Chosen reconstruction

501 / approximate 502 | Depth-supervised Room 501; pose-refined trial was rejected.

503 | Dense depth plus per-camera pose refinement.

504 | Video/COLMAP model registered to the LiDAR frame.

505 / corridor | Dense depth plus pose refinement in the current local assets.

What runs in the application

Next.js and React provide the application shell. Three.js manages the scene and camera. Spark renders splats. Reconstruction is an offline process; the website does not rebuild a room from uploaded raw video. The local checkout contains viewer source and model assets, but not all data and scripts needed for complete retraining.

Source: src/config/floor1Scenes.js; src/viewer/sceneLoader.js; docs/ghosting-analysis-2026-11-30.md. Scene text contains some older generic pipeline labels; the experiment record identifies the actual run choices.

02 | SPATIAL INTERACTION

One coordinate system for search and routes

Scan placement stores each room origin and rotation on the floor plan. A coordinate transform maps scan POIs and camera positions to plan coordinates. Rooms, doorways, zones, and obstacle proxies form the walking model.

Function | Current implementation

Find a place | Name, number, alias, prefix, substring, and typo matching. Nearest queries use walking distance and exclude unreachable targets.

Compute a route | 0.1 m floor occupancy grid; Dijkstra distance field; line-of-sight smoothing; turn instructions and estimated walking time. Scene-local routes use A*.

Explore in 3D | Keyboard walking, mouse look / drag fallback, 1.6 m eye height, 0.36 m player radius, wall/proxy collision with sliding.

Edit POIs | POIs are configured in source. A general create-and-save tag editor is not implemented.

Collision quality depends on the configured plan and proxies. Individual Floor 1 room scenes have empty furniture-collider lists. The grid and its tests do not prove that every real chair, desk, step, or temporary obstruction is represented.

03 | EVIDENCE AND LIMITS

Check geometry as well as appearance

The repository records controlled depth and pose experiments from 30 November 2026. Dense depth reduces splats in space that LiDAR measures as empty. Pose refinement reduces doubled edges in some scenes. The team selected models by paired renders and depth consistency, not image score alone.

Room 503, same training cameras: source images (left), depth-only model (middle), depth plus pose refinement (right). This is a crop of the saved experiment sheet, not an original phone video.

Room 503 experiment | Depth only | Depth + pose

Median depth discrepancy | 7.3 cm | 6.6 cm

Validation LPIPS (lower is better) | 0.486 | 0.440

Median learned pose correction | Not applied | 2.2 cm / 0.33 degrees

These are repository-reported experimental results, not measurements repeated during package preparation. Validation cameras retain their original poses. Adjacent-frame evaluation does not establish performance at arbitrary new views. Scores from different rooms or datasets cannot rank training methods fairly.

Remaining limitations

People, exposure changes, weak source coverage, softness, and ghosting remain. Room 502 is a copy. LiDAR-based scale is not a surveyed accuracy guarantee. Dense furniture collision and mobile performance need more validation. The viewer is for exploration and configured navigation; it is not a certified building survey or evacuation system.

04 | REPRODUCTION AND CREDITS

Run the viewer and inspect the evidence

Setup and verification

Requirements: Node.js 18.18 or later, npm 9 or later, and a WebGL-capable browser. Install with <b>npm ci</b>. Run <b>npm test</b>, then <b>npm run build</b> and <b>npm run start</b>. The supplied models do not need API keys. package.json and package-lock.json define the viewer dependencies.

On 1 December 2026, the current checkout passed 33 automated tests with 3 legacy placement tests skipped. The production build passed. Checks cover configured routes, wall clearance, doorways, aliases, scan transforms, and asset fixture parsing. They do not certify complete physical obstacle coverage.

Included test data and provenance

tests/fixtures/sample-room-scan.glb and sample-capture.splat are small synthetic parser and navigation fixtures. They are not raw capture evidence. public/scenes contains the viewer reconstructions. The raw recordings, team roster, final narrated video, official link keys, and final branch link must be completed before upload.

Open-source credits

Tool | Role / installed viewer license

Next.js 15.5.28; React 18.3.1 | Application shell and UI / MIT

Three.js 0.180.0 | WebGL scene, camera, and glTF loading / MIT

Spark 2.4.0; GaussianSplats3D 0.4.7 | Gaussian splat rendering and conversion / MIT

Lucide React 0.468.0 | Interface icons / ISC

gsplat; COLMAP / PyCOLMAP; FFmpeg | Offline training, camera reconstruction, and media processing. Use the license of each exact upstream checkout.

Polycam and Apple ARKit supply capture data and camera metadata; they are external capture products. Historical experiments also credit Nerfstudio and VGGT. Full source links and license notes are in THIRD_PARTY_NOTICES.md.

Access

Hosted app: <link href="https://nammaspace-brown.vercel.app/" color="#17382B">https://nammaspace-brown.vercel.app/</link>
Repository: <link href="https://github.com/YASHCHAUDHARI007/NammaSpace/tree/round2-submission" color="#17382B">https://github.com/YASHCHAUDHARI007/NammaSpace/tree/round2-submission</link>

The hosted page responds publicly. Its exact model version has not been matched to this local snapshot. The final repository link must point to the submitted Round 2 branch. These access notes do not replace the mandatory six-line links.txt.
