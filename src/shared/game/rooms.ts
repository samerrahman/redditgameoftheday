import { createDailyStream, pickDailyRotation, type SeededRng } from '../rng.ts';
import type { BiomeId, DoorDirection, EnemyArchetype, HazardType, RoomType } from '../types.ts';
import type { BossBaseArchetype } from './enemies.ts';
import {
  ARENA_H,
  ARENA_W,
  PLAYER_SPAWN_X,
  PLAYER_SPAWN_Y,
  PLAY_MAX_X,
  PLAY_MAX_Y,
  PLAY_MIN_X,
  PLAY_MIN_Y,
} from './constants.ts';

export type WaveSpawn = {
  archetype: EnemyArchetype;
  x: number;
  y: number;
  bossBase?: BossBaseArchetype | undefined;
  bossVariant?: 0 | 1 | undefined;
  /** A Mimic disguised as a treasure chest (sleeps until the player walks up). */
  mimic?: boolean | undefined;
  dormant?: boolean | undefined;
};

export type HazardBlueprint = {
  id: number;
  type: HazardType;
  x: number;
  y: number;
  w: number;
  h: number;
  dirX: number;
  dirY: number;
  phaseOffset: number;
};

export type BreakableBlueprint = {
  id: number;
  x: number;
  y: number;
  hp: number;
  radius: number;
  kind: 'crate' | 'pillar' | 'chest';
};

/** Solid, indestructible block (one 56px floor cell). Blocks movement and projectiles. */
export type ObstacleBlueprint = {
  id: number;
  x: number;
  y: number;
  w: number;
  h: number;
};

/** Solid north-wall standing decor prop shared between collision sim and Phaser renderer. */
export type DecorPropBlueprint = {
  id: number;
  c: number;
  r: number;
  x: number;
  y: number;
  tall: boolean;
  variant: number;
};

export type RoomRewardType =
  | 'relics'
  | 'coin_cache'
  | 'synergy_relics'
  | 'fountain_and_relics'
  | 'boss_chest_and_portals'
  | 'endless_relics_and_portals';

export type RoomBlueprint = {
  roomIndex: number;
  roomType: RoomType;
  waves: WaveSpawn[][];
  hazards: HazardBlueprint[];
  breakables: BreakableBlueprint[];
  obstacles: ObstacleBlueprint[];
  decorProps: DecorPropBlueprint[];
  /** Which layout pattern was used (for debugging/tests). */
  layout: RoomLayoutId;
  rewardType: RoomRewardType;
  hpScale: number;
  hasHazard: boolean;
};

export type DungeonRoomNode = {
  id: number;
  roomIndex: number;
  gx: number;
  gy: number;
  bfsDist: number;
  doors: Partial<Record<DoorDirection, number>>;
  blueprint: RoomBlueprint;
};

export type DailyDungeonMap = {
  utcDate: string;
  floor: number;
  totalRooms: number;
  startRoomId: number;
  bossRoomId: number;
  rooms: DungeonRoomNode[];
};

const DIR_DELTAS: Record<DoorDirection, { dx: number; dy: number }> = {
  north: { dx: 0, dy: -1 },
  south: { dx: 0, dy: 1 },
  east: { dx: 1, dy: 0 },
  west: { dx: -1, dy: 0 },
};

const ALL_DIRS: readonly DoorDirection[] = ['north', 'east', 'west', 'south'];

export function oppositeDirection(dir: DoorDirection): DoorDirection {
  switch (dir) {
    case 'north':
      return 'south';
    case 'south':
      return 'north';
    case 'east':
      return 'west';
    case 'west':
      return 'east';
  }
}

// ---------------------------------------------------------------------------
// Room layouts: patterns of solid blocks on the interior 10x6 grid of 56px cells.
// Cell (i, j) covers x = (i + 1) * 56 .. +56, y = (j + 1) * 56 .. +56.
// ---------------------------------------------------------------------------

export const CELL_SIZE = 56;
export const LAYOUT_COLS = 10;
export const LAYOUT_ROWS = 6;

export type RoomLayoutId =
  | 'open'
  | 'asymmetric'
  | 'diagonal'
  | 'cover_bar'
  | 'l_cover'
  | 'staggered'
  | 'scatter';

type CellCoord = readonly [number, number];

const LAYOUT_TEMPLATE_GROUPS: Record<
  Exclude<RoomLayoutId, 'open' | 'scatter'>,
  ReadonlyArray<readonly CellCoord[]>
> = {
  asymmetric: [
    [[2, 1], [3, 2], [7, 4]],
    [[1, 1], [3, 3], [7, 2]],
    [[2, 2], [6, 1], [8, 4]],
    [[2, 4], [3, 2], [7, 1]],
    [[2, 1], [7, 3]],
  ],
  diagonal: [
    [[2, 1], [3, 2], [6, 3], [7, 4]],
    [[1, 1], [3, 2], [6, 4]],
    [[2, 2], [3, 3], [7, 1]],
    [[2, 4], [6, 2], [7, 1]],
  ],
  cover_bar: [
    [[2, 1], [3, 1], [7, 3]],
    [[2, 2], [2, 3], [7, 1], [6, 4]],
    [[3, 1], [3, 2], [7, 4]],
    [[2, 4], [3, 4], [7, 2]],
  ],
  l_cover: [
    [[2, 1], [3, 1], [2, 2], [7, 4]],
    [[6, 1], [7, 1], [7, 2], [2, 3]],
    [[2, 3], [2, 4], [3, 4], [7, 1]],
    [[6, 1], [7, 1], [7, 2]],
  ],
  staggered: [
    [[2, 1], [6, 2], [3, 4]],
    [[1, 1], [6, 1], [3, 3], [8, 4]],
    [[3, 1], [7, 2], [2, 3], [6, 4]],
    [[2, 2], [7, 1], [6, 4]],
  ],
};

/**
 * Interior tiles immediately around any cardinal doorway frame or entry lane.
 * Kept free of obstacles, hazards, breakables and biome props so doorways stay clear.
 */
