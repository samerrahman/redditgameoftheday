import { pickDailyRotation } from '../../shared/rng.ts';
import type { EnemyArchetype, HazardType, RelicId, RoomType } from '../../shared/types.ts';

export const GAME_META = {
  title: 'DUNGEONLE',
  tagline: 'Daily dungeon crawl. One seed. Everyone fights the same floor.',
  coinName: 'Coins',
  coinShort: 'coins',
  subredditName: 'r/dungeonle',
} as const;

export type DungeonTheme = {
  id: string;
  name: string;
  subtitle: string;
  floorBg: string;
  floorTileAlt: string;
  floorGrid: string;
  wallFill: string;
  wallStroke: string;
  playerFill: string;
  playerAccent: string;
  playerOutline: string;
  telegraphFill: string;
  telegraphStroke: string;
  projectileFill: string;
  projectileCore: string;
  coinFill: string;
  hazardAccent: string;
  textPrimary: string;
  textMuted: string;
  floorTint: number;
  wallTint: number;
  ambientBg: number;
  torchGlowColor: number;
  shaderAmbient: [number, number, number];
  shaderVignette: [number, number, number];
};

export const DUNGEON_THEMES: readonly DungeonTheme[] = [
  {
    id: 'archives',
    name: 'The Archives',
    subtitle: 'Obsidian vault of forgotten threads',
    floorBg: '#120d1c',
    floorTileAlt: '#1b1428',
    floorGrid: '#271e38',
    wallFill: '#0b0812',
    wallStroke: '#3c2e54',
    playerFill: '#38bdf8',
    playerAccent: '#fb923c',
    playerOutline: '#1c1221',
    telegraphFill: 'rgba(232, 64, 58, 0.28)',
    telegraphStroke: '#ef4444',
    projectileFill: '#fb923c',
    projectileCore: '#fef08a',
    coinFill: '#f5c234',
    hazardAccent: '#f43f5e',
    textPrimary: '#fff7e8',
    textMuted: '#c4b8d6',
    floorTint: 0xcbb0ff,
    wallTint: 0xd9c6ff,
    ambientBg: 0x100b18,
    torchGlowColor: 0xfb923c,
    shaderAmbient: [0.98, 0.9, 1.08],
    shaderVignette: [0.24, 0.06, 0.4],
  },
  {
    id: 'deep_thread',
    name: 'The Deep Thread',
    subtitle: 'Indigo cavern of buried replies',
    floorBg: '#111022',
    floorTileAlt: '#191730',
    floorGrid: '#282448',
    wallFill: '#0a0915',
    wallStroke: '#41396c',
    playerFill: '#22d3ee',
    playerAccent: '#fb923c',
    playerOutline: '#1c1221',
    telegraphFill: 'rgba(244, 63, 94, 0.28)',
    telegraphStroke: '#fb7185',
    projectileFill: '#fb7185',
    projectileCore: '#fff1f2',
    coinFill: '#facc15',
    hazardAccent: '#e879f9',
    textPrimary: '#f8fafc',
    textMuted: '#a5b4fc',
    floorTint: 0xa3c8ff,
    wallTint: 0xbcd6ff,
    ambientBg: 0x0e0d1d,
    torchGlowColor: 0x38bdf8,
    shaderAmbient: [0.88, 0.96, 1.12],
    shaderVignette: [0.04, 0.12, 0.38],
  },
  {
    id: 'verdant_vault',
    name: 'The Verdant Vault',
    subtitle: 'Moss-grown chambers of ancient relics',
    floorBg: '#0f1a18',
    floorTileAlt: '#162421',
    floorGrid: '#223833',
    wallFill: '#09110f',
    wallStroke: '#315249',
    playerFill: '#60a5fa',
    playerAccent: '#f5c234',
    playerOutline: '#1c1221',
    telegraphFill: 'rgba(232, 64, 58, 0.28)',
    telegraphStroke: '#f87171',
    projectileFill: '#fb923c',
    projectileCore: '#fef9c3',
    coinFill: '#f5c234',
    hazardAccent: '#f59e0b',
    textPrimary: '#f1f5f9',
    textMuted: '#9ec4b8',
    floorTint: 0xa0f2c4,
    wallTint: 0xbaf6d3,
    ambientBg: 0x0e1815,
    torchGlowColor: 0xfbbf24,
    shaderAmbient: [0.88, 1.06, 0.96],
    shaderVignette: [0.02, 0.24, 0.17],
  },
  {
    id: 'front_page',
    name: 'The Basalt Forge',
    subtitle: 'Basalt forge of rising heat',
    floorBg: '#191016',
    floorTileAlt: '#24161e',
    floorGrid: '#38222d',
    wallFill: '#100a0e',
    wallStroke: '#573642',
    playerFill: '#34d399',
    playerAccent: '#fb923c',
    playerOutline: '#1c1221',
    telegraphFill: 'rgba(248, 113, 113, 0.28)',
    telegraphStroke: '#ef4444',
    projectileFill: '#f43f5e',
    projectileCore: '#fef08a',
    coinFill: '#f5c234',
    hazardAccent: '#fb7185',
    textPrimary: '#fff7e8',
    textMuted: '#d6c4cc',
    floorTint: 0xffb592,
    wallTint: 0xffc9ab,
    ambientBg: 0x180e13,
    torchGlowColor: 0xf97316,
    shaderAmbient: [1.08, 0.88, 0.84],
    shaderVignette: [0.36, 0.06, 0.1],
  },
  {
    id: 'mod_queue',
    name: 'The Mod Queue',
    subtitle: 'Steel bastion of locked gates',
    floorBg: '#131620',
    floorTileAlt: '#1b202d',
    floorGrid: '#283042',
    wallFill: '#0b0d14',
    wallStroke: '#3f4961',
    playerFill: '#38bdf8',
    playerAccent: '#f43f5e',
    playerOutline: '#1c1221',
    telegraphFill: 'rgba(232, 64, 58, 0.28)',
    telegraphStroke: '#ef4444',
    projectileFill: '#fb923c',
    projectileCore: '#ffffff',
    coinFill: '#f5c234',
    hazardAccent: '#38bdf8',
    textPrimary: '#f8fafc',
    textMuted: '#a6b2c8',
    floorTint: 0x93e4ff,
    wallTint: 0xb3edff,
    ambientBg: 0x111520,
    torchGlowColor: 0xfbbf24,
    shaderAmbient: [0.9, 1.02, 1.1],
    shaderVignette: [0.04, 0.2, 0.32],
  },
];

