// The dungeon atlas uses 16x16 cells in a 28-column grid (2px margin, 18px stride) plus named frames.
const ATLAS_URL = './assets/dungeon/dungeon_atlas.png';
const ATLAS_W = 512;
const ATLAS_H = 236;
const ATLAS_COLS = 28;
const CELL_PX = 16;

type AtlasPoint = {
  x: number;
  y: number;
};

const NAMED_FRAMES: Readonly<Record<string, AtlasPoint>> = {
  barrel_tnt: { x: 20, y: 210 },
};

function resolveFrameOrigin(frame: string): AtlasPoint {
  const named = NAMED_FRAMES[frame];
  if (named) return named;
  if (frame.startsWith('tile_')) {
    const idx = Number.parseInt(frame.slice(5), 10);
    if (Number.isFinite(idx) && idx >= 0) {
      return {
        x: 2 + (idx % ATLAS_COLS) * 18,
        y: 2 + Math.floor(idx / ATLAS_COLS) * 18,
      };
    }
  }
  return { x: 2, y: 2 };
}

const RELICS_ATLAS_URL = './assets/dungeon/relics_atlas.png';
const RELICS_ATLAS_W = 128;
const RELICS_ATLAS_H = 38;
const RELICS_COLS = 7;

const RELIC_ORDER: readonly string[] = [
  'relic_whetstone',
  'relic_vitality',
  'relic_ember_wake',
  'relic_arc_conduit',
  'relic_decoy_mine',
  'relic_rift_cleave',
  'relic_vortex_slam',
  'relic_mirror_guard',
  'relic_reaper_siphon',
  'relic_volt_nova',
  'relic_shatter_quake',
  'relic_phantom_echo',
  'relic_golden_cleave',
  'relic_concussion',
];

function createSheetIcon(
  url: string,
  atlasW: number,
  atlasH: number,
  x: number,
  y: number,
  scale = 1,
  className = 'atlas-icon',
): HTMLElement {
  const el = document.createElement('span');
  el.className = className;
  el.setAttribute('aria-hidden', 'true');
  el.style.inlineSize = `${CELL_PX * scale}px`;
  el.style.blockSize = `${CELL_PX * scale}px`;
  el.style.backgroundImage = `url(${url})`;
  el.style.backgroundSize = `${atlasW * scale}px ${atlasH * scale}px`;
  el.style.backgroundPosition = `-${x * scale}px -${y * scale}px`;
  return el;
}

/**
 * Create a crisp pixel-art sprite element backed by the dungeon sprite atlas.
 */
export function createAtlasIcon(frame: string, scale = 1, className = 'atlas-icon'): HTMLElement {
  const { x, y } = resolveFrameOrigin(frame);
  return createSheetIcon(ATLAS_URL, ATLAS_W, ATLAS_H, x, y, scale, className);
}

/**
 * Create a crisp bespoke 16x16 pixel-art relic icon backed by relics_atlas.png.
 */
export function createRelicIcon(frame: string, scale = 1, className = 'atlas-icon'): HTMLElement {
  const idx = Math.max(0, RELIC_ORDER.indexOf(frame));
  const x = 2 + (idx % RELICS_COLS) * 18;
  const y = 2 + Math.floor(idx / RELICS_COLS) * 18;
  return createSheetIcon(RELICS_ATLAS_URL, RELICS_ATLAS_W, RELICS_ATLAS_H, x, y, scale, className);
}