export function isNearDoorwayCell(i: number, j: number): boolean {
  const northApron = i >= 3 && i <= 6 && (j === 0 || (j === 1 && (i === 4 || i === 5)));
  const southApron = i >= 3 && i <= 6 && (j === LAYOUT_ROWS - 1 || (j === LAYOUT_ROWS - 2 && (i === 4 || i === 5)));
  const westApron = j >= 1 && j <= 4 && (i === 0 || (i === 1 && (j === 2 || j === 3)));
  const eastApron = j >= 1 && j <= 4 && (i === LAYOUT_COLS - 1 || (i === LAYOUT_COLS - 2 && (j === 2 || j === 3)));
  return northApron || southApron || westApron || eastApron;
}

/**
 * Cells that must stay free of solid blocks: the outer wall ring, doorway
 * aprons, the central 2x2 reward/stairs/boss core and player spawn.
 */
export function isReservedCell(i: number, j: number): boolean {
  const onPerimeter = i <= 0 || i >= LAYOUT_COLS - 1 || j <= 0 || j >= LAYOUT_ROWS - 1;
  const doorApron = isNearDoorwayCell(i, j);
  const centre = i >= 4 && i <= 5 && j >= 2 && j <= 3;
  const spawn = i >= 4 && i <= 5 && j >= 4;
  return onPerimeter || doorApron || centre || spawn;
}

/**
 * Verifies that an obstacle layout stays within block budget (<= 5), only uses
 * non-reserved interior cells, avoids clumpy blobs, and preserves full 4-way
 * BFS walkability between every doorway, spawn, centre and floor tile.
 */
export function areObstaclesValid(cells: ReadonlyArray<CellCoord>): boolean {
  if (cells.length > 5) return false;
  const blocked = new Set<string>();
  for (const [i, j] of cells) {
    if (i <= 0 || i >= LAYOUT_COLS - 1 || j <= 0 || j >= LAYOUT_ROWS - 1) return false;
    if (isReservedCell(i, j) || isNearDoorwayCell(i, j)) return false;
    const key = `${i},${j}`;
    if (blocked.has(key)) return false;
    blocked.add(key);
  }
  for (const [i, j] of cells) {
    let adjObstacles = 0;
    for (const [di, dj] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ] as const) {
      if (blocked.has(`${i + di},${j + dj}`)) adjObstacles += 1;
    }
    if (adjObstacles > 2) return false;
  }

  // BFS from central core (4, 2) over every walkable cell in the 10x6 interior grid.
  const visited = new Set<string>(['4,2']);
  const queue: Array<[number, number]> = [[4, 2]];
  while (queue.length > 0) {
    const [cx, cy] = queue.shift()!;
    for (const [di, dj] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ] as const) {
      const ni = cx + di;
      const nj = cy + dj;
      if (ni < 0 || ni >= LAYOUT_COLS || nj < 0 || nj >= LAYOUT_ROWS) continue;
      const key = `${ni},${nj}`;
      if (blocked.has(key) || visited.has(key)) continue;
      visited.add(key);
      queue.push([ni, nj]);
    }
  }
  return visited.size === LAYOUT_COLS * LAYOUT_ROWS - blocked.size;
}

function cellToObstacle(i: number, j: number, id: number): ObstacleBlueprint {
  return { id, x: (i + 1) * CELL_SIZE, y: (j + 1) * CELL_SIZE, w: CELL_SIZE, h: CELL_SIZE };
}

function cellCenter(i: number, j: number): { x: number; y: number } {
  return { x: (i + 1.5) * CELL_SIZE, y: (j + 1.5) * CELL_SIZE };
}

function pickFreeCells(
  candidates: readonly (readonly [number, number])[],
  blocked: Set<string>,
  count: number,
): Array<[number, number]> {
  const chosen: Array<[number, number]> = [];
  for (const [i, j] of candidates) {
    if (chosen.length >= count) break;
    const key = `${i},${j}`;
    if (blocked.has(key)) continue;
    blocked.add(key);
    chosen.push([i, j]);
  }
  return chosen;
}

function listFreeInteriorCells(): Array<[number, number]> {
  const free: Array<[number, number]> = [];
  for (let j = 1; j < LAYOUT_ROWS - 1; j += 1) {
    for (let i = 1; i < LAYOUT_COLS - 1; i += 1) {
      if (!isReservedCell(i, j)) free.push([i, j]);
    }
  }
  return free;
}

export function buildObstacles(rng: SeededRng, layout: RoomLayoutId, roomIndex: number): ObstacleBlueprint[] {
  if (layout === 'open') return [];

  let cells: Array<[number, number]> = [];
  if (layout === 'scatter') {
    const target = rng.int(1, 5);
    const pool = rng.shuffle(listFreeInteriorCells());
    for (const [i, j] of pool) {
      if (cells.length >= target) break;
      const next: Array<[number, number]> = [...cells, [i, j]];
      if (areObstaclesValid(next)) {
        cells = next;
      }
    }
  } else {
    const base = rng.pick(LAYOUT_TEMPLATE_GROUPS[layout]);
    const flipX = rng.next() < 0.5;
    const flipY = rng.next() < 0.5;
    const transformed = base.map(([bi, bj]): [number, number] => [
      flipX ? LAYOUT_COLS - 1 - bi : bi,
      flipY ? LAYOUT_ROWS - 1 - bj : bj,
    ]);
    // Randomly add or trim 1 block for extra room-to-room variety.
    const roll = rng.next();
    if (roll < 0.28 && transformed.length > 2) {
      const dropIdx = rng.int(0, transformed.length - 1);
      transformed.splice(dropIdx, 1);
    } else if (roll > 0.72 && transformed.length < 4) {
      const existing = new Set(transformed.map(([x, y]) => `${x},${y}`));
      const extraPool = rng.shuffle(listFreeInteriorCells()).filter(([x, y]) => !existing.has(`${x},${y}`));
      for (const cand of extraPool) {
        if (areObstaclesValid([...transformed, cand])) {
          transformed.push(cand);
          break;
        }
      }
    }
    for (const cand of transformed) {
      const next: Array<[number, number]> = [...cells, cand];
      if (areObstaclesValid(next)) cells = next;
    }
  }
  return cells.map(([i, j], k) => cellToObstacle(i, j, roomIndex * 100 + k));
}

