/**
 * NAMMA SPACE — "Floor 1 (model)": a temporary walk-through of the whole floor.
 *
 * Geometry is generated from the measured floor plan (walls, doors, corridor, lift, stairs).
 * Unscanned rooms are furnished from the Room 504 layout; Room 504 shows its real Gaussian-splat
 * scan in place. Clearly marked as a preview (isReconstructed: false) until the other rooms are
 * scanned.
 */
import { DEFAULT_STANDING_HEIGHT } from './classroomScene.js';
import { FLOOR_1, FLOOR_MODEL_SCENE_ID } from '../floor/floor1.js';
import { FLOOR_1_ROOM_SCENES_LIVE } from './floor1Scenes.js';
import { buildFloorPreviewLayout, CEILING_HEIGHT } from '../floor/floorPreviewLayout.js';

export const FLOOR_PREVIEW_SCENE_ID = FLOOR_MODEL_SCENE_ID;

const layout = buildFloorPreviewLayout();
const b = layout.bounds;
const scanned = new Set(layout.scannedRooms.map((r) => r.roomId));
const scannedNames = FLOOR_1.rooms.filter((r) => scanned.has(r.id)).map((r) => r.number).join(', ');
// Corridor scan live = every space on the floor is a real scan; the plan only supplies collision walls.
const allReal = FLOOR_1_ROOM_SCENES_LIVE.has('floor1-corridor') && scanned.size === FLOOR_1.rooms.length;

const roomPoi = (room) => {
  const door = FLOOR_1.doors.find((d) => d.roomId === room.id);
  const cx = (room.rect.minX + room.rect.maxX) / 2;
  const cy = (room.rect.minY + room.rect.maxY) / 2;
  // Stand 1 m inside the doorway, looking into the room.
  const waypoint = [door.center[0] - door.outward[0], door.center[1] - door.outward[1]];
  const classroom = layout.classrooms.find((c) => c.roomId === room.id);
  const look = classroom ? classroom.screen.center : [cx, cy];
  return {
    id: room.id,
    name: room.name,
    category: scanned.has(room.id) ? 'Real 3D scan' : 'Classroom (model)',
    description: scanned.has(room.id)
      ? 'The real 3D scan of this room, placed on the floor.'
      : `${(room.rect.maxX - room.rect.minX).toFixed(1)} m × ${(room.rect.maxY - room.rect.minY).toFixed(1)} m, laid out like the scanned classroom until this room is scanned.`,
    position: [cx, 1.6, cy],
    waypoint,
    lookAt: [look[0], 1.3, look[1]]
  };
};

const pois = [
  ...FLOOR_1.rooms.map(roomPoi),
  {
    id: 'poi-lift',
    name: 'Lift',
    category: 'Vertical Access',
    description: 'Passenger lift in the lobby.',
    position: [21.75, 2.35, 5.44],
    waypoint: [21.3, 5.44],
    lookAt: [22.9, 1.3, 5.44]
  },
  {
    id: 'poi-stairs-north',
    name: 'Staircase (north flight)',
    category: 'Vertical Access',
    description: 'Stair flight on the north side of the lobby.',
    position: [23.0, 1.6, 3.7],
    waypoint: [19.9, 3.7],
    lookAt: [23.0, 1.0, 3.7]
  },
  {
    id: 'poi-stairs-south',
    name: 'Staircase (south flight)',
    category: 'Vertical Access',
    description: 'Stair flight on the south side of the lobby.',
    position: [23.0, 1.6, 7.0],
    waypoint: [19.9, 7.0],
    lookAt: [23.0, 1.0, 7.0]
  },
  {
    id: 'poi-corridor-start',
    name: 'Corridor start',
    category: 'Common Area',
    description: 'North end of the main corridor, where the passage to 503 joins.',
    position: [15.35, 1.6, -20.6],
    waypoint: [15.35, -20.6],
    lookAt: [15.35, 1.6, -10]
  },
  {
    id: 'poi-corridor',
    name: 'Main Corridor',
    category: 'Common Area',
    description: 'North–south corridor linking every room.',
    position: [15.4, 1.6, 10.0],
    waypoint: [15.4, 10.0],
    lookAt: [15.4, 1.6, 0]
  }
];

export const FLOOR_PREVIEW_SCENE = {
  id: FLOOR_PREVIEW_SCENE_ID,
  name: allReal ? 'Floor 1 (whole floor)' : 'Floor 1 (model)',
  shortLabel: 'Floor 1',
  mode: 'floor',
  sceneType: allReal ? 'Real 3D scans on the floor plan' : 'Floor-plan model',
  isReconstructed: false,
  isPreview: true,
  // Every space is a real scan; the plan only adds invisible collision walls.
  isAllRealScans: allReal,
  reconstructionStatus: allReal
    ? 'Every space is a real Gaussian-splat scan (corridor, lobby, rooms 501, 503, 504, 505) placed on the measured floor plan; the plan supplies invisible collision walls only. Room 502 was not captured: it shows a copy of Room 501, which has the same layout.'
    : `Temporary model generated from the measured floor plan. Rooms ${scannedNames} show their real 3D scans; the others are furnished from the Room 504 layout until they are scanned.`,
  dimensionsLabel: `${(b.maxX - b.minX).toFixed(1)}m × ${(b.maxY - b.minY).toFixed(1)}m × ${CEILING_HEIGHT}m`,
  description: allReal
    ? 'Walk the whole of Floor 1 in real 3D scans, starting at the north end of the corridor: corridor, lift lobby, stairs and every room. Room 502 is an approximate copy of 501 (not captured).'
    : `Walk the whole floor from the corridor start: corridor, lobby, lift and stairs. Rooms ${scannedNames} are real 3D scans; the rest are laid out like Room 504.`,
  layout,
  spawn: {
    // Corridor start: north end of the main corridor (passage to 503 on the right), facing south down it.
    position: [15.35, DEFAULT_STANDING_HEIGHT, -21.0],
    yaw: Math.PI,
    pitch: -0.05
  },
  roomBounds: { minX: b.minX, maxX: b.maxX, minZ: b.minY, maxZ: b.maxY, floorY: 0, ceilingY: CEILING_HEIGHT },
  colliders: layout.colliders,
  pois
};
