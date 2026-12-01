/**
 * NAMMA SPACE — Floor 1 room reconstructions (29 Nov capture).
 *
 * Each scene is a gsplat reconstruction from phone video, moved into the frame of that room's
 * LiDAR scan (Polycam / RoomPlan axes): metres, y up, floor at y = 0, centred on the room. The
 * video model was registered to the LiDAR top view (gravity from the cameras, scale/yaw/shift by
 * 2D correlation), so sizes are LiDAR-measured, not assumed.
 *
 * Frame: +x / +z are the LiDAR room axes; `floor1.js` pins each frame onto the plan.
 * Room 502 was not captured: it reuses Room 501's reconstruction (same layout) and says so.
 */
import { DEFAULT_STANDING_HEIGHT } from './classroomScene.js';

const H = DEFAULT_STANDING_HEIGHT;
const capture = (rooms) =>
  `iPhone 4K HDR video of ${rooms} (tone-mapped to SDR, sharpest frame per 0.5 s) + Polycam LiDAR room scan`;
const pipeline =
  'COLMAP 3.12 SIFT features + pycolmap 4.2 SfM → registered to the LiDAR scan → gsplat MCMC (anti-aliased, bilateral-grid exposure correction)';
// Spaces trained straight from the LiDAR capture: its photos come with ARKit camera poses in the
// LiDAR frame, so the splat needs no feature matching and no registration step.
const kfCapture = (what) => `Polycam LiDAR capture of ${what}: ${'keyframe photos with ARKit camera poses, depth and confidence maps'}`;
const kfPipeline =
  'LiDAR keyframe photos + ARKit camera poses (LiDAR frame, metric) → gsplat MCMC initialised from the LiDAR point cloud (anti-aliased, bilateral-grid exposure correction)';

/** Point 1 m inside the room from a door on its wall (the nearest wall of the bounds). */
function inward([x, z], b) {
  const d = [[x - b.minX, [1, 0]], [b.maxX - x, [-1, 0]], [z - b.minZ, [0, 1]], [b.maxZ - z, [0, -1]]].sort((p, q) => p[0] - q[0])[0][1];
  return [Number((x + d[0]).toFixed(2)), Number((z + d[1]).toFixed(2))];
}

function room({ id, number, name, size, bounds, spawn, door, description, lidarTrained = false, extra = {} }) {
  return {
    id,
    name,
    shortLabel: name,
    mode: 'splat',
    sceneType: 'Gaussian splat',
    reconstructionStatus: lidarTrained ? kfPipeline : pipeline,
    isReconstructed: true,
    // Pre-built Spark LoD tree, streamed chunk by chunk (see scripts/build-rad.sh).
    assetUrl: `/scenes/floor1-${number}-lod.rad`,
    sphericalHarmonicsDegree: 1,
    dimensionsLabel: size,
    description,
    calibration: {
      captureSource: lidarTrained ? kfCapture(`Room ${number}`) : capture(`Room ${number}`),
      originDescription: 'Centre of the LiDAR room footprint at floor level; axes from the room scan.',
      upAxis: 'Y',
      metersPerAssetUnit: 1,
      scaleSource: 'LiDAR room scan (metric)',
      // Reference: the room's long side as measured by the LiDAR scan (the splat is in LiDAR metres).
      referenceDistanceMeters: Number(Math.max(bounds.maxX - bounds.minX, bounds.maxZ - bounds.minZ).toFixed(2)),
      referenceDistanceAssetUnits: Number(Math.max(bounds.maxX - bounds.minX, bounds.maxZ - bounds.minZ).toFixed(2)),
      referenceIsAssumed: false
    },
    spawn,
    roomBounds: { ...bounds, floorY: 0 },
    colliders: [],
    pois: [
      {
        id: 'poi-door',
        name: `Room ${number} door`,
        category: 'Entrance',
        description: `Door between Room ${number} and the corridor.`,
        position: [door[0], 1.0, door[1]],
        // a clear spot 1 m inside the room, looking at the door
        waypoint: inward(door, bounds),
        lookAt: [door[0], 1.2, door[1]]
      }
    ],
    ...extra
  };
}

export const ROOM_504_SCENE = room({
  id: 'floor1-504',
  number: '504',
  name: 'Room 504',
  size: '8.8m × 14.4m × 3.4m',
  // minZ is the wall behind the stage from Polycam's RoomPlan (−7.29; the 504i splats put it at −7.25).
  // The fused LiDAR never reached it (points are cut at 4 m from the phone) and gave −6.58.
  bounds: { minX: -4.45, maxX: 4.36, minZ: -7.29, maxZ: 7.14, ceilingY: 3.43 },
  spawn: { position: [-3.2, H, 5.08], yaw: -Math.PI / 2, pitch: -0.08 },
  door: [-4.45, 5.08],
  description: 'Classroom with a raised dais by the door, three aisles between the desk columns and stepped seating at the back.'
});