function circleHitsObstacle(x: number, y: number, r: number, obstacles: readonly ObstacleBlueprint[]): boolean {
  return obstacles.some((o) => {
    const cx = Math.max(o.x, Math.min(o.x + o.w, x));
    const cy = Math.max(o.y, Math.min(o.y + o.h, y));
    return Math.hypot(x - cx, y - cy) < r;
  });
}

/** Floor 1's varied layout archetypes: never the same layout twice in a row. */
const FLOOR_ONE_LAYOUTS: readonly RoomLayoutId[] = ['asymmetric', 'diagonal', 'cover_bar', 'l_cover', 'staggered'];

function pickLayout(
  rng: SeededRng,
  role: 'entrance' | 'boss' | 'room',
  floor: number,
  floorOneSlot = 0,
  floorOneDeck: readonly RoomLayoutId[] = FLOOR_ONE_LAYOUTS,
): RoomLayoutId {
  if (role === 'entrance' && floor === 1) return 'open';
  if (floor === 1 && role === 'room') return floorOneDeck[floorOneSlot % floorOneDeck.length]!;
  if (role === 'boss') return rng.pick(['open', 'asymmetric', 'diagonal'] as const);
  return rng.pick([
    'open',
    'asymmetric',
    'diagonal',
    'cover_bar',
    'l_cover',
    'staggered',
    'scatter',
    'scatter',
  ] as const);
}

function getSafeSpawnPoint(
  rng: SeededRng,
  avoidCenter = false,
  obstacles: readonly ObstacleBlueprint[] = [],
): { x: number; y: number } {
  const doorCenters = [
    { x: ARENA_W / 2, y: PLAY_MIN_Y },
    { x: ARENA_W / 2, y: PLAY_MAX_Y },
    { x: PLAY_MIN_X, y: ARENA_H / 2 },
    { x: PLAY_MAX_X, y: ARENA_H / 2 },
  ];

  for (let attempt = 0; attempt < 24; attempt += 1) {
    const x = rng.range(PLAY_MIN_X + 52, PLAY_MAX_X - 52);
    const y = rng.range(PLAY_MIN_Y + 46, PLAY_MAX_Y - 46);
    const distFromSpawn = Math.hypot(x - PLAYER_SPAWN_X, y - PLAYER_SPAWN_Y);
    const distFromCenter = Math.hypot(x - ARENA_W / 2, y - ARENA_H / 2);
    const clearOfDoors = doorCenters.every((d) => Math.hypot(x - d.x, y - d.y) >= 112);
    const clearOfBlocks = !circleHitsObstacle(x, y, 28, obstacles);
    if (
      distFromSpawn >= 100 &&
      clearOfDoors &&
      clearOfBlocks &&
      (!avoidCenter || distFromCenter >= 70)
    ) {
      return { x, y };
    }
  }
  for (let j = 0; j < LAYOUT_ROWS; j += 1) {
    for (let i = 0; i < LAYOUT_COLS; i += 1) {
      const x = (i + 1.5) * CELL_SIZE;
      const y = (j + 1.5) * CELL_SIZE;
      const distFromSpawn = Math.hypot(x - PLAYER_SPAWN_X, y - PLAYER_SPAWN_Y);
      const clearOfDoors = doorCenters.every((d) => Math.hypot(x - d.x, y - d.y) >= 112);
      if (distFromSpawn >= 100 && clearOfDoors && !circleHitsObstacle(x, y, 28, obstacles)) {
        return { x, y };
      }
    }
  }
  return { x: Math.round(ARENA_W * 0.25), y: Math.round(ARENA_H * 0.28) };
}

const HAZARD_CELLS: readonly (readonly [number, number])[] = (
  [
    [2, 1], [7, 1], [2, 4], [7, 4],
    [3, 1], [6, 1], [1, 1], [8, 1],
    [1, 4], [8, 4], [2, 2], [7, 2],
    [2, 3], [7, 3], [2, 0], [7, 0],
    [2, 5], [7, 5],
  ] as const
).filter(([i, j]) => !isNearDoorwayCell(i, j));

/** Minimum center-to-center spacing (px) enforced between spawned explosive barrels (~2.2 tiles). */
export const BARREL_MIN_SPACING_PX = 124;

/**
 * Interior cells eligible for explosive barrels: off the outer wall ring, clear
 * of doorways, central reward/stairs core, and player spawn blast zone.
 */
const BARREL_CANDIDATE_CELLS: readonly CellCoord[] = (() => {
  const cells: CellCoord[] = [];
  for (let j = 1; j <= LAYOUT_ROWS - 2; j += 1) {
    for (let i = 1; i <= LAYOUT_COLS - 2; i += 1) {
      if (isNearDoorwayCell(i, j)) continue;
      if (i >= 4 && i <= 5 && j >= 2 && j <= 3) continue;
      if (j === 4 && (i === 3 || i === 6)) continue;
      cells.push([i, j]);
    }
  }
  return cells;
})();

/** Maximum explosive barrels allowed in a barrel room given its obstacle block count. */
export function getMaxBarrelsForObstacles(obstacleCount: number): number {
  if (obstacleCount <= 0) return 3;
  if (obstacleCount <= 3) return 2;
  return 1;
}

