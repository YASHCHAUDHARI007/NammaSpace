# Round 2 voice-over script

StackOverHack · TM-CF2EE972EFB · Target: 4 minutes

Record this in a team member's own voice. The prepared MP4 is silent. It is not a compliant narrated submission until you add the human recording. Adjust the wording to match the final cut. Do not use AI speech or TTS.

## 00:00–00:20 · Project and purpose

We are StackOverHack, team ID TM-CF2EE972EFB. Our project is Namma Space. It turns captured indoor spaces into a 3D environment that people can explore in a browser. For Round 2, we connect this visual model to searchable places and walking routes across Floor 1.

## 00:20–00:45 · Source data

Our current floor has separate reconstructions for Rooms 501, 503, 504, and 505 and the corridor. We use phone video and Polycam LiDAR captures. The LiDAR export supplies keyframe images, camera poses, depth maps, and confidence maps. Room 502 was not captured. We show a labelled copy of Room 501 there, for orientation only.

## 00:45–01:10 · Reconstruction

We train 3D Gaussian splats with gsplat. The keyframe pipeline starts from ARKit camera poses and LiDAR points. Room 504 uses video frames and COLMAP camera reconstruction, aligned to its LiDAR room. Our dense depth term reduces geometry in measured empty space. Selected scenes also use camera-pose refinement. We export the models to compressed splat files for the browser.

## 01:10–01:30 · Navigation design

The visual model and walking model are separate. We place each scan on the floor plan. A ten-centimetre occupancy grid represents configured walls, doors, and obstacles. Dijkstra's algorithm gives floor walking distances. We smooth the route and generate turn instructions. The scene-local route engine uses A-star. The walking controller checks collision proxies and allows sliding along walls.

## 01:30–02:00 · Walkthrough

This is the current application, recorded from our local production build. The opening view places the captured spaces on the floor. We can walk with the keyboard and turn with the mouse. The camera stays at standing height. We can reset the view and switch to a room scan. The reconstruction contains real capture detail, including the desks, walls, and seating visible here.

## 02:00–02:25 · Room exploration

In a room view, we can inspect the reconstruction from different positions. We keep the camera near the captured walking height because views far from the source path can show gaps or ghosting. The collision display shows configured limits. These boxes are navigation metadata. They do not mean that every chair or desk has been detected automatically.

## 02:25–03:00 · POI search and routing

Now we open the floor map. Search supports room numbers, aliases, and small typing errors. Selecting Room 503 shows a route through the corridor and its doorway. The interface displays walking distance, estimated walking time, and turn instructions. The route uses walkable space rather than a straight line through walls. We can also search for the nearest stairs using walking distance.

## 03:00–03:30 · Connect map and 3D

The map connects destinations to their 3D scans. We can open the selected room and continue exploring. POI coordinates are transformed from scan space into floor-plan space. This lets the search, map, and viewer refer to the same place. In this version, POIs are defined in configuration. We do not yet provide a general editor for users to create and save new tags.

## 03:30–04:00 · Checks and limitations

Our current checks pass thirty-three tests, with three legacy tests skipped. The production build also passes. The tests check routes, wall clearance, scan placement, search, and asset loading. People, exposure changes, and incomplete capture coverage still affect visual quality. Mobile performance is not benchmarked. Room 502 remains a copy, and room furniture collision needs further calibration. The repository includes setup steps, test fixtures, and open-source credits.

## Add the recording

Record a clean voice track of about four minutes. Listen to the entire result before upload. Confirm that the final MP4 is between 180 and 300 seconds and has an audible human voice covering the method and walkthrough.

For a four-minute recording named `team-voiceover.wav`, run this from `submission/`:

```bash
ffmpeg -i TM-CF2EE972EFB_StackOverHack/narrated_video.mp4 -i team-voiceover.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -af apad -t 240 -movflags +faststart narrated_video_final.mp4
```

The new filename preserves the silent master. Confirm timing before replacing the submission MP4. Keep original room recordings unchanged in `raw_capture/`.