export const ROOM_505_SCENE = room({
  id: 'floor1-505',
  number: '505',
  name: 'Room 505',
  size: '6.5m × 14.4m × 3.4m',
  bounds: { minX: -3.18, maxX: 3.36, minZ: -7.31, maxZ: 7.12, ceilingY: 3.38 },
  // The video walks run down the centre aisle, so start there looking along it.
  spawn: { position: [0.1, H, 6.2], yaw: 0, pitch: -0.08 },
  door: [3.36, -0.24],
  lidarTrained: true,
  description: 'Long room with rows of blue desks either side of a single centre aisle; door in the middle of the corridor wall.'
});

export const ROOM_503_SCENE = room({
  id: 'floor1-503',
  number: '503',
  name: 'Room 503',
  size: '10.0m × 8.6m × 2.9m',
  bounds: { minX: -5.11, maxX: 4.92, minZ: -4.25, maxZ: 4.3, ceilingY: 2.85 },
  spawn: { position: [-2.97, H, 3.2], yaw: 0, pitch: -0.08 },
  door: [-2.97, 4.3],
  lidarTrained: true,
  description: 'Open room with loose seating, projector screen and a blue acoustic wall at the far end.'
});

export const ROOM_501_SCENE = room({
  id: 'floor1-501',
  number: '501',
  name: 'Room 501',
  size: '19.6m × 8.7m × 3.4m',
  bounds: { minX: -9.8, maxX: 9.79, minZ: -4.35, maxZ: 4.38, ceilingY: 3.42 },
  spawn: { position: [-7.41, H, 3.3], yaw: 0, pitch: -0.08 },
  door: [-7.41, 4.38],
  lidarTrained: true,
  description: 'Long room with two aisles; main door near the south end of the corridor wall.'
});

/** Not captured: Room 501's reconstruction shown in Room 502's place (the two rooms share a layout). */
export const ROOM_502_SCENE = {
  ...room({
    id: 'floor1-502',
    number: '501',
    name: 'Room 502 (approximate)',
    size: '≈19.6m × 8.7m',
    bounds: ROOM_501_SCENE.roomBounds,
    spawn: ROOM_501_SCENE.spawn,
    door: [-7.41, 4.38],
    lidarTrained: true,
    description:
      'Approximate: Room 502 was not captured. This is a copy of Room 501, which has the same layout. Furniture and details are 501’s, not 502’s.'
  }),
  isReconstructed: false,
  isApproximateCopyOf: 'floor1-501',
  reconstructionStatus: 'Not captured — copy of the Room 501 reconstruction (same layout), shown for orientation only.'
};

export const CORRIDOR_SCENE = room({
  id: 'floor1-corridor',
  number: 'corridor',
  name: 'Main Corridor',
  size: '2.9m × 46m',
  bounds: { minX: -23.5, maxX: 22.8, minZ: -7.6, maxZ: 9.4, ceilingY: 3.5 },
  // Corridor start (north end, by the passage to 503), facing south down the corridor (scan +x).
  spawn: { position: [-19.58, H, -0.45], yaw: -Math.PI / 2, pitch: -0.05 },
  door: [6.7, -2.1],
  lidarTrained: true,
  description: 'North–south corridor from the passage to 503, past the lift lobby and stairs, to Room 505.'
});
CORRIDOR_SCENE.calibration.captureSource = kfCapture('the corridor, lift lobby and passage to 503');
CORRIDOR_SCENE.pois = [{ ...CORRIDOR_SCENE.pois[0], name: 'Lift lobby', category: 'Common Area', description: 'Lift lobby off the corridor, with the lift and both stair flights.' }];

ROOM_502_SCENE.pois = [{ ...ROOM_501_SCENE.pois[0], name: 'Room 502 door', description: 'Door between Room 502 and the corridor.' }];

export const FLOOR_1_ROOM_SCENES = [ROOM_504_SCENE, ROOM_505_SCENE, ROOM_503_SCENE, ROOM_501_SCENE, ROOM_502_SCENE, CORRIDOR_SCENE];

/**
 * Scenes whose splat asset is in public/scenes and has been checked. Only these are listed in the
 * viewer and placed on the floor; the rest stay defined but hidden until their asset lands.
 */
export const FLOOR_1_ROOM_SCENES_LIVE = new Set(['floor1-505', 'floor1-504', 'floor1-503', 'floor1-501', 'floor1-502', 'floor1-corridor']);
export const liveFloor1Scenes = () => FLOOR_1_ROOM_SCENES.filter((s) => FLOOR_1_ROOM_SCENES_LIVE.has(s.id));
