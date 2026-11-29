import test from 'node:test';
import assert from 'node:assert/strict';
import { scanToPlan, planToScan, scanBoxToPlanRect } from '../src/floor/scanPlacement.js';
import { FLOOR_1, FLOOR_1_SCANS, getFloor1Navigator, planPositionFromScan, scanPlacementForScene } from '../src/floor/floor1.js';
import { pointInRect } from '../src/floor/floorPlan.js';
import { SCENES } from '../src/config/scenes.js';

const close = (a, b, eps = 1e-9) => a.every((v, i) => Math.abs(v - b[i]) < eps);

test('scan ↔ plan transform round-trips for any rotation', () => {
  for (const rotationDeg of [0, 90, 180, 270, 37]) {
    const placement = { origin: [21.18, 14.82], rotationDeg };
    const p = [-2.4, 3.1];
    assert.ok(close(planToScan(placement, scanToPlan(placement, p)), p));
  }
  // 0°: scan −Z (stage) is north (smaller plan y); 180° flips it south.
  assert.ok(close(scanToPlan({ origin: [0, 0], rotationDeg: 0 }, [1, -2]), [1, -2]));
  assert.ok(close(scanToPlan({ origin: [0, 0], rotationDeg: 180 }, [1, -2]), [-1, 2]));
  const r = scanBoxToPlanRect({ origin: [0, 0], rotationDeg: 90 }, { minX: 0, maxX: 2, minZ: 0, maxZ: 1 });
  assert.ok(close([r.minX, r.maxX, r.minY, r.maxY], [-1, 0, 0, 2]));
});

const classroomLive = Boolean(scanPlacementForScene('nammaspace-classroom'));

test('room 504 has exactly one 3D scan placed on the floor', () => {
  assert.equal(FLOOR_1_SCANS.filter((s) => s.roomId === 'room-504').length, 1);
  assert.equal(planPositionFromScan('not-a-scene', 0, 0), null);
});

test('each live room reconstruction: spawn lands in its room and its door is reachable from the lobby', () => {
  const nav = getFloor1Navigator();
  for (const placement of FLOOR_1_SCANS.filter((s) => s.sceneId.startsWith('floor1-'))) {
    const { spawn } = placement.scene;
    const p = planPositionFromScan(placement.sceneId, spawn.position[0], spawn.position[2]);
    assert.equal(FLOOR_1.regionAt(nav.snapToWalkable(p)).id, placement.roomId, `${placement.sceneId} spawn outside its room`);
    const door = nav.pois.find((q) => q.kind === 'scan' && q.scan.sceneId === placement.sceneId && q.scan.poiId === 'poi-door');
    assert.ok(door, `${placement.sceneId} door not a destination`);
    assert.ok(nav.route(nav.defaultStart, door), `no route to ${placement.sceneId} door`);
  }
});

test('classroom scan is placed in room 504 and its whole footprint fits the room', { skip: !classroomLive && 'replaced by the 29 Nov 504 reconstruction' }, () => {
  const placement = scanPlacementForScene('nammaspace-classroom');
  assert.ok(placement);
  const room = FLOOR_1.rooms.find((r) => r.id === placement.roomId);
  assert.equal(room.number, '504');
  const b = SCENES['nammaspace-classroom'].roomBounds;
  const footprint = scanBoxToPlanRect(placement, { minX: b.minX, maxX: b.maxX, minZ: b.minZ, maxZ: b.maxZ });
  for (const corner of [[footprint.minX, footprint.minY], [footprint.maxX, footprint.maxY]]) {
    assert.ok(pointInRect(corner, room.rect), `scan corner ${corner} outside room 504`);
  }
  assert.equal(FLOOR_1_SCANS.filter((s) => s.roomId === 'room-504').length, 1);
});

test('places marked in the scan are floor destinations reachable from the lobby', { skip: !classroomLive && 'replaced by the 29 Nov 504 reconstruction' }, () => {
  const nav = getFloor1Navigator();
  const scanPois = nav.pois.filter((p) => p.kind === 'scan' && p.scan.sceneId === 'nammaspace-classroom');
  assert.equal(scanPois.length, SCENES['nammaspace-classroom'].pois.length);
  for (const poi of scanPois) {
    assert.equal(poi.roomId, 'room-504');
    const route = nav.route(nav.defaultStart, poi);
    assert.ok(route, `no route to ${poi.name}`);
    assert.ok(route.steps.some((s) => /Classroom 504/.test(s.text)), `${poi.name} route never enters 504`);
  }
  assert.equal(nav.search('classroom')[0].poi.id, 'room-504');
  assert.equal(nav.search('stage')[0].poi.scan.poiId, 'poi-stage');
});

test('scan desks block the floor grid; the 3D camera maps to a walkable plan spot', { skip: !classroomLive && 'replaced by the 29 Nov 504 reconstruction' }, () => {
  const nav = getFloor1Navigator();
  const desk = planPositionFromScan('nammaspace-classroom', -1.6, 0);
  assert.equal(nav.isWalkable(desk), false);
  // 180°: scan +Z (back of the room, BUILD tiers) is north, the stage end is south by the door.
  const spawn = planPositionFromScan('nammaspace-classroom', '0.30', '4.47');
  assert.ok(close(spawn, [20.88, 10.35], 1e-6));
  const stage = planPositionFromScan('nammaspace-classroom', 0, -6.2);
  assert.ok(stage[1] > 19, 'stage should be at the south end of 504');
  assert.equal(FLOOR_1.regionAt(nav.snapToWalkable(spawn)).id, 'room-504');
  assert.equal(planPositionFromScan('not-a-scene', 0, 0), null);
});