function pickBarrelCells(
  rng: SeededRng,
  blockedCells: Set<string>,
  avoidSpawns: readonly WaveSpawn[] = [],
): Array<[number, number]> {
  const obstacleCells = new Set(blockedCells);
  const obstacleCount = obstacleCells.size;
  const maxBarrels = getMaxBarrelsForObstacles(obstacleCount);
  const target =
    obstacleCount <= 0
      ? rng.int(2, maxBarrels)
      : obstacleCount <= 2
        ? maxBarrels
        : obstacleCount === 3
          ? rng.int(1, maxBarrels)
          : maxBarrels;

  const isObstacle = (i: number, j: number): boolean => obstacleCells.has(`${i},${j}`);
  const isSolid = (i: number, j: number): boolean =>
    i < 0 || i >= LAYOUT_COLS || j < 0 || j >= LAYOUT_ROWS || isObstacle(i, j);
  const clearOfSpawns = (i: number, j: number): boolean => {
    if (avoidSpawns.length === 0) return true;
    const pt = cellCenter(i, j);
    return avoidSpawns.every((sp) => Math.hypot(sp.x - pt.x, sp.y - pt.y) >= CELL_SIZE * 1.4);
  };

  // Prefer open cells completely clear of orthogonal obstacle blocks and tight pockets/chokes.
  const openClear: Array<[number, number]> = [];
  const openNearSpawn: Array<[number, number]> = [];
  const diagTight: Array<[number, number]> = [];
  const fallback: Array<[number, number]> = [];

  for (const [i, j] of BARREL_CANDIDATE_CELLS) {
    if (blockedCells.has(`${i},${j}`)) continue;
    const orthoObs =
      (isObstacle(i - 1, j) ? 1 : 0) +
      (isObstacle(i + 1, j) ? 1 : 0) +
      (isObstacle(i, j - 1) ? 1 : 0) +
      (isObstacle(i, j + 1) ? 1 : 0);
    const diagObs =
      (isObstacle(i - 1, j - 1) ? 1 : 0) +
      (isObstacle(i + 1, j - 1) ? 1 : 0) +
      (isObstacle(i - 1, j + 1) ? 1 : 0) +
      (isObstacle(i + 1, j + 1) ? 1 : 0);
    const isChoke =
      (isSolid(i - 1, j) && isSolid(i + 1, j)) || (isSolid(i, j - 1) && isSolid(i, j + 1));

    if (isChoke || orthoObs >= 2) continue;

    if (orthoObs === 0 && diagObs <= 1) {
      if (clearOfSpawns(i, j)) openClear.push([i, j]);
      else openNearSpawn.push([i, j]);
    } else if (orthoObs === 0) {
      diagTight.push([i, j]);
    } else if (orthoObs === 1 && diagObs === 0) {
      fallback.push([i, j]);
    }
  }

  const chosen: Array<[number, number]> = [];
  const tiers = [
    rng.shuffle(openClear),
    rng.shuffle(openNearSpawn),
    rng.shuffle(diagTight),
    rng.shuffle(fallback),
  ];
  for (const pool of tiers) {
    for (const [i, j] of pool) {
      if (chosen.length >= target) break;
      const wellSpaced = chosen.every(
        ([pi, pj]) => Math.hypot((i - pi) * CELL_SIZE, (j - pj) * CELL_SIZE) >= BARREL_MIN_SPACING_PX,
      );
      if (!wellSpaced) continue;
      chosen.push([i, j]);
      blockedCells.add(`${i},${j}`);
    }
    if (chosen.length >= target) break;
  }

  return chosen;
}

function buildHazards(
  rng: SeededRng,
  hazardType: HazardType,
  roomIndex: number,
  blockedCells: Set<string>,
  avoidSpawns: readonly WaveSpawn[] = [],
): HazardBlueprint[] {
  const hazards: HazardBlueprint[] = [];
  if (hazardType === 'spikes') {
    const cells = pickFreeCells(HAZARD_CELLS, blockedCells, 4);
    cells.forEach(([i, j], idx) => {
      const pt = cellCenter(i, j);
      hazards.push({
        id: roomIndex * 100 + idx,
        type: 'spikes',
        x: pt.x,
        y: pt.y,
        w: CELL_SIZE,
        h: CELL_SIZE,
        dirX: 0,
        dirY: 0,
        phaseOffset: (idx % 2) * 1.6,
      });
    });
  } else if (hazardType === 'barrels') {
    const cells = pickBarrelCells(rng, blockedCells, avoidSpawns);
    cells.forEach(([i, j], idx) => {
      const pt = cellCenter(i, j);
      hazards.push({
        id: roomIndex * 100 + idx,
        type: 'barrels',
        x: pt.x,
        y: pt.y,
        w: CELL_SIZE,
        h: CELL_SIZE,
        dirX: 0,
        dirY: 0,
        phaseOffset: 0,
      });
    });
  } else {
    const dir = rng.next() < 0.5 ? 1 : -1;
    hazards.push(
      {
        id: roomIndex * 100 + 1,
        type: 'currents',
        x: ARENA_W / 2,
        y: cellCenter(0, 2).y,
        w: CELL_SIZE * 4,
        h: CELL_SIZE,
        dirX: dir,
        dirY: 0,
        phaseOffset: 0,
      },
      {
        id: roomIndex * 100 + 2,
        type: 'currents',
        x: ARENA_W / 2,
        y: cellCenter(0, 3).y,
        w: CELL_SIZE * 4,
        h: CELL_SIZE,
        dirX: -dir,
        dirY: 0,
        phaseOffset: 0,
      },
    );
  }
  return hazards;
}

function buildBossPillars(roomIndex: number, blockedCells: Set<string>): BreakableBlueprint[] {
  const candidates: readonly (readonly [number, number])[] = (
    [
      [2, 2], [7, 2], [2, 3], [7, 3], [2, 1], [7, 1],
    ] as const
  ).filter(([i, j]) => !isNearDoorwayCell(i, j));
  return pickFreeCells(candidates, blockedCells, 2).map(([i, j], idx) => {
    const pt = cellCenter(i, j);
    return { id: roomIndex * 1000 + idx, x: pt.x, y: pt.y, hp: 50, radius: 24, kind: 'pillar' as const };
  });
}

export type RoomPropKind = 'crate' | 'chest' | 'mimic';

/**
 * Every non-boss room gets exactly one prop near the middle of the room: a crate
 * (break it), a treasure chest (walk up to open it) or a Mimic wearing a chest disguise.
 */
