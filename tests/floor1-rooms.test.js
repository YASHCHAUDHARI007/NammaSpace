import test from 'node:test';
import assert from 'node:assert/strict';
import { scanToPlan, scanBoxToPlanRect } from '../src/floor/scanPlacement.js';
import { FLOOR_1, FLOOR_1_ANNOTATIONS } from '../src/floor/floor1.js';
import { FLOOR_1_ROOM_SCENES } from '../src/config/floor1Scenes.js';

const scene = (id) => FLOOR_1_ROOM_SCENES.find((s) => s.id === id);
const placements = FLOOR_1_ANNOTATIONS.scans.filter((s) => s.sceneId.startsWith('floor1-'));

test('every 29 Nov room scan sits inside its plan room (LiDAR footprint, 0.6 m tolerance)', () => {
  for (const p of placements) {
    const room = FLOOR_1.rooms.find((r) => r.number === p.roomNumber);
    const b = scene(p.sceneId).roomBounds;
    const f = scanBoxToPlanRect(p, { minX: b.minX, maxX: b.maxX, minZ: b.minZ, maxZ: b.maxZ });
    const tol = 0.6;
    assert.ok(f.minX > room.rect.minX - tol && f.maxX < room.rect.maxX + tol, `${p.sceneId} x ${f.minX}..${f.maxX} vs ${room.rect.minX}..${room.rect.maxX}`);
    assert.ok(f.minY > room.rect.minY - tol && f.maxY < room.rect.maxY + tol, `${p.sceneId} y ${f.minY}..${f.maxY} vs ${room.rect.minY}..${room.rect.maxY}`);
  }
});

test("each scan's LiDAR door lands on the plan door of its room (within 0.6 m)", () => {
  for (const p of placements) {
    const room = FLOOR_1.rooms.find((r) => r.number === p.roomNumber);
    const door = FLOOR_1.doors.find((d) => d.roomId === room.id);
    const pos = scene(p.sceneId).pois[0].position;
    const at = scanToPlan(p, [pos[0], pos[2]]);
    const d = Math.hypot(at[0] - door.center[0], at[1] - door.center[1]);
    assert.ok(d < 0.6, `${p.sceneId} door ${at} is ${d.toFixed(2)} m from plan door ${door.center}`);
  }
});

test('Room 502 is labelled as an approximate copy of 501', () => {
  const s = scene('floor1-502');
  assert.equal(s.isReconstructed, false);
  assert.equal(s.isApproximateCopyOf, 'floor1-501');
  assert.match(s.name, /approximate/i);
  assert.match(placements.find((p) => p.sceneId === 'floor1-502').label, /copy of 501/);
});
