import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import {
  BARREL_MIN_SPACING_PX,
  buildDailyDungeonMap,
  CELL_SIZE,
  getMaxBarrelsForObstacles,
  isNearDoorwayCell,
  LAYOUT_COLS,
  LAYOUT_ROWS,
} from '../shared/game/rooms.ts';

const SAMPLE_DATES = [
  '2026-11-18',
  '2026-11-19',
  '2026-11-20',
  '2026-11-21',
  '2026-11-25',
  '2026-12-01',
  '2026-12-06',
  '2026-12-12',
  '2026-12-19',
  '2026-12-25',
] as const;

void describe('Explosive barrel room density and placement balance', () => {
  void it('scales barrel counts down with obstacle density across dates and floors', () => {
    let openRooms = 0;
    let openBarrels = 0;
    let lightBlockRooms = 0;
    let denseBlockRooms = 0;
    let denseBarrels = 0;
    let heavyBlockRooms = 0;

    for (const date of SAMPLE_DATES) {
      for (let floor = 1; floor <= 6; floor += 1) {
        const map = buildDailyDungeonMap(date, floor, 'barrels');
        for (const room of map.rooms) {
          const bp = room.blueprint;
          if (!bp.hasHazard) continue;
          const barrels = bp.hazards.filter((h) => h.type === 'barrels');
          const blockCount = bp.obstacles.length;
          const cap = getMaxBarrelsForObstacles(blockCount);

          assert.ok(
            barrels.length >= 1,
            `${date} F${floor} R${room.roomIndex} should spawn at least 1 barrel`,
          );
          assert.ok(
            barrels.length <= cap,
            `${date} F${floor} R${room.roomIndex} (${blockCount} blocks) spawned ${barrels.length} barrels > cap ${cap}`,
          );
          assert.ok(
            barrels.length <= 3,
            `${date} F${floor} R${room.roomIndex} should never spawn 4+ barrels (got ${barrels.length})`,
          );

          if (blockCount === 0) {
            openRooms += 1;
            openBarrels += barrels.length;
            assert.ok(
              barrels.length >= 2 && barrels.length <= 3,
              `open room ${date} F${floor} R${room.roomIndex} should have 2-3 barrels (got ${barrels.length})`,
            );
          } else if (blockCount <= 2) {
            lightBlockRooms += 1;
            assert.ok(
              barrels.length <= 2,
              `light-block room (${blockCount} blocks) should have <= 2 barrels (got ${barrels.length})`,
            );
          } else {
            denseBlockRooms += 1;
            denseBarrels += barrels.length;
            assert.ok(
              barrels.length <= 2,
              `dense-block room (${blockCount} blocks) should have <= 2 barrels (got ${barrels.length})`,
            );
            if (blockCount >= 4) {
              heavyBlockRooms += 1;
              assert.equal(
                barrels.length,
                1,
                `heavy-block room (${blockCount} blocks) should cap at 1 barrel`,
              );
            }
          }
        }
      }
    }

    assert.equal(getMaxBarrelsForObstacles(4), 1, '4+ block rooms still cap at 1 barrel if generated');
    assert.ok(openRooms >= 5, `expected open barrel rooms in sample, got ${openRooms}`);
    assert.ok(lightBlockRooms >= 10, `expected light-block barrel rooms in sample, got ${lightBlockRooms}`);
    assert.ok(denseBlockRooms + heavyBlockRooms >= 10, `expected dense-block barrel rooms in sample, got ${denseBlockRooms + heavyBlockRooms}`);
    assert.ok(
      denseBarrels / Math.max(1, denseBlockRooms) < openBarrels / openRooms,
      'dense-block rooms should average fewer barrels than open rooms',
    );
  });

  void it('enforces clean spacing (>= 2.2 tiles / 124px) and keeps barrels out of tight block pockets and choke points', () => {
    let checkedPairs = 0;
    let checkedBarrels = 0;

    for (const date of SAMPLE_DATES) {
      for (let floor = 1; floor <= 6; floor += 1) {
        const map = buildDailyDungeonMap(date, floor, 'barrels');
        for (const room of map.rooms) {
          const bp = room.blueprint;
          const barrels = bp.hazards.filter((h) => h.type === 'barrels');
          if (barrels.length === 0) continue;

          const obsCells = new Set(
            bp.obstacles.map(
              (o) => `${Math.round(o.x / CELL_SIZE) - 1},${Math.round(o.y / CELL_SIZE) - 1}`,
            ),
          );
          const breakableCells = new Set(
            bp.breakables.map(
              (b) => `${Math.round((b.x - CELL_SIZE / 2) / CELL_SIZE) - 1},${Math.round((b.y - CELL_SIZE / 2) / CELL_SIZE) - 1}`,
            ),
          );
          const isObs = (i: number, j: number): boolean => obsCells.has(`${i},${j}`);
          const isSolid = (i: number, j: number): boolean =>
            i < 0 || i >= LAYOUT_COLS || j < 0 || j >= LAYOUT_ROWS || isObs(i, j);

          for (let a = 0; a < barrels.length; a += 1) {
            const ba = barrels[a]!;
            checkedBarrels += 1;
            const i = (ba.x - CELL_SIZE / 2) / CELL_SIZE - 1;
            const j = (ba.y - CELL_SIZE / 2) / CELL_SIZE - 1;
            assert.ok(Number.isInteger(i) && Number.isInteger(j), 'barrel sits on 56px tile grid');
            assert.equal(isNearDoorwayCell(i, j), false, 'barrel must stay clear of doorways');
            assert.ok(
              i >= 1 && i <= LAYOUT_COLS - 2 && j >= 1 && j <= LAYOUT_ROWS - 2,
              `barrel (${i},${j}) must stay off outer wall perimeter`,
            );
            assert.equal(obsCells.has(`${i},${j}`), false, 'barrel must not overlap obstacle block');
            assert.equal(breakableCells.has(`${i},${j}`), false, 'barrel must not overlap breakable prop');

            const orthoObs =
              (isObs(i - 1, j) ? 1 : 0) +
              (isObs(i + 1, j) ? 1 : 0) +
              (isObs(i, j - 1) ? 1 : 0) +
              (isObs(i, j + 1) ? 1 : 0);
            const isChoke =
              (isSolid(i - 1, j) && isSolid(i + 1, j)) ||
              (isSolid(i, j - 1) && isSolid(i, j + 1));

            assert.equal(isChoke, false, `${date} F${floor} R${room.roomIndex} barrel at (${i},${j}) sits in a choke point`);
            assert.ok(
              orthoObs <= 1,
              `${date} F${floor} R${room.roomIndex} barrel at (${i},${j}) sits in a tight block pocket (${orthoObs} adjacent blocks)`,
            );

            for (let b = a + 1; b < barrels.length; b += 1) {
              const bb = barrels[b]!;
              const dist = Math.hypot(ba.x - bb.x, ba.y - bb.y);
              checkedPairs += 1;
              assert.ok(
                dist >= BARREL_MIN_SPACING_PX && dist >= CELL_SIZE * 2.2,
                `${date} F${floor} R${room.roomIndex} barrels too close: ${dist.toFixed(1)}px`,
              );
            }
          }
        }
      }
    }

    assert.ok(checkedBarrels >= 100, `expected >= 100 barrels checked, got ${checkedBarrels}`);
    assert.ok(checkedPairs >= 40, `expected >= 40 barrel pairs checked, got ${checkedPairs}`);
  });

  void it('places barrels deterministically for a given date and floor', () => {
    const first = buildDailyDungeonMap('2026-12-06', 2, 'barrels');
    const second = buildDailyDungeonMap('2026-12-06', 2, 'barrels');
    assert.deepEqual(first, second);
  });
});