export function getDailyTheme(utcDate: string): DungeonTheme {
  return pickDailyRotation(utcDate, 'theme', DUNGEON_THEMES);
}

export function hexNum(cssHex: string): number {
  const clean = cssHex.startsWith('#') ? cssHex.slice(1) : cssHex;
  const parsed = Number.parseInt(clean, 16);
  return Number.isNaN(parsed) ? 0xffffff : parsed;
}

export const RELIC_SPRITE_FRAMES: Record<RelicId, string> = {
  whetstone: 'relic_whetstone',
  vitality: 'relic_vitality',
  ember_wake: 'relic_ember_wake',
  arc_conduit: 'relic_arc_conduit',
  decoy_mine: 'relic_decoy_mine',
  rift_cleave: 'relic_rift_cleave',
  vortex_slam: 'relic_vortex_slam',
  mirror_guard: 'relic_mirror_guard',
  reaper_siphon: 'relic_reaper_siphon',
  volt_nova: 'relic_volt_nova',
  shatter_quake: 'relic_shatter_quake',
  phantom_echo: 'relic_phantom_echo',
  golden_cleave: 'relic_golden_cleave',
  concussion: 'relic_concussion',
};

export const ENTITY_LABELS = {
  enemies: {
    chaser: 'Slime',
    shooter: 'Hex Mage',
    charger: 'Cyclops',
    elite_charger: 'Armored Warden',
    boss: 'Crimson King',
    shade: 'Crypt Shade',
    yeti: 'Frost Yeti',
    bomber: 'Alley Sapper',
    mortar_tank: 'Iron Tank',
    stampede: 'Stampede Bull',
    myconid: 'Spore Myconid',
    imp: 'Ember Imp',
    archer: 'Bone Archer',
  } satisfies Record<EnemyArchetype, string>,
  rooms: {
    warmup: 'Floor Entrance',
    escalation: 'Escalation Arena',
    elite: 'Elite Vault',
    gauntlet: 'Gauntlet Chamber',
    boss: 'Boss Sanctum',
    endless: 'Endless Overtime',
  } satisfies Record<RoomType, string>,
  hazards: {
    spikes: 'Spike Plates',
    barrels: 'Volatile Barrels',
    currents: 'Floor Currents',
  } satisfies Record<HazardType, string>,
} as const;