function buildRoomProp(
  rng: SeededRng,
  roomIndex: number,
  blockedCells: Set<string>,
  obstacles: readonly ObstacleBlueprint[],
  opts: { forceChest: boolean; allowMimic: boolean },
): { breakables: BreakableBlueprint[]; mimic?: WaveSpawn } {
  const fountainCell = { i: 4.5, j: 4 };
  const candidates: Array<[number, number]> = [];
  for (let j = 1; j <= 4; j += 1) {
    for (let i = 2; i <= 7; i += 1) {
      if (isNearDoorwayCell(i, j)) continue;
      if (j === 4 && i >= 3 && i <= 6) continue; // player spawn lane + fountain
      if (Math.abs(i - fountainCell.i) < 1 && j === fountainCell.j) continue;
      if (blockedCells.has(`${i},${j}`)) continue;
      const pt = cellCenter(i, j);
      if (circleHitsObstacle(pt.x, pt.y, 26, obstacles)) continue;
      candidates.push([i, j]);
    }
  }
  if (candidates.length === 0) return { breakables: [] };
  // Favour cells close to the centre, but keep it random.
  const centre = { i: 4.5, j: 2.5 };
  const sorted = [...candidates].sort(
    (a, b) => Math.hypot(a[0] - centre.i, a[1] - centre.j) - Math.hypot(b[0] - centre.i, b[1] - centre.j),
  );
  const near = sorted.slice(0, Math.max(3, Math.ceil(sorted.length * 0.6)));
  const [ci, cj] = rng.pick(near);
  blockedCells.add(`${ci},${cj}`);
  const pt = cellCenter(ci, cj);

  const roll = rng.next();
  const kind: RoomPropKind = opts.forceChest
    ? 'chest'
    : opts.allowMimic && roll >= 0.78
      ? 'mimic'
      : roll < 0.5
        ? 'crate'
        : 'chest';
  if (kind === 'mimic') {
    return {
      breakables: [],
      mimic: { archetype: 'chaser', x: pt.x, y: pt.y, mimic: true, dormant: true },
    };
  }
  return {
    breakables: [
      {
        id: roomIndex * 1000,
        x: pt.x,
        y: pt.y,
        hp: kind === 'chest' ? 1 : 22,
        radius: 22,
        kind,
      },
    ],
  };
}

function makeWave(
  rng: SeededRng,
  archetypes: EnemyArchetype[],
  obstacles: readonly ObstacleBlueprint[] = [],
): WaveSpawn[] {
  return archetypes.map((archetype) => {
    const pt = getSafeSpawnPoint(rng, archetype === 'boss', obstacles);
    return { archetype, x: pt.x, y: pt.y };
  });
}

function connectNodes(a: DungeonRoomNode, dir: DoorDirection, b: DungeonRoomNode): void {
  a.doors[dir] = b.id;
  b.doors[oppositeDirection(dir)] = a.id;
}

export type FloorScaling = {
  floor: number;
  /** Multiplier on regular enemy HP. */
  hpScale: number;
  /** Multiplier on boss HP. */
  bossHpScale: number;
  /** Multiplier on enemy damage. */
  damageMult: number;
  /** Multiplier on enemy movement speed. */
  speedMult: number;
  /** Multiplier on coin drops, so deeper floors pay out more. */
  coinMult: number;
  /** Extra enemies added to every wave. */
  extraEnemies: number;
};

export const BIOME_ORDER: readonly BiomeId[] = [
  'dungeon',
  'candy',
  'neon',
  'space',
  'reef',
  'haunted',
  'sky',
];

/** The themed worlds (original art) shown right after the Dungeon. */
export const THEMED_WORLDS: readonly BiomeId[] = ['candy', 'neon', 'space', 'reef', 'haunted', 'sky'];

/**
 * Floor 1 is always The Keep ('dungeon'), Floors 2-7 cycle the 6 themed worlds
 * (starting world rotates daily without consecutive repeats), and Floor 8 loops
 * back to Floor 1 so all floors use the 7 distinct biomes.
 */
export function getDailyBiomeOrder(utcDate: string): readonly BiomeId[] {
  const firstThemed = pickDailyRotation(utcDate, 'themed-f2', THEMED_WORLDS);
  const restThemed = THEMED_WORLDS.filter((b) => b !== firstThemed);
  const rng = createDailyStream(utcDate, 'biome-order');
  return ['dungeon', firstThemed, ...rng.shuffle(restThemed)];
}

/**
 * Each world has its own monster cast, listed in the order it unlocks. The first
 * floors only use a few kinds so new players learn them; variety grows with depth.
 */
export const BIOME_ROSTERS: Record<BiomeId, readonly EnemyArchetype[]> = {
  dungeon: ['chaser', 'archer', 'myconid', 'shooter', 'charger', 'imp'],
  candy: ['chaser', 'stampede', 'myconid', 'bomber', 'shooter', 'charger'],
  neon: ['chaser', 'shooter', 'mortar_tank', 'imp', 'charger', 'archer'],
  space: ['shade', 'chaser', 'archer', 'mortar_tank', 'imp', 'charger'],
  reef: ['chaser', 'shooter', 'yeti', 'charger', 'myconid', 'archer'],
  haunted: ['shade', 'chaser', 'archer', 'shooter', 'imp', 'charger'],
  sky: ['imp', 'bomber', 'archer', 'chaser', 'shooter', 'stampede'],
  snow: ['yeti', 'chaser', 'archer', 'charger', 'shooter', 'shade'],
  town: ['bomber', 'chaser', 'archer', 'charger', 'shooter', 'imp'],
  battle: ['mortar_tank', 'archer', 'charger', 'chaser', 'shooter', 'bomber'],
  farm: ['stampede', 'myconid', 'chaser', 'archer', 'charger', 'imp'],
};

/** How many monster kinds a floor may use (Floor 1 keeps it to three). */
export function getRosterSizeForFloor(floor: number): number {
  const f = Math.max(1, Math.floor(floor));
  if (f <= 2) return 3;
  if (f === 3) return 4;
  if (f <= 5) return 5;
  return 6;
}

/** The monster kinds that can appear on a floor (its world's cast, gated by depth). */
export function getFloorRoster(floor: number, utcDate?: string): EnemyArchetype[] {
  const roster = BIOME_ROSTERS[getBiomeIdForFloor(floor, utcDate)];
  return roster.slice(0, getRosterSizeForFloor(floor));
}

