import test from 'node:test';
import assert from 'node:assert/strict';
import { FLOOR_1 } from '../src/floor/floor1.js';
import { FLOOR_1_SCANS } from '../src/floor/floor1.js';
import { buildFloorPreviewLayout, furnishClassroom, roomFrame } from '../src/floor/floorPreviewLayout.js';
import * as THREE from 'three';
import { addRoomShell } from '../src/viewer/buildFloorPreview.js';
import { FLOOR_PREVIEW_SCENE } from '../src/config/floorPreviewScene.js';
import { CollisionSystem } from '../src/viewer/collision.js';
import { validateSceneConfig } from '../src/viewer/sceneLoader.js';

const layout = buildFloorPreviewLayout();
const pointIn = ([x, y], r) => x >= r.minX && x <= r.maxX && y >= r.minY && y <= r.maxY;

test('floor model furnishes every unscanned room and leaves 504 to its real scan', () => {
  const furnished = layout.classrooms.map((c) => c.roomId).sort();
  const scanned = FLOOR_1_SCANS.map((s) => s.roomId);
  assert.ok(scanned.includes('room-504'));
  assert.deepEqual(furnished, ['room-501', 'room-502', 'room-503', 'room-505'].filter((id) => !scanned.includes(id)));
  assert.deepEqual(layout.scannedRooms.map((r) => r.roomId), scanned);
  for (const c of layout.classrooms) {
    const room = FLOOR_1.rooms.find((r) => r.id === c.roomId);
    assert.ok(c.desks.length >= 8, `${c.roomId} has only ${c.desks.length} desks`);
    for (const d of c.desks) assert.ok(pointIn(d.position, room.rect), `${c.roomId} desk outside room`);
    assert.ok(pointIn(c.screen.center, room.rect));
  }
});

test('stage is at the end of the room away from the door, like 504', () => {
  for (const room of FLOOR_1.rooms) {
    const door = FLOOR_1.doors.find((d) => d.roomId === room.id);
    const f = roomFrame(room, door);
    const [, doorV] = f.toLocal(door.center);
    assert.ok(doorV > f.length / 2 - 0.5, `${room.number}: door at v=${doorV.toFixed(1)} of ${f.length.toFixed(1)}`);
  }
  // Round trip of the room frame.
  const room = FLOOR_1.rooms[0];
  const f = roomFrame(room, null);
  const p = f.toPlan(1.2, 3.4);
  const [u, v] = f.toLocal(p);
  assert.ok(Math.abs(u - 1.2) < 1e-9 && Math.abs(v - 3.4) < 1e-9);
});

test('doorways stay open: walls are not thickened into the door gaps', () => {
  const collision = new CollisionSystem(FLOOR_PREVIEW_SCENE);
  for (const d of FLOOR_1.doors) {
    const inside = [d.center[0] - d.outward[0] * 0.8, d.center[1] - d.outward[1] * 0.8];
    const outside = [d.center[0] + d.outward[0] * 0.8, d.center[1] + d.outward[1] * 0.8];
    assert.ok(collision.isSegmentWalkable(outside, inside, 0.36), `door ${d.id} is blocked`);
  }
});

test('floor model scene validates and is labelled a temporary preview', () => {
  assert.doesNotThrow(() => validateSceneConfig(FLOOR_PREVIEW_SCENE));
  assert.equal(FLOOR_PREVIEW_SCENE.isReconstructed, false);
  assert.equal(FLOOR_PREVIEW_SCENE.isPreview, true);
  assert.equal(furnishClassroom(FLOOR_1.rooms[0], FLOOR_1.doors[0]).roomId, 'room-501');
});

test('all-real floor: each room scan carries its measured walls and door for the clip and the shell', () => {
  for (const scan of layout.embeddedScans.filter((s) => s.roomId !== 'corridor')) {
    const room = FLOOR_1.rooms.find((r) => r.id === scan.roomId).rect;
    const r = scan.clip.rect;
    assert.ok(scan.clip.ceilingY > 2, `${scan.sceneId} has a ceiling`);
    assert.equal(scan.clip.door.roomId, scan.roomId);
    // Measured walls stay within 0.75 m of the sketched room (worst: 504's east wall, 0.57 m past it once
    // registered to the corridor scan). They may sit well inside it: the sketch draws 505 20 m wide, LiDAR 14.4 m.
    assert.ok(r.minX > room.minX - 0.75 && r.maxX < room.maxX + 0.75 && r.minY > room.minY - 0.75 && r.maxY < room.maxY + 0.75, scan.sceneId);
  }
});

test('room shells close every wall but leave the doorway open', () => {
  for (const scan of layout.embeddedScans.filter((s) => s.clip)) {
    const group = new THREE.Group();
    addRoomShell(group, scan.clip, new THREE.MeshBasicMaterial());
    const { door } = scan.clip;
    // Does any piece cover plan point (x, y) at height h?
    const covers = (x, y, h) => group.children.some((m) => {
      const p = m.geometry.parameters;
      return Math.abs(m.position.x - x) <= p.width / 2 + 0.03 && Math.abs(m.position.z - y) <= p.depth / 2 + 0.03 && Math.abs(m.position.y - h) <= p.height / 2;
    });
    // The point on the shell's door side, level with the door: open at 1 m, closed above the lintel.
    const r = scan.clip.rect;
    const at = { N: r.minY - 0.05, S: r.maxY + 0.05, W: r.minX - 0.05, E: r.maxX + 0.05 }[door.side];
    const [x, y] = door.side === 'N' || door.side === 'S' ? [door.center[0], at] : [at, door.center[1]];
    assert.ok(!covers(x, y, 1.0), `${scan.sceneId} doorway is open`);
    assert.ok(covers(x, y, 3.0), `${scan.sceneId} lintel closes above the door`);
    // Halfway along the opposite wall is closed.
    const opp = { N: 'S', S: 'N', W: 'E', E: 'W' }[door.side];
    const at2 = { N: r.minY - 0.05, S: r.maxY + 0.05, W: r.minX - 0.05, E: r.maxX + 0.05 }[opp];
    const [x2, y2] = opp === 'N' || opp === 'S' ? [(r.minX + r.maxX) / 2, at2] : [at2, (r.minY + r.maxY) / 2];
    assert.ok(covers(x2, y2, 1.0), `${scan.sceneId} far wall is closed`);
  }
});