/** The world's headline monster: the first of its cast. */
export function getFloorSignatureEnemy(floor: number, utcDate?: string): EnemyArchetype {
  return BIOME_ROSTERS[getBiomeIdForFloor(floor, utcDate)][0]!;
}

export function getBiomeIdForFloor(floor: number, utcDate?: string): BiomeId {
  const f = Math.max(1, Math.floor(floor));
  const order = utcDate ? getDailyBiomeOrder(utcDate) : BIOME_ORDER;
  return order[(f - 1) % order.length]!;
}

export const BIOME_SIGNATURE_ENEMY: Record<BiomeId, EnemyArchetype> = Object.fromEntries(
  (Object.keys(BIOME_ROSTERS) as BiomeId[]).map((id) => [id, BIOME_ROSTERS[id][0]!]),
) as Record<BiomeId, EnemyArchetype>;

/** Floor 1 bosses are giant versions of the Keep's first monsters (slime, mimic, mushroom, archer). */
const FLOOR_1_BOSS_POOL: ReadonlyArray<{ bossBase: BossBaseArchetype; bossVariant: 0 | 1 }> = [
  { bossBase: 'chaser', bossVariant: 0 },
  { bossBase: 'myconid', bossVariant: 0 },
  { bossBase: 'archer', bossVariant: 0 },
  { bossBase: 'chaser', bossVariant: 1 },
];

export function getFloorBossSpec(
  floor: number,
  utcDate: string,
): { bossBase: BossBaseArchetype; bossVariant: 0 | 1 } {
  const f = Math.max(1, Math.floor(floor));
  const f1Boss = pickDailyRotation(utcDate, 'boss-f1', FLOOR_1_BOSS_POOL);
  if (f === 1) return f1Boss;
  // Deeper floors: a giant version of one of this world's own monsters.
  const roster = BIOME_ROSTERS[getBiomeIdForFloor(f, utcDate)];
  const rng = createDailyStream(utcDate, `boss-f${f}`);
  const bossBase = rng.pick(roster) as BossBaseArchetype;
  const bossVariant: 0 | 1 = bossBase === 'chaser' || bossBase === 'charger' ? (rng.next() < 0.5 ? 0 : 1) : 0;
  return { bossBase, bossVariant };
}

export function getFloorScaling(floor: number): FloorScaling {
  const f = Math.max(1, Math.floor(floor));
  const depth = f - 1;
  return {
    floor: f,
    hpScale: 1 + 0.3 * depth,
    bossHpScale: f === 1 ? 0.65 : 1 + 0.45 * depth,
    damageMult: 1 + 0.12 * depth,
    speedMult: Math.min(1.3, 1 + 0.03 * depth),
    coinMult: 1 + 0.12 * depth,
    extraEnemies: Math.min(3, Math.floor(depth / 2)),
  };
}

function withExtras(
  rng: SeededRng,
  base: EnemyArchetype[],
  floor: number,
  extraEnemies: number,
  utcDate?: string,
): EnemyArchetype[] {
  const pool = getFloorRoster(floor, utcDate);
  const out = [...base];
  for (let i = 0; i < extraEnemies; i += 1) out.push(rng.pick(pool));
  return out;
}

/**
 * Builds one floor of the daily dungeon using Binding of Isaac style BFS floor
 * expansion: grow branching arms into neighbors that touch at most one existing room
 * (preventing 2x2 blobs and creating distinct dead-end leaves), then place the boss
 * at the farthest dead-end and special rooms on the remaining dead-ends.
 */
function buildDecorProps(
  rng: SeededRng,
  roomIndex: number,
  roomType: RoomType,
  bp: Pick<RoomBlueprint, 'obstacles' | 'breakables' | 'hazards' | 'waves'>,
): DecorPropBlueprint[] {
  const blocked = [
    ...bp.obstacles.map((o) => ({ x: o.x + o.w / 2, y: o.y + o.h / 2 })),
    ...bp.breakables.map((b) => ({ x: b.x, y: b.y })),
    ...bp.hazards.map((h) => ({ x: h.x, y: h.y })),
    ...bp.waves.flat().map((w) => ({ x: w.x, y: w.y })),
  ];
  const colsToTry = roomType === 'boss' ? [1, 10] : [1, 2, 3, 8, 9, 10];
  const r = 1;
  const candidates = colsToTry
    .map((c) => ({
      c,
      r,
      x: c * CELL_SIZE + CELL_SIZE / 2,
      y: r * CELL_SIZE + CELL_SIZE / 2,
    }))
    .filter((spot) => blocked.every((b) => Math.hypot(b.x - spot.x, b.y - spot.y) >= 64));
  if (candidates.length === 0) return [];
  const count = Math.min(candidates.length, roomType === 'boss' ? rng.int(0, 1) : rng.int(0, 3));
  const picked = rng.shuffle(candidates).slice(0, count);
  return picked.map((spot, idx) => ({
    id: roomIndex * 100 + idx,
    c: spot.c,
    r: spot.r,
    x: spot.x,
    y: spot.y,
    tall: true,
    variant: idx,
  }));
}

export function buildDailyDungeonMap(
  utcDate: string,
  floor: number,
  dailyHazard: HazardType,
  extraCrates = 0,
): DailyDungeonMap {
  const f = Math.max(1, Math.floor(floor));
  const scaling = getFloorScaling(f);
  const sizeRng = createDailyStream(utcDate, `floor-${f}-map`);
  const totalRooms = Math.min(8, 5 + Math.floor((f - 1) / 2) + sizeRng.int(0, 1));
  const entranceMaxDoors = f === 1 ? 2 : 3;
  const requiredDeadEnds = totalRooms >= 6 ? 3 : 2;

  const emptyBlueprint = (roomIndex: number): RoomBlueprint => ({
    roomIndex,
    roomType: 'escalation',
    waves: [],
    hazards: [],
    breakables: [],
    obstacles: [],
    decorProps: [],
    layout: 'open',
    rewardType: 'relics',
    hpScale: 1,
    hasHazard: false,
  });

  const degree = (n: DungeonRoomNode): number => Object.keys(n.doors).length;

  let nodes: DungeonRoomNode[] = [];
  let bestDeadEndCount = -1;

  for (let attempt = 0; attempt < 24; attempt += 1) {
    const rng = createDailyStream(
      utcDate,
      attempt === 0 ? `floor-${f}-map` : `floor-${f}-map-r${attempt}`,
    );
    if (attempt === 0) rng.int(0, 1);

    const candNodes: DungeonRoomNode[] = [];
    const makeNode = (gx: number, gy: number, bfsDist: number): DungeonRoomNode => {
      const id = candNodes.length;
      return { id, roomIndex: id + 1, gx, gy, bfsDist, doors: {}, blueprint: emptyBlueprint(id + 1) };
    };

    const start = makeNode(0, 0, 0);
    candNodes.push(start);
    const grid = new Map<string, DungeonRoomNode>([['0,0', start]]);
    const canTakeDoor = (n: DungeonRoomNode): boolean =>
      n.id === 0 ? degree(n) < entranceMaxDoors : degree(n) < 4;
    const countFilledNeighbors = (gx: number, gy: number): number => {
      let count = 0;
      for (const d of ALL_DIRS) {
        if (grid.has(`${gx + DIR_DELTAS[d].dx},${gy + DIR_DELTAS[d].dy}`)) {
          count += 1;
        }
      }
      return count;
    };

    // Guarantee the initial exit from the starting room.
    const firstDir = rng.pick(['north', 'east', 'west'] as const);
    const firstDelta = DIR_DELTAS[firstDir];
    const first = makeNode(firstDelta.dx, firstDelta.dy, 1);
    candNodes.push(first);
    grid.set(`${first.gx},${first.gy}`, first);
    connectNodes(start, firstDir, first);

    // Isaac BFS random-walk expansion: allow entrance branching, skip candidates with >=2
    // existing neighbors (zero 2x2 blobs), and retry until distinct dead-end wings exist.
    let expandQueue: DungeonRoomNode[] = [start, first];
    let emptyRetries = 0;
    let deterministicPass = false;

    while (candNodes.length < totalRooms) {
      if (expandQueue.length === 0) {
        if (deterministicPass) break;
        emptyRetries += 1;
        if (emptyRetries >= 4) {
          deterministicPass = true;
        }
        expandQueue = rng.shuffle(candNodes);
      }

      const parent = expandQueue.shift();
      if (!parent || !canTakeDoor(parent)) continue;

      for (const dir of rng.shuffle(ALL_DIRS)) {
        if (candNodes.length >= totalRooms || !canTakeDoor(parent)) break;
        // Never put a south door behind the starting spawn position.
        if (parent.id === 0 && dir === 'south') continue;

        const delta = DIR_DELTAS[dir];
        const nx = parent.gx + delta.dx;
        const ny = parent.gy + delta.dy;
        if (Math.abs(nx) > 3 || Math.abs(ny) > 2) continue;
        if (parent.id === 0 && nx === 0 && ny === 1) continue;
        if (grid.has(`${nx},${ny}`)) continue;
        if (countFilledNeighbors(nx, ny) >= 2) continue;
        if (!deterministicPass && candNodes.length > 2 && rng.next() < 0.5) continue;

        const node = makeNode(nx, ny, parent.bfsDist + 1);
        candNodes.push(node);
        grid.set(`${node.gx},${node.gy}`, node);
        connectNodes(parent, dir, node);
        expandQueue.push(node);
        emptyRetries = 0;
      }
    }

    const deadCount = candNodes.filter((n) => n.id !== 0 && degree(n) === 1).length;
    if (candNodes.length > nodes.length || (candNodes.length === nodes.length && deadCount > bestDeadEndCount)) {
      nodes = candNodes;
      bestDeadEndCount = deadCount;
    }
    if (candNodes.length === totalRooms && deadCount >= requiredDeadEnds) {
      nodes = candNodes;
      break;
    }
  }

  // Shortest BFS distances from the entrance.
  const distMap = new Map<number, number>([[0, 0]]);
  const queue: number[] = [0];
  while (queue.length > 0) {
    const curId = queue.shift()!;
    const curNode = nodes[curId]!;
    const curDist = distMap.get(curId) ?? 0;
    for (const targetId of Object.values(curNode.doors)) {
      if (targetId === undefined || distMap.has(targetId)) continue;
      distMap.set(targetId, curDist + 1);
      queue.push(targetId);
    }
  }
  for (const node of nodes) {
    node.bfsDist = distMap.get(node.id) ?? node.bfsDist;
  }

  const byDistDesc = (a: DungeonRoomNode, b: DungeonRoomNode): number =>
    a.bfsDist !== b.bfsDist ? b.bfsDist - a.bfsDist : b.id - a.id;
  const deadEnds = nodes.filter((n) => n.id !== 0 && degree(n) === 1).sort(byDistDesc);
  const nonDeadEnds = nodes.filter((n) => n.id !== 0 && degree(n) !== 1).sort(byDistDesc);
  const bossNode = deadEnds[0] ?? nonDeadEnds[0] ?? nodes[nodes.length - 1]!;
  const specialPool = [...deadEnds.filter((n) => n.id !== bossNode.id), ...nonDeadEnds.filter((n) => n.id !== bossNode.id)];
  const eliteNode = nodes.length >= 5 ? specialPool[0] : undefined;
  const gauntletNode = nodes.length >= 6 ? specialPool[1] : undefined;
  const bossRoomId = bossNode.id;
  const extra = scaling.extraEnemies;
  const roster = getFloorRoster(f, utcDate);
  const sig = roster[0]!;
  const second = roster[1] ?? sig;
  const centerSpawnY = Math.round(ARENA_H * 0.3);
  const forceChest = extraCrates > 0;
  // Never spawn slidey conveyor currents on Floor 1.
  const floorHazard: HazardType =
    f === 1 && dailyHazard === 'currents'
      ? sizeRng.next() < 0.5
        ? 'spikes'
        : 'barrels'
      : dailyHazard;

  // Floor 1 deals a daily-shuffled deck of varied layouts without repeating back-to-back.
  const floorOneDeck = createDailyStream(utcDate, 'floor-1-layouts').shuffle(FLOOR_ONE_LAYOUTS);
  let floorOneSlot = 0;
  for (const node of nodes) {
    const roomRng = createDailyStream(utcDate, `floor-${f}-room-${node.roomIndex}`);
    const layoutRng = createDailyStream(utcDate, `floor-${f}-layout-${node.roomIndex}`);
    const propRng = createDailyStream(utcDate, `floor-${f}-prop-${node.roomIndex}`);
    const role = node.id === 0 ? 'entrance' : node.id === bossRoomId ? 'boss' : 'room';
    const layout = pickLayout(layoutRng, role, f, role === 'room' ? floorOneSlot++ : 0, floorOneDeck);
    const obstacles = buildObstacles(layoutRng, layout, node.roomIndex);
    const occupiedCells = new Set(
      obstacles.map((o) => `${Math.round(o.x / CELL_SIZE) - 1},${Math.round(o.y / CELL_SIZE) - 1}`),
    );
    const wave = (archetypes: EnemyArchetype[]): WaveSpawn[] => makeWave(roomRng, archetypes, obstacles);
    const pick = (): EnemyArchetype => roomRng.pick(roster);
    if (node.id === 0) {
      node.blueprint = {
        roomIndex: node.roomIndex,
        roomType: 'warmup',
        waves:
          f === 1
            ? [wave([sig, sig]), wave([second, sig])]
            : [wave(withExtras(roomRng, [sig, second, pick()], f, extra, utcDate))],
        hazards: [],
        breakables: [],
        obstacles,
        decorProps: [],
        layout,
        rewardType: 'coin_cache',
        hpScale: scaling.hpScale,
        hasHazard: false,
      };
    } else if (node.id === bossRoomId) {
      const bossSpec = getFloorBossSpec(f, utcDate);
      const escorts: EnemyArchetype[] =
        f >= 3 ? withExtras(roomRng, [], f, Math.min(2, Math.floor((f - 1) / 2)), utcDate) : [];
      node.blueprint = {
        roomIndex: node.roomIndex,
        roomType: 'boss',
        waves: [
          [
            {
              archetype: 'boss',
              x: ARENA_W / 2,
              y: centerSpawnY,
              bossBase: bossSpec.bossBase,
              bossVariant: bossSpec.bossVariant,
            },
            ...wave(escorts),
          ],
        ],
        hazards: [],
        breakables: buildBossPillars(node.roomIndex, occupiedCells),
        obstacles,
        decorProps: [],
        layout,
        rewardType: 'boss_chest_and_portals',
        hpScale: scaling.bossHpScale,
        hasHazard: false,
      };
    } else if (gauntletNode && node.id === gauntletNode.id) {
      const waves = [
        wave(withExtras(roomRng, [sig, pick(), pick()], f, extra, utcDate)),
        wave(withExtras(roomRng, [second, pick(), pick(), sig], f, extra, utcDate)),
      ];
      node.blueprint = {
        roomIndex: node.roomIndex,
        roomType: 'gauntlet',
        waves,
        hazards: buildHazards(roomRng, floorHazard, node.roomIndex, occupiedCells, waves[0]),
        breakables: [],
        obstacles,
        decorProps: [],
        layout,
        rewardType: 'fountain_and_relics',
        hpScale: scaling.hpScale * 1.1,
        hasHazard: true,
      };
    } else if (eliteNode && node.id === eliteNode.id) {
      node.blueprint = {
        roomIndex: node.roomIndex,
        roomType: 'elite',
        waves: [
          [
            { archetype: 'elite_charger', x: ARENA_W / 2, y: centerSpawnY },
            ...wave(withExtras(roomRng, [sig, pick()], f, extra, utcDate)),
          ],
        ],
        hazards: [],
        breakables: [],
        obstacles,
        decorProps: [],
        layout,
        rewardType: 'synergy_relics',
        hpScale: scaling.hpScale * 1.08,
        hasHazard: false,
      };
    } else {
      const rewardType: RoomRewardType = roomRng.next() < 0.55 ? 'relics' : 'coin_cache';
      const waveA = withExtras(roomRng, [sig, pick(), pick()], f, extra, utcDate);
      const waveB = withExtras(roomRng, [second, pick(), sig], f, extra, utcDate);
      const waves =
        node.bfsDist <= 1 && f === 1
          ? [wave(waveA)]
          : [wave(waveA), wave(waveB)];
      node.blueprint = {
        roomIndex: node.roomIndex,
        roomType: 'escalation',
        waves,
        hazards: buildHazards(roomRng, floorHazard, node.roomIndex, occupiedCells, waves[0]),
        breakables: [],
        obstacles,
        decorProps: [],
        layout,
        rewardType,
        hpScale: scaling.hpScale * (1 + 0.04 * node.bfsDist),
        hasHazard: true,
      };
    }

    if (role !== 'boss') {
      // Exactly one crate, chest or disguised Mimic per room, near the middle.
      const prop = buildRoomProp(propRng, node.roomIndex, occupiedCells, obstacles, {
        forceChest,
        allowMimic: role === 'room',
      });
      node.blueprint.breakables = prop.breakables;
      if (prop.mimic) {
        const firstWave = node.blueprint.waves[0];
        if (firstWave) firstWave.push(prop.mimic);
        else node.blueprint.waves.push([prop.mimic]);
      }
    }
    // Crates/pillars never sit inside a block.
    node.blueprint.breakables = node.blueprint.breakables.filter(
      (b) => !circleHitsObstacle(b.x, b.y, b.radius, obstacles),
    );
    const decorRng = createDailyStream(utcDate, `decor-props-${f}-${node.id}-${node.roomIndex}`);
    node.blueprint.decorProps = buildDecorProps(
      decorRng,
      node.roomIndex,
      node.blueprint.roomType,
      node.blueprint,
    );
  }

  return {
    utcDate,
    floor: f,
    totalRooms: nodes.length,
    startRoomId: 0,
    bossRoomId,
    rooms: nodes,
  };
}
