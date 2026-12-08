import * as Phaser from 'phaser';
import {
  ARENA_H,
  ARENA_W,
  FIXED_DT,
  MAX_FRAME_DT,
  PLAY_MAX_X,
  PLAY_MAX_Y,
  PLAY_MIN_X,
  PLAY_MIN_Y,
  WALL_THICKNESS,
} from '../../shared/game/constants.ts';
import type { EnemyEntity } from '../../shared/game/enemies.ts';
import { CELL_SIZE, isNearDoorwayCell, oppositeDirection } from '../../shared/game/rooms.ts';
import { isSpikeActive, type GameSimulation, type GameState } from '../../shared/game/simulation.ts';
import { createDailyStream, type SeededRng } from '../../shared/rng.ts';
import {
  BIOME_SHEETS,
  getFloorBiome,
  THEME_ATLASES,
  type BiomeFrame,
  type FloorBiome,
  type ThemeKey,
} from '../config/biomes.ts';
import { COSMETIC_IDS, COSMETICS, isCosmeticId } from '../../shared/shop.ts';
import { getWeapon } from '../../shared/weapons.ts';
import {
  computeEnemyPose,
  drawStar,
  ENEMY_COLORS,
  type EnemyFxState,
  FxParticles,
  GOLD_PALETTE,
  HIT_REACT_TIME,
  WEAPON_PALETTES,
  type WeaponPalette,
} from './juice.ts';

/** Monster roles drawn in each theme atlas. */
const THEME_MONSTER_ROLES = ['chaser', 'shooter', 'charger', 'elite', 'boss'] as const;

/** Which themed sprite each monster type wears (behaviour is unchanged). */
const THEME_ROLE_FOR: Record<EnemyArchetype, (typeof THEME_MONSTER_ROLES)[number]> = {
  chaser: 'chaser',
  shade: 'chaser',
  myconid: 'chaser',
  shooter: 'shooter',
  yeti: 'shooter',
  mortar_tank: 'shooter',
  archer: 'shooter',
  charger: 'charger',
  stampede: 'charger',
  bomber: 'charger',
  imp: 'charger',
  elite_charger: 'elite',
  boss: 'boss',
};

/** Worlds whose core monster cast keeps Lea's themed monster atlas sprites. */
const THEMED_MOB_WORLDS = new Set<ThemeKey>(['neon', 'reef', 'haunted']);
const CORE_THEMED_ROLES = new Set<EnemyArchetype>([
  'chaser',
  'shooter',
  'charger',
  'elite_charger',
]);

const MONSTER_SKIN_RATES = {
  slime: { idle: 6, run: 10, attack: 12 },
  mage: { idle: 5, run: 8, attack: 10 },
  brute: { idle: 5, run: 8, attack: 12 },
  warden: { idle: 5, run: 8, attack: 12 },
  shade: { idle: 6, run: 9, attack: 12 },
  yeti: { idle: 5, run: 8, attack: 11 },
  sapper: { idle: 6, run: 10, attack: 12 },
  tank: { idle: 6, run: 9, attack: 12 },
  bull: { idle: 6, run: 10, attack: 12 },
  boss: { idle: 6, run: 9, attack: 12 },
  archer: { idle: 5, run: 9, attack: 12 },
  imp: { idle: 7, run: 11, attack: 12 },
  mimic: { idle: 6, run: 9, attack: 12 },
  golem: { idle: 5, run: 7, attack: 11 },
  myconid: { idle: 6, run: 9, attack: 12 },
} as const;

type MonsterSkin = keyof typeof MONSTER_SKIN_RATES;

/** Worlds with biome-themed versions of every monster in monsters_themed_atlas. */
const THEMED_VARIANT_WORLDS = new Set<ThemeKey>(['candy', 'neon', 'space', 'reef', 'haunted', 'sky']);

/** Thrown/fired sprites from fx_atlas: [frame prefix, frame count, fps, points along travel]. */
const FX_ANIMS: ReadonlyArray<readonly [string, number, number]> = [
  ['spore_pod', 2, 6],
  ['spore_cloud', 4, 6],
  ['bomb', 2, 8],
  ['shell', 2, 10],
  ['arcane_bolt', 2, 12],
  ['snowball', 2, 8],
  ['shadow_orb', 2, 8],
  ['laser', 2, 14],
  ['bubble', 2, 5],
  ['wisp', 2, 8],
  ['candy_drop', 2, 8],
  ['feather', 2, 10],
  ['rock', 2, 8],
];
const DIRECTIONAL_FX = new Set(['arrow', 'ember_dart', 'arcane_bolt', 'laser', 'feather', 'shell']);
const SHOOTER_SKINS: readonly MonsterSkin[] = ['mage'];
const CHARGER_SKINS: readonly MonsterSkin[] = ['brute', 'golem'];

import type { AccessoryId, CosmeticId, DoorDirection, EnemyArchetype } from '../../shared/types.ts';
import { hexNum, RELIC_SPRITE_FRAMES, type DungeonTheme } from '../config/theme.ts';
import type { InputController } from '../game/input.ts';

const PIXEL_SCALE = 3;

function snapPx(value: number): number {
  return Math.round(value / PIXEL_SCALE) * PIXEL_SCALE;
}

function drawPixelShadow(
  g: Phaser.GameObjects.Graphics,
  cx: number,
  cy: number,
  halfW: number,
  halfH: number,
  alpha = 0.36,
): void {
  const x = snapPx(cx);
  const y = snapPx(cy);
  const hw = Math.max(PIXEL_SCALE * 2, snapPx(halfW));
  const hh = Math.max(PIXEL_SCALE, snapPx(halfH));
  const inset = hw > PIXEL_SCALE * 3 ? PIXEL_SCALE : 0;
  g.fillStyle(0x14131a, alpha);
  g.fillRect(x - hw + inset, y - hh, (hw - inset) * 2, hh * 2);
  if (inset > 0) {
    g.fillRect(x - hw, y - hh + PIXEL_SCALE, hw * 2, Math.max(PIXEL_SCALE, hh * 2 - PIXEL_SCALE * 2));
  }
}

function drawPixelBrackets(
  g: Phaser.GameObjects.Graphics,
  cx: number,
  cy: number,
  halfExtent: number,
  armLen: number,
  color: number,
  alpha: number,
  px = PIXEL_SCALE,
): void {
  const sx = snapPx(cx);
  const sy = snapPx(cy);
  const r = Math.max(px * 2, snapPx(halfExtent));
  const arm = Math.max(px * 2, snapPx(armLen));
  g.fillStyle(color, alpha);
  g.fillRect(sx - r, sy - r, arm, px);
  g.fillRect(sx - r, sy - r, px, arm);
  g.fillRect(sx + r - arm, sy - r, arm, px);
  g.fillRect(sx + r - px, sy - r, px, arm);
  g.fillRect(sx - r, sy + r - px, arm, px);
  g.fillRect(sx - r, sy + r - arm, px, arm);
  g.fillRect(sx + r - arm, sy + r - px, arm, px);
  g.fillRect(sx + r - px, sy + r - arm, px, arm);
}

function getHeroAsset(costume: CosmeticId): { texture: 'dungeon' | 'cosmetics'; prefix: string } {
  if (isCosmeticId(costume) && COSMETICS[costume].slot === 'costume') {
    return { texture: 'cosmetics', prefix: costume };
  }
  return { texture: 'dungeon', prefix: 'hero' };
}

function getAccessoryId(cosmetic: CosmeticId): AccessoryId | null {
  if (!isCosmeticId(cosmetic)) return null;
  const def = COSMETICS[cosmetic];
  return def.slot === 'accessory' ? def.id : null;
}

function heroFrameBobPx(frameName: string): number {
  if (
    frameName.endsWith('_idle_1') ||
    frameName.endsWith('_run_1') ||
    frameName.endsWith('_dash_0') ||
    frameName.endsWith('_charge_0')
  ) {
    return 1;
  }
  if (
    frameName.endsWith('_run_0') ||
    frameName.endsWith('_run_2') ||
    frameName.endsWith('_dash_1') ||
    frameName.endsWith('_charge_1')
  ) {
    return -1;
  }
  return 0;
}

const Y_DEPTH_BASE = 8;
const Y_DEPTH_SPAN = 6;

/** Continuous 2.5D top-down depth (8.0..14.0) keyed by sprite footprint Y. */
function yDepth(footY: number): number {
  const clamped = Math.max(0, Math.min(ARENA_H + 64, footY));
  return Y_DEPTH_BASE + (clamped / (ARENA_H + 64)) * Y_DEPTH_SPAN;
}

export type SceneBridge = {
  sim: GameSimulation;
  theme: DungeonTheme;
  getInput: () => InputController | null;
  onHudSync: () => void;
  onAudioSync: (state: GameState) => void;
};

type ManagedPedestal = {
  plinth: Phaser.GameObjects.Image;
  item: Phaser.GameObjects.Image;
};

type ManagedPortal = {
  hatch: Phaser.GameObjects.Image;
};

export class DungeonScene extends Phaser.Scene {
  private readonly bridge: SceneBridge;
  private assetsReady = false;
  private builtRoomKey = '';

  private roomContainer: Phaser.GameObjects.Container | null = null;
  private prevRoomContainer: Phaser.GameObjects.Container | null = null;
  private wallCapContainer: Phaser.GameObjects.Container | null = null;
  private prevWallCapContainer: Phaser.GameObjects.Container | null = null;
  private roomPropSprites: Phaser.GameObjects.Image[] = [];
  private doorSprites = new Map<
    DoorDirection,
    {
      left: Phaser.GameObjects.Image;
      right: Phaser.GameObjects.Image;
      openL: string;
      openR: string;
      closedL: string;
      closedR: string;
    }
  >();

  private torchGlowGraphics: Phaser.GameObjects.Graphics | null = null;
  private decalGraphics: Phaser.GameObjects.Graphics | null = null;
  private shadowGraphics: Phaser.GameObjects.Graphics | null = null;
  private telegraphGraphics: Phaser.GameObjects.Graphics | null = null;
  private fxGraphics: Phaser.GameObjects.Graphics | null = null;
  private transitionGraphics: Phaser.GameObjects.Graphics | null = null;

  private viewX = 0;
  private viewY = 0;
  private viewW = ARENA_W;
  private viewH = ARENA_H;
  private baseZoom = 1;
  private transitionGateSlammed = true;
  private transitionEntryDir: DoorDirection | null = null;
  private pendingPortalSwap = false;
  private pendingPortalKey = '';
  private transitionPoppedEnemyIds = new Set<number>();
  private heroTransitionPos: { x: number; y: number; angle: number } | null = null;

  private heroSprite: Phaser.GameObjects.Sprite | null = null;
  private hatSprite: Phaser.GameObjects.Sprite | null = null;
  private weaponSprite: Phaser.GameObjects.Image | null = null;
  private offhandWeaponSprite: Phaser.GameObjects.Image | null = null;
  private fountainTop: Phaser.GameObjects.Sprite | null = null;
  private fountainBottom: Phaser.GameObjects.Image | null = null;

  private readonly enemySprites = new Map<number, Phaser.GameObjects.Sprite>();
  private readonly hazardSprites = new Map<number, Phaser.GameObjects.Image>();
  private readonly breakableSprites = new Map<number, Phaser.GameObjects.Image>();
  private readonly coinSprites = new Map<number, Phaser.GameObjects.Sprite>();
  private readonly gemSprites = new Map<number, Phaser.GameObjects.Sprite>();
  private readonly heartSprites = new Map<number, Phaser.GameObjects.Sprite>();
  private readonly projectileSprites = new Map<number, Phaser.GameObjects.Sprite>();
  private readonly sporeCloudSprites = new Map<number, Phaser.GameObjects.Sprite[]>();
  private readonly lobSprites = new Map<number, Phaser.GameObjects.Sprite>();
  private readonly pedestalSprites = new Map<number, ManagedPedestal>();
  private readonly portalSprites = new Map<string, ManagedPortal>();

  private ambientMotes: Array<{
    x: number;
    y: number;
    vx: number;
    vy: number;
    phase: number;
  }> = [];

  private firePool: Phaser.GameObjects.Sprite[] = [];
  private blastPool: Phaser.GameObjects.Image[] = [];
  private afterimagePool: Phaser.GameObjects.Image[] = [];
  private boomPool: Phaser.GameObjects.Sprite[] = [];
  private boomCursor = 0;

  private prevEnemies = new Map<number, { x: number; y: number; archetype: EnemyArchetype }>();
  private prevSwingCount = 0;
  private readonly fxParticles = new FxParticles();
  private readonly enemyFx = new Map<number, EnemyFxState>();
  private fxClock = 0;
  private frameDt = 0;
  private prevAttackCooldown = 0;
  private readyFlashTimer = 0;
  private heroStepDustTimer = 0;

  private fountainLabel: Phaser.GameObjects.Text | null = null;
  private tooltipText: Phaser.GameObjects.Text | null = null;
  private onboardingText: Phaser.GameObjects.Text | null = null;
  private labelPool: Phaser.GameObjects.Text[] = [];
  private poolCursor = 0;

  private accumulator = 0;
  private lastShakeLevel = 0;
  private visualFpsCap: number | null = null;
  private visualRenderAccum = 0;
  private pixelSnapMode = true;

  constructor(bridge: SceneBridge) {
    super('DungeonScene');
    this.bridge = bridge;
  }

  public setVisualFpsCap(fps: number | null): void {
    this.visualFpsCap = fps && fps > 0 ? fps : null;
    this.visualRenderAccum = 0;
  }

  public setPixelSnapMode(enabled: boolean): void {
    this.pixelSnapMode = enabled;
  }

  private posPx(value: number): number {
    return this.pixelSnapMode ? snapPx(value) : value;
  }

  private rotStep(angle: number): number {
    return this.pixelSnapMode ? Math.round(angle / (Math.PI / 8)) * (Math.PI / 8) : angle;
  }

  public preload(): void {
    this.load.atlas(
      'dungeon',
      './assets/dungeon/dungeon_atlas.png',
      './assets/dungeon/dungeon_atlas.json',
    );
    this.load.atlas(
      'monsters',
      './assets/dungeon/monsters_atlas.png',
      './assets/dungeon/monsters_atlas.json',
    );
    this.load.atlas(
      'bosses',
      './assets/dungeon/bosses_atlas.png',
      './assets/dungeon/bosses_atlas.json',
    );
    this.load.atlas(
      'bosses_themed',
      './assets/dungeon/bosses_themed_atlas.png',
      './assets/dungeon/bosses_themed_atlas.json',
    );
    this.load.atlas(
      'monsters_themed',
      './assets/dungeon/monsters_themed_atlas.png',
      './assets/dungeon/monsters_themed_atlas.json',
    );
    this.load.atlas('fx', './assets/dungeon/fx_atlas.png', './assets/dungeon/fx_atlas.json');
    this.load.atlas('doors', './assets/dungeon/doors_atlas.png', './assets/dungeon/doors_atlas.json');
    this.load.atlas(
      'relics',
      './assets/dungeon/relics_atlas.png',
      './assets/dungeon/relics_atlas.json',
    );
    this.load.atlas(
      'cosmetics',
      './assets/dungeon/cosmetics_atlas.png',
      './assets/dungeon/cosmetics_atlas.json',
    );
    for (const sheet of BIOME_SHEETS) {
      if (THEME_ATLASES.some((t) => t.key === sheet.key)) continue;
      this.load.spritesheet(sheet.key, sheet.url, { frameWidth: 16, frameHeight: 16 });
    }
    for (const theme of THEME_ATLASES) {
      this.load.atlas(theme.key, theme.png, theme.json);
    }
  }

  public create(): void {
    this.cameras.main.setBackgroundColor(this.bridge.theme.ambientBg);
    this.registerAnimations();

    this.torchGlowGraphics = this.add.graphics().setDepth(2);
    this.shadowGraphics = this.add.graphics().setDepth(4);
    this.telegraphGraphics = this.add.graphics().setDepth(6);
    this.fxGraphics = this.add.graphics().setDepth(16);
    this.transitionGraphics = this.add.graphics().setDepth(30);

    const moteRng = createDailyStream(this.bridge.sim.state.utcDate, 'ambient-motes');
    this.ambientMotes = Array.from({ length: 10 }, () => ({
      x: PLAY_MIN_X + 16 + moteRng.next() * (PLAY_MAX_X - PLAY_MIN_X - 32),
      y: PLAY_MIN_Y + 16 + moteRng.next() * (PLAY_MAX_Y - PLAY_MIN_Y - 32),
      vx: (moteRng.next() - 0.5) * 14,
      vy: -(6 + moteRng.next() * 14),
      phase: moteRng.next() * Math.PI * 2,
    }));

    this.heroSprite = this.add
      .sprite(ARENA_W / 2, ARENA_H - 90, 'dungeon', 'hero_idle_0')
      .setScale(PIXEL_SCALE)
      .setDepth(12)
      .setVisible(false);
    this.heroSprite.play('hero_idle');

    this.hatSprite = this.add
      .sprite(ARENA_W / 2, ARENA_H - 90, 'cosmetics', 'hat_crown_crest_0')
      .setOrigin(12 / 24, 16 / 28)
      .setScale(PIXEL_SCALE)
      .setDepth(13)
      .setVisible(false);

    this.weaponSprite = this.add
      .image(ARENA_W / 2, ARENA_H - 90, 'dungeon', 'tile_106')
      .setOrigin(0.5, 0.85)
      .setScale(2.75)
      .setDepth(14)
      .setVisible(false);

    this.offhandWeaponSprite = this.add
      .image(ARENA_W / 2, ARENA_H - 90, 'dungeon', 'tile_103')
      .setOrigin(0.5, 0.85)
      .setScale(2.65)
      .setDepth(14)
      .setVisible(false);

    this.fountainTop = this.add
      .sprite(0, 0, 'dungeon', 'fountain_0')
      .setScale(PIXEL_SCALE)
      .setDepth(9)
      .setVisible(false);
    this.fountainBottom = this.add
      .image(0, 0, 'dungeon', 'tile_032')
      .setScale(PIXEL_SCALE)
      .setDepth(8)
      .setVisible(false);

    this.firePool = Array.from({ length: 40 }, () =>
      this.add.sprite(0, 0, 'dungeon', 'fire_0').setScale(PIXEL_SCALE).setDepth(7).setVisible(false),
    );
    this.blastPool = Array.from({ length: 16 }, () =>
      this.add.image(0, 0, 'dungeon', 'barrel_tnt').setScale(PIXEL_SCALE).setDepth(7).setVisible(false),
    );
    this.afterimagePool = Array.from({ length: 16 }, () =>
      this.add
        .image(0, 0, 'dungeon', 'hero_dash_0')
        .setScale(PIXEL_SCALE)
        .setDepth(11)
        .setVisible(false),
    );
    this.boomPool = Array.from({ length: 16 }, () => {
      const s = this.add.sprite(0, 0, 'dungeon', 'boom_0').setScale(PIXEL_SCALE).setDepth(15).setVisible(false);
      s.on(Phaser.Animations.Events.ANIMATION_COMPLETE, () => {
        s.setVisible(false);
      });
      return s;
    });

    this.fountainLabel = this.add
      .text(0, 0, '+35% HP FOUNTAIN', {
        fontFamily: "'Pixelify Sans', system-ui, sans-serif",
        fontSize: '18px',
        fontStyle: 'bold',
        color: '#86efac',
        stroke: '#1a121b',
        strokeThickness: 5,
        resolution: 2,
      })
      .setOrigin(0.5)
      .setDepth(20)
      .setVisible(false);

    this.tooltipText = this.add
      .text(ARENA_W / 2, 125, '', {
        fontFamily: "'Pixelify Sans', system-ui, sans-serif",
        fontSize: '18px',
        fontStyle: 'bold',
        color: '#fff7e8',
        stroke: '#1a121b',
        strokeThickness: 4,
        align: 'center',
        wordWrap: { width: ARENA_W - 140 },
        resolution: 2,
      })
      .setOrigin(0.5)
      .setDepth(22)
      .setVisible(false);

    this.onboardingText = this.add
      .text(0, 0, 'Move: WASD / Arrows | Attack: Space / Click', {
        fontFamily: "'Pixelify Sans', system-ui, sans-serif",
        fontSize: '18px',
        fontStyle: 'bold',
        color: '#fff7e8',
        stroke: '#1a121b',
        strokeThickness: 4,
        resolution: 2,
      })
      .setOrigin(0.5)
      .setDepth(22)
      .setVisible(false);

    this.labelPool = Array.from({ length: 32 }, () =>
      this.add
        .text(0, 0, '', {
          fontFamily: "'Pixelify Sans', system-ui, sans-serif",
          fontSize: '19px',
          fontStyle: 'bold',
          color: '#fff7e8',
          stroke: '#1a121b',
          strokeThickness: 5,
          resolution: 2,
        })
        .setOrigin(0.5)
        .setDepth(21)
        .setVisible(false),
    );

    this.updateCameraLayout(this.scale.width, this.scale.height);
    this.scale.on('resize', (gameSize: Phaser.Structs.Size) => {
      this.updateCameraLayout(gameSize.width, gameSize.height);
    });

    this.assetsReady = true;
    this.ensureRoomBackdrop(this.bridge.sim.state);
  }

  public screenToArena(clientX: number, clientY: number): { x: number; y: number } {
    const canvas = this.game.canvas;
    const rect = canvas.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0 || this.viewW <= 0 || this.viewH <= 0) {
      return { x: ARENA_W / 2, y: ARENA_H / 2 };
    }
    const sx = ((clientX - rect.left) / rect.width) * this.scale.width;
    const sy = ((clientY - rect.top) / rect.height) * this.scale.height;
    return {
      x: ((sx - this.viewX) / this.viewW) * ARENA_W,
      y: ((sy - this.viewY) / this.viewH) * ARENA_H,
    };
  }

  public override update(_time: number, deltaMs: number): void {
    if (!this.assetsReady) return;

    const dt = Math.min(MAX_FRAME_DT, Math.max(0, deltaMs / 1000));
    const input = this.bridge.getInput();
    const sim = this.bridge.sim;

    if ((sim.state.phase === 'playing' || sim.state.phase === 'dying') && input) {
      this.accumulator += dt;
      while (this.accumulator >= FIXED_DT) {
        sim.step(input.consumeTickInput(), FIXED_DT);
        this.accumulator -= FIXED_DT;
      }
      this.bridge.onHudSync();
    } else {
      this.accumulator = 0;
    }

    if (!this.prefersReducedMotion() && sim.state.shakeIntensity > this.lastShakeLevel + 0.5 && sim.state.shakeIntensity >= 4.5) {
      const norm = Math.min(0.0045, sim.state.shakeIntensity * 0.00048);
      this.cameras.main.shake(65, norm);
    }
    this.lastShakeLevel = sim.state.shakeIntensity;
    this.readyFlashTimer = Math.max(0, this.readyFlashTimer - dt);

    this.bridge.onAudioSync(sim.state);

    const liveVisual = sim.state.phase === 'playing' || sim.state.phase === 'dying';
    if (this.visualFpsCap && liveVisual) {
      this.visualRenderAccum += dt;
      const interval = 1 / this.visualFpsCap;
      if (this.visualRenderAccum < interval) return;
      const renderDt = Math.min(interval * 2, this.visualRenderAccum);
      this.visualRenderAccum %= interval;
      this.renderFrame(sim.state, renderDt);
      return;
    }

    this.visualRenderAccum = 0;
    this.renderFrame(sim.state, dt);
  }

  private registerAnimations(): void {
    const define = (
      key: string,
      frames: Array<string | number>,
      frameRate: number,
      repeat = -1,
      atlasKey:
        | 'dungeon'
        | 'monsters'
        | 'monsters_themed'
        | 'bosses'
        | 'bosses_themed'
        | 'fx'
        | 'cosmetics'
        | 'ski'
        | 'town'
        | 'battle'
        | 'farm'
        | ThemeKey = 'dungeon',
    ) => {
      if (this.anims.exists(key)) return;
      this.anims.create({
        key,
        frames: frames.map((frame) => ({ key: atlasKey, frame })),
        frameRate,
        repeat,
      });
    };

    // Themed-world monsters (Neon City / Coral Reef / Haunted Manor): idle, run and attack loops.
    for (const { key: theme } of THEME_ATLASES) {
      for (const role of THEME_MONSTER_ROLES) {
        const idle = [0, 1, 2, 3].map((i) => `${role}_idle_${i}`);
        define(`${theme}_${role}_idle`, idle, 5, -1, theme);
        define(`${theme}_${role}_run`, idle, 10, -1, theme);
        define(`${theme}_${role}_attack`, [`${role}_attack_0`, `${role}_attack_1`], 8, -1, theme);
      }
    }

    define('hero_idle', ['hero_idle_0', 'hero_idle_1', 'hero_idle_2', 'hero_idle_3'], 5);
    define('hero_run', ['hero_run_0', 'hero_run_1', 'hero_run_2', 'hero_run_3'], 11);
    define('hero_dash', ['hero_dash_0', 'hero_dash_1'], 12);
    define('hero_charge', ['hero_charge_0', 'hero_charge_1'], 8);

    for (const id of COSMETIC_IDS) {
      const def = COSMETICS[id];
      if (def.slot === 'costume') {
        define(`${id}_idle`, [`${id}_idle_0`, `${id}_idle_1`, `${id}_idle_2`, `${id}_idle_3`], 5, -1, 'cosmetics');
        define(`${id}_run`, [`${id}_run_0`, `${id}_run_1`, `${id}_run_2`, `${id}_run_3`], 11, -1, 'cosmetics');
        define(`${id}_dash`, [`${id}_dash_0`, `${id}_dash_1`], 12, -1, 'cosmetics');
        define(`${id}_charge`, [`${id}_charge_0`, `${id}_charge_1`], 8, -1, 'cosmetics');
      } else {
        define(
          `hat_${id}`,
          [`hat_${id}_0`, `hat_${id}_1`, `hat_${id}_2`, `hat_${id}_3`],
          6,
          -1,
          'cosmetics',
        );
      }
    }

    for (const [skin, rates] of Object.entries(MONSTER_SKIN_RATES) as Array<
      [MonsterSkin, (typeof MONSTER_SKIN_RATES)[MonsterSkin]]
    >) {
      define(
        `monster_${skin}_idle`,
        [0, 1, 2, 3].map((i) => `${skin}_idle_${i}`),
        rates.idle,
        -1,
        'monsters',
      );
      define(
        `monster_${skin}_run`,
        [0, 1, 2, 3].map((i) => `${skin}_run_${i}`),
        rates.run,
        -1,
        'monsters',
      );
      define(
        `monster_${skin}_attack`,
        [0, 1, 2, 3].map((i) => `${skin}_attack_${i}`),
        rates.attack,
        -1,
        'monsters',
      );
      if (skin !== 'boss') {
        define(
          `boss_${skin}_idle`,
          [0, 1, 2, 3].map((i) => `boss_${skin}_idle_${i}`),
          rates.idle,
          -1,
          'bosses',
        );
        define(
          `boss_${skin}_run`,
          [0, 1, 2, 3].map((i) => `boss_${skin}_run_${i}`),
          rates.run,
          -1,
          'bosses',
        );
        define(
          `boss_${skin}_attack`,
          [0, 1, 2, 3].map((i) => `boss_${skin}_attack_${i}`),
          rates.attack,
          -1,
          'bosses',
        );
      }
    }

    define('boss_slime_crouch', ['boss_slime_run_0'], 10, 0, 'bosses');
    define('boss_slime_air_up', ['boss_slime_run_1'], 10, 0, 'bosses');
    define('boss_slime_air_down', ['boss_slime_run_2'], 10, 0, 'bosses');
    define('boss_slime_splat', ['boss_slime_run_3'], 10, 0, 'bosses');

    for (const world of THEMED_VARIANT_WORLDS) {
      for (const [skin, rates] of Object.entries(MONSTER_SKIN_RATES) as Array<
        [MonsterSkin, (typeof MONSTER_SKIN_RATES)[MonsterSkin]]
      >) {
        if (skin === 'boss' || skin === 'mimic') continue;
        for (const anim of ['idle', 'run', 'attack'] as const) {
          define(
            `tboss_${world}_${skin}_${anim}`,
            [0, 1, 2, 3].map((i) => `tboss_${world}_${skin}_${anim}_${i}`),
            rates[anim],
            -1,
            'bosses_themed',
          );
        }
      }
      define(`tboss_${world}_slime_crouch`, [`tboss_${world}_slime_run_0`], 10, 0, 'bosses_themed');
      define(`tboss_${world}_slime_air_up`, [`tboss_${world}_slime_run_1`], 10, 0, 'bosses_themed');
      define(`tboss_${world}_slime_air_down`, [`tboss_${world}_slime_run_2`], 10, 0, 'bosses_themed');
      define(`tboss_${world}_slime_splat`, [`tboss_${world}_slime_run_3`], 10, 0, 'bosses_themed');
    }

    define('monster_mimic_wake', [0, 1, 2, 3].map((i) => `mimic_wake_${i}`), 8, 0, 'monsters');
    define('arrow_fly', ['arrow_0', 'arrow_1'], 14, -1, 'monsters');
    define('ember_dart_fly', ['ember_dart_0', 'ember_dart_1'], 14, -1, 'monsters');
    define('spore_puff_drift', ['spore_puff_0', 'spore_puff_1'], 6, -1, 'monsters');

    // Biome-themed versions of every monster (Candy Land, Neon City, Space, Reef, Haunted, Sky).
    for (const world of THEMED_VARIANT_WORLDS) {
      for (const [skin, rates] of Object.entries(MONSTER_SKIN_RATES) as Array<
        [MonsterSkin, (typeof MONSTER_SKIN_RATES)[MonsterSkin]]
      >) {
        for (const anim of ['idle', 'run', 'attack'] as const) {
          define(
            `tmon_${world}_${skin}_${anim}`,
            [0, 1, 2, 3].map((i) => `${world}_${skin}_${anim}_${i}`),
            rates[anim],
            -1,
            'monsters_themed',
          );
        }
      }
    }
    for (const [prefix, count, fps] of FX_ANIMS) {
      define(`fx_${prefix}`, Array.from({ length: count }, (_, i) => `${prefix}_${i}`), fps, -1, 'fx');
    }

    define('coin_spin', ['coin_0', 'coin_1', 'coin_2', 'coin_3'], 10);
    define('gem_spin', ['gem_0', 'gem_1', 'gem_2', 'gem_3'], 8);
    define('heart_pulse', ['heart_0', 'heart_1'], 4);
    define('torch_burn', ['torch_0', 'torch_1', 'torch_2', 'torch_3'], 8);
    define('fire_burn', ['fire_0', 'fire_1', 'fire_2', 'fire_3'], 10);
    define('orb_enemy', ['orb_enemy_0', 'orb_enemy_1', 'orb_enemy_2', 'orb_enemy_3'], 12);
    define('orb_friendly', ['orb_friendly_0', 'orb_friendly_1', 'orb_friendly_2', 'orb_friendly_3'], 12);
    define('boom_pop', ['boom_0', 'boom_1', 'boom_2', 'boom_3'], 15, 0);
    define('fountain_flow', ['fountain_0', 'fountain_1'], 6);
  }

  private updateCameraLayout(width: number, height: number): void {
    const safeW = Math.max(1, width);
    const safeH = Math.max(1, height);
    this.cameras.resize(safeW, safeH);
    const zoom = Math.min(safeW / ARENA_W, safeH / ARENA_H);
    this.baseZoom = zoom;
    this.viewW = Math.max(1, Math.round(ARENA_W * zoom));
    this.viewH = Math.max(1, Math.round(ARENA_H * zoom));
    this.viewX = Math.floor((safeW - this.viewW) / 2);
    this.viewY = Math.floor((safeH - this.viewH) / 2);

    const cam = this.cameras.main;
    cam.setViewport(this.viewX, this.viewY, this.viewW, this.viewH);
    cam.setZoom(zoom);
    cam.centerOn(ARENA_W / 2, ARENA_H / 2);
  }

  private prefersReducedMotion(): boolean {
    return (
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  private buildRoomContainer(
    state: GameState,
    openEntryDir: DoorDirection | null,
  ): { container: Phaser.GameObjects.Container; wallCap: Phaser.GameObjects.Container } {
    this.releaseRoomProps();
    const container = this.add.container(0, 0).setDepth(0);
    const wallCap = this.add.container(0, 0).setDepth(14.8);
    const theme = this.bridge.theme;
    const biome = getFloorBiome(state.floor, state.utcDate);
    const rng = createDailyStream(
      state.utcDate,
      `decor-${state.floor}-${state.currentRoomId}-${state.roomIndex}`,
    );
    const wallTint = biome.floor ? biome.wallTint : theme.wallTint;
    this.cameras.main.setBackgroundColor(biome.floor ? biome.ambientBg : theme.ambientBg);
    const tileSize = CELL_SIZE;
    const half = tileSize / 2;
    const cols = Math.round(ARENA_W / tileSize);
    const rows = Math.round(ARENA_H / tileSize);

    const dirsToBuild = new Set<DoorDirection>(state.doors.map((d) => d.dir));
    if (openEntryDir) {
      dirsToBuild.add(openEntryDir);
    }
    const midC = Math.floor(cols / 2);
    const midR = Math.floor(rows / 2);
    const isDoorCell = (c: number, r: number): boolean => {
      if (r === 0 && (c === midC - 1 || c === midC)) return dirsToBuild.has('north');
      if (r === rows - 1 && (c === midC - 1 || c === midC)) return dirsToBuild.has('south');
      if (c === 0 && (r === midR - 1 || r === midR)) return dirsToBuild.has('west');
      if (c === cols - 1 && (r === midR - 1 || r === midR)) return dirsToBuild.has('east');
      return false;
    };

    this.doorSprites.clear();
    const floorFrames = ['tile_048', 'tile_049', 'tile_050', 'tile_051', 'tile_052', 'tile_053'];

    const floorUnderlay = this.add.graphics();
    floorUnderlay.fillStyle(hexNum(theme.floorBg), 1);
    floorUnderlay.fillRect(0, 0, ARENA_W, ARENA_H);
    container.add(floorUnderlay);

    if (biome.floor) {
      this.buildBiomeFloor(container, biome, rng, cols, rows, tileSize);
    } else {
      for (let r = 1; r < rows - 1; r += 1) {
        for (let c = 1; c < cols - 1; c += 1) {
          const cx = c * tileSize + half;
          const cy = r * tileSize + half;
          const pickAlt = rng.next() < 0.05 ? 'tile_042' : rng.pick(floorFrames);
          const img = this.add
            .image(cx, cy, 'dungeon', pickAlt)
            .setDisplaySize(tileSize + 1, tileSize + 1)
            .setTint(theme.floorTint);
          container.add(img);
        }
      }
    }

    for (let r = 0; r < rows - 1; r += 1) {
      for (let c = 0; c < cols; c += 1) {
        const cx = c * tileSize + half;
        const cy = r * tileSize + half;
        const capSide = r >= 1 && (c === 0 || c === cols - 1) && !isDoorCell(c, r);

        if (biome.walls && (r === 0 || c === 0 || c === cols - 1)) {
          const frame = r === 0 ? rng.pick(biome.walls.top) : rng.pick(biome.walls.side);
          const img = this.add
            .image(cx, cy, biome.walls.sheet, frame)
            .setDisplaySize(tileSize + 0.5, tileSize + 0.5)
            .setFlipX(c === cols - 1 && r !== 0);
          (capSide ? wallCap : container).add(img);
        } else if (r === 0) {
          const wallFrame =
            c === 0
              ? 'tile_001'
              : c === cols - 1
                ? 'tile_003'
                : c === 3 || c === 8
                  ? 'tile_029'
                  : c === 2 || c === 9
                    ? 'tile_028'
                    : 'tile_014';
          const img = this.add
            .image(cx, cy, 'dungeon', wallFrame)
            .setDisplaySize(tileSize + 0.5, tileSize + 0.5)
            .setTint(wallTint);
          container.add(img);
        } else if (c === 0 || c === cols - 1) {
          const sideFrame = c === 0 ? 'tile_057' : 'tile_059';
          const img = this.add
            .image(cx, cy, 'dungeon', sideFrame)
            .setDisplaySize(tileSize + 0.5, tileSize + 0.5)
            .setTint(wallTint);
          (capSide ? wallCap : container).add(img);
        }
      }
    }

    const botY = ARENA_H - half;
    for (let c = 0; c < cols; c += 1) {
      const cx = c * tileSize + half;
      const targetLayer = isDoorCell(c, rows - 1) ? container : wallCap;
      if (biome.walls) {
        const img = this.add
          .image(cx, botY, biome.walls.sheet, rng.pick(biome.walls.top))
          .setDisplaySize(tileSize + 0.5, tileSize);
        targetLayer.add(img);
        continue;
      }
      const botFrame = c === 0 ? 'tile_025' : c === cols - 1 ? 'tile_027' : 'tile_026';
      const img = this.add
        .image(cx, botY, 'dungeon', botFrame)
        .setDisplaySize(tileSize + 0.5, tileSize)
        .setTint(wallTint);
      targetLayer.add(img);
    }

    // Subtle inner wall shadow framing the playable floor
    const borderShadow = this.add.graphics();
    borderShadow.fillStyle(0x000000, 0.28);
    borderShadow.fillRect(PLAY_MIN_X, PLAY_MIN_Y, PLAY_MAX_X - PLAY_MIN_X, 12);
    borderShadow.fillStyle(0x000000, 0.16);
    borderShadow.fillRect(PLAY_MIN_X, PLAY_MIN_Y, 8, PLAY_MAX_Y - PLAY_MIN_Y);
    borderShadow.fillRect(PLAY_MAX_X - 8, PLAY_MIN_Y, 8, PLAY_MAX_Y - PLAY_MIN_Y);
    container.add(borderShadow);

    // Embedded floor decal layer inside container so splatters scroll with old rooms
    const decalG = this.add.graphics();
    container.add(decalG);
    this.decalGraphics = decalG;

    // Cardinal doorway arches for this room's exits + entry door during transition
    const doorsAlreadyOpen = state.roomState === 'door_open' || state.roomState === 'boss_choice';

    const doorSpec = this.getDoorSpec(biome.monsters);
    for (const dir of dirsToBuild) {
      const open = dir === openEntryDir || doorsAlreadyOpen;
      const fLeft = open ? doorSpec.openL : doorSpec.closedL;
      const fRight = open ? doorSpec.openR : doorSpec.closedR;

      let left: Phaser.GameObjects.Image;
      let right: Phaser.GameObjects.Image;
      if (dir === 'north') {
        left = this.add
          .image(ARENA_W / 2 - half, half, doorSpec.texture, fLeft)
          .setDisplaySize(tileSize + 1, tileSize + 1);
        right = this.add
          .image(ARENA_W / 2 + half, half, doorSpec.texture, fRight)
          .setDisplaySize(tileSize + 1, tileSize + 1);
      } else if (dir === 'south') {
        left = this.add
          .image(ARENA_W / 2 - half, botY, doorSpec.texture, fLeft)
          .setDisplaySize(tileSize + 1, tileSize + 1)
          .setFlipY(true);
        right = this.add
          .image(ARENA_W / 2 + half, botY, doorSpec.texture, fRight)
          .setDisplaySize(tileSize + 1, tileSize + 1)
          .setFlipY(true);
      } else if (dir === 'east') {
        left = this.add
          .image(ARENA_W - half, ARENA_H / 2 - half, doorSpec.texture, fLeft)
          .setDisplaySize(tileSize + 1, tileSize + 1)
          .setRotation(Math.PI / 2);
        right = this.add
          .image(ARENA_W - half, ARENA_H / 2 + half, doorSpec.texture, fRight)
          .setDisplaySize(tileSize + 1, tileSize + 1)
          .setRotation(Math.PI / 2);
      } else {
        left = this.add
          .image(half, ARENA_H / 2 + half, doorSpec.texture, fLeft)
          .setDisplaySize(tileSize + 1, tileSize + 1)
          .setRotation(-Math.PI / 2);
        right = this.add
          .image(half, ARENA_H / 2 - half, doorSpec.texture, fRight)
          .setDisplaySize(tileSize + 1, tileSize + 1)
          .setRotation(-Math.PI / 2);
      }

      (dir !== 'north' && !open ? wallCap : container).add([left, right]);
      this.doorSprites.set(dir, {
        left,
        right,
        openL: doorSpec.openL,
        openR: doorSpec.openR,
        closedL: doorSpec.closedL,
        closedR: doorSpec.closedR,
      });
    }

    this.buildObstacleBlocks(container, biome, state);

    if (biome.decor.length > 0) {
      this.buildBiomeDecor(container, biome, rng, state, cols, rows, tileSize);
    }

    // 2 animated flickering wall torches flanking the north doorway (indoor biomes only)
    for (const tx of biome.torches ? [tileSize * 4.5, ARENA_W - tileSize * 4.5] : []) {
      const torch = this.add.sprite(tx, half, 'dungeon', 'torch_0').setScale(PIXEL_SCALE);
      torch.play('torch_burn');
      container.add(torch);
    }

    return { container, wallCap };
  }

  private ensureRoomBackdrop(state: GameState): void {
    const key = `${state.utcDate}:${state.floor}:${state.currentRoomId}:${state.roomIndex}`;
    if (key === this.builtRoomKey) {
      if (state.currentRoomId === 0 && state.elapsedTime === 0 && this.prevEnemies.size > 0) {
        this.decalGraphics?.clear();
        this.prevEnemies.clear();
      }
      return;
    }

    const reducedMotion = this.prefersReducedMotion();

    if (
      state.roomTransitionTimer > 0 &&
      state.roomTransitionKind === 'door' &&
      this.roomContainer &&
      !reducedMotion
    ) {
      const travelDir = state.roomTransitionDir ?? 'north';
      const entryDir = oppositeDirection(travelDir);
      this.prevRoomContainer?.destroy();
      this.prevWallCapContainer?.destroy();
      this.prevRoomContainer = this.roomContainer;
      this.prevWallCapContainer = this.wallCapContainer;
      for (const spr of this.breakableSprites.values()) {
        spr.clearTint();
        this.prevRoomContainer.add(spr);
      }
      this.breakableSprites.clear();
      for (const spr of this.hazardSprites.values()) {
        this.prevRoomContainer.add(spr);
      }
      this.hazardSprites.clear();
      this.releaseRoomProps(this.prevRoomContainer);
      if (travelDir === 'north') {
        this.prevRoomContainer.setPosition(0, ARENA_H);
        this.prevWallCapContainer?.setPosition(0, ARENA_H);
      } else if (travelDir === 'south') {
        this.prevRoomContainer.setPosition(0, -ARENA_H);
        this.prevWallCapContainer?.setPosition(0, -ARENA_H);
      } else if (travelDir === 'east') {
        this.prevRoomContainer.setPosition(-ARENA_W, 0);
        this.prevWallCapContainer?.setPosition(-ARENA_W, 0);
      } else {
        this.prevRoomContainer.setPosition(ARENA_W, 0);
        this.prevWallCapContainer?.setPosition(ARENA_W, 0);
      }
      this.transitionEntryDir = entryDir;
      const built = this.buildRoomContainer(state, entryDir);
      this.roomContainer = built.container;
      this.wallCapContainer = built.wallCap;
      this.prevEnemies.clear();
      this.transitionGateSlammed = false;
      this.transitionPoppedEnemyIds.clear();
      this.pendingPortalSwap = false;
      this.builtRoomKey = key;
      return;
    }

    if (
      state.roomTransitionTimer > 0 &&
      state.roomTransitionKind === 'portal' &&
      this.roomContainer &&
      !reducedMotion
    ) {
      this.pendingPortalSwap = true;
      this.pendingPortalKey = key;
      return;
    }

    this.prevRoomContainer?.destroy();
    this.prevRoomContainer = null;
    this.prevWallCapContainer?.destroy();
    this.prevWallCapContainer = null;
    this.transitionEntryDir = null;
    this.releaseRoomProps();
    this.roomContainer?.destroy();
    this.wallCapContainer?.destroy();
    const built = this.buildRoomContainer(state, null);
    this.roomContainer = built.container;
    this.wallCapContainer = built.wallCap;
    this.prevEnemies.clear();
    this.transitionGateSlammed = true;
    this.transitionPoppedEnemyIds.clear();
    this.pendingPortalSwap = false;
    this.builtRoomKey = key;
  }

  private buildBiomeFloor(
    container: Phaser.GameObjects.Container,
    biome: FloorBiome,
    rng: SeededRng,
    cols: number,
    rows: number,
    tileSize: number,
  ): void {
    const floor = biome.floor;
    if (!floor) return;
    const place = (sheet: string, frame: BiomeFrame, c: number, r: number): void => {
      const img = this.add
        .image(c * tileSize + tileSize / 2, r * tileSize + tileSize / 2, sheet, frame)
        .setDisplaySize(tileSize + 1, tileSize + 1)
        .setTint(biome.floorTint);
      container.add(img);
    };
    for (let r = 1; r < rows - 1; r += 1) {
      for (let c = 1; c < cols - 1; c += 1) {
        if (biome.checker) {
          place(floor.sheet, rng.pick(biome.checker[(c + r) % 2]!), c, r);
          continue;
        }
        const accent = floor.accents && rng.next() < 0.06;
        place(floor.sheet, accent ? rng.pick(floor.accents ?? floor.frames) : rng.pick(floor.frames), c, r);
      }
    }
    if (biome.runner) {
      // Carpet runner from the south door to the north door, under everything else.
      const leftCol = Math.floor(cols / 2) - 1;
      for (let r = 1; r < rows - 1; r += 1) {
        place(biome.runner.sheet, biome.runner.left, leftCol, r);
        place(biome.runner.sheet, biome.runner.right, leftCol + 1, r);
      }
    }
    if (biome.cobweb) {
      for (const c of [1, cols - 2]) {
        const web = this.add
          .image(c * tileSize + tileSize / 2, tileSize + tileSize / 2, biome.cobweb.sheet, biome.cobweb.frame)
          .setDisplaySize(tileSize, tileSize)
          .setFlipX(c !== 1)
          .setAlpha(0.85);
        container.add(web);
      }
    }
    // Patches of a second ground (grass in town squares, tilled soil rows on farms).
    const patches = biome.patches;
    if (!patches) return;
    const isStrip = patches.sheet === 'farm';
    for (let i = 0; i < patches.count; i += 1) {
      const w = isStrip ? 4 : rng.int(2, 3);
      const h = isStrip ? 1 : rng.int(1, 2);
      const c0 = rng.int(2, cols - 3 - w);
      const r0 = rng.int(2, rows - 3 - h);
      for (let r = r0; r < r0 + h; r += 1) {
        for (let c = c0; c < c0 + w; c += 1) {
          // Farm soil rows are 4-tile strips: left cap, middles, right cap.
          const frame = isStrip
            ? (rng.next() < 0.5 ? 48 : 60) + Math.min(3, c - c0)
            : rng.pick(patches.frames);
          place(patches.sheet, frame, c, r);
        }
      }
    }
  }

  private releaseRoomProps(moveTo?: Phaser.GameObjects.Container | null): void {
    for (const spr of this.roomPropSprites) {
      if (moveTo) {
        moveTo.add(spr);
      } else {
        spr.destroy();
      }
    }
    this.roomPropSprites = [];
  }

  /** Solid layout blocks: themed sprites outdoors, carved obsidian monoliths in the dungeon. */
  private buildObstacleBlocks(
    container: Phaser.GameObjects.Container,
    biome: FloorBiome,
    state: GameState,
  ): void {
    if (state.obstacles.length === 0) return;
    const g = this.add.graphics();
    container.add(g);
    state.obstacles.forEach((o, i) => {
      g.fillStyle(0x0b0710, 0.36);
      g.fillRect(snapPx(o.x + 3), snapPx(o.y + o.h - 3), snapPx(o.w - 3), 6);
      const sheet = biome.blocks ? biome.blocks.sheet : 'dungeon';
      const frame = biome.blocks
        ? biome.blocks.frames[(o.id + i) % biome.blocks.frames.length]!
        : 'tile_064';
      const blockImg = this.add
        .image(o.x + o.w / 2, o.y + o.h / 2, sheet, frame)
        .setDisplaySize(o.w, o.h)
        .setDepth(yDepth(o.y + o.h - 6));
      this.roomPropSprites.push(blockImg);
    });
  }

  /** Render solid north-wall furniture from state.decorProps plus subtle flat floor decals on open edge tiles. */
  private buildBiomeDecor(
    container: Phaser.GameObjects.Container,
    biome: FloorBiome,
    rng: SeededRng,
    state: GameState,
    cols: number,
    rows: number,
    tileSize: number,
  ): void {
    const standing = biome.decor.filter((d) => !d.flat);
    if (standing.length > 0 && state.decorProps.length > 0) {
      const pool = rng.shuffle(standing);
      const oneTileStanding = standing.find((d) => d.frames.length === 1);
      state.decorProps.forEach((prop, idx) => {
        let decor = pool[idx % pool.length]!;
        if (decor.frames.length > 1 && !prop.tall && oneTileStanding) {
          decor = oneTileStanding;
        }
        const shadow = this.add.image(prop.x, prop.y + 18, 'dungeon', 'shadow_lg').setScale(PIXEL_SCALE).setAlpha(0.65);
        container.add(shadow);
        const propDepth = yDepth(prop.y + 24);
        decor.frames.forEach((frame, i) => {
          const y = prop.y - (decor.frames.length - 1 - i) * tileSize;
          const img = this.add
            .image(prop.x, y, decor.sheet, frame)
            .setDisplaySize(tileSize, tileSize)
            .setDepth(propDepth + i * 0.002);
          this.roomPropSprites.push(img);
        });
      });
    }

    const flatDecor = biome.decor.filter((d) => d.flat);
    if (flatDecor.length === 0) return;

    const midC = cols / 2;
    const midR = rows / 2;
    const blocked = [
      ...state.decorProps.map((d) => ({ x: d.x, y: d.y })),
      ...state.breakables.map((b) => ({ x: b.x, y: b.y })),
      ...state.hazards.map((h) => ({ x: h.x, y: h.y })),
      ...state.obstacles.map((o) => ({ x: o.x + o.w / 2, y: o.y + o.h / 2 })),
    ];
    const flatSpots: Array<{ c: number; r: number }> = [];
    for (let r = 1; r <= rows - 2; r += 1) {
      for (let c = 1; c <= cols - 2; c += 1) {
        const onEdge = r === 1 || r === rows - 2 || c === 1 || c === cols - 2;
        if (!onEdge) continue;
        if (isNearDoorwayCell(c - 1, r - 1)) continue;
        const inNsLane = Math.abs(c + 0.5 - midC) < 2;
        const inEwLane = Math.abs(r + 0.5 - midR) < 2;
        if ((r === 1 || r === rows - 2) && inNsLane) continue;
        if ((c === 1 || c === cols - 2) && inEwLane) continue;
        const x = c * tileSize + tileSize / 2;
        const y = r * tileSize + tileSize / 2;
        if (blocked.some((b) => Math.hypot(b.x - x, b.y - y) < 64)) continue;
        flatSpots.push({ c, r });
      }
    }
    const flatCount = Math.min(flatSpots.length, rng.int(1, 2));
    for (const spot of rng.shuffle(flatSpots).slice(0, flatCount)) {
      const decor = rng.pick(flatDecor);
      const x = spot.c * tileSize + tileSize / 2;
      const baseY = spot.r * tileSize + tileSize / 2;
      decor.frames.forEach((frame, i) => {
        const y = baseY - (decor.frames.length - 1 - i) * tileSize;
        container.add(this.add.image(x, y, decor.sheet, frame).setDisplaySize(tileSize, tileSize));
      });
    }
  }

  private updateRoomTransitionVisuals(state: GameState): void {
    const tG = this.transitionGraphics;
    const cam = this.cameras.main;
    tG?.clear();
    this.heroTransitionPos = null;

    if (state.roomTransitionTimer <= 0) {
      if (this.pendingPortalSwap) {
        this.prevRoomContainer?.destroy();
        this.prevRoomContainer = null;
        this.prevWallCapContainer?.destroy();
        this.prevWallCapContainer = null;
        this.releaseRoomProps();
        this.roomContainer?.destroy();
        this.wallCapContainer?.destroy();
        const built = this.buildRoomContainer(state, null);
        this.roomContainer = built.container;
        this.wallCapContainer = built.wallCap;
        this.prevEnemies.clear();
        this.builtRoomKey = this.pendingPortalKey;
        this.pendingPortalSwap = false;
      }
      if (this.prevRoomContainer) {
        this.prevRoomContainer.destroy();
        this.prevRoomContainer = null;
      }
      if (this.prevWallCapContainer) {
        this.prevWallCapContainer.destroy();
        this.prevWallCapContainer = null;
      }
      this.transitionEntryDir = null;
      const open = state.roomState === 'door_open' || state.roomState === 'boss_choice';
      for (const [dir, pair] of this.doorSprites.entries()) {
        this.applyDoorFrame(dir, pair, open);
      }
      cam.setZoom(this.baseZoom);
      cam.centerOn(ARENA_W / 2, ARENA_H / 2);
      return;
    }

    const dur = Math.max(0.01, state.roomTransitionDuration);
    const progress = Math.max(0, Math.min(1, 1 - state.roomTransitionTimer / dur));
    const reducedMotion = this.prefersReducedMotion();

    if (reducedMotion) {
      cam.setZoom(this.baseZoom);
      cam.centerOn(ARENA_W / 2, ARENA_H / 2);
      if (state.roomTransitionKind === 'portal' && this.pendingPortalSwap && progress >= 0.48) {
        this.releaseRoomProps();
        this.roomContainer?.destroy();
        this.wallCapContainer?.destroy();
        const built = this.buildRoomContainer(state, null);
        this.roomContainer = built.container;
        this.wallCapContainer = built.wallCap;
        this.prevEnemies.clear();
        this.builtRoomKey = this.pendingPortalKey;
        this.pendingPortalSwap = false;
      }
      tG?.fillStyle(0x120d14, 0.85 * Math.sin(progress * Math.PI));
      tG?.fillRect(0, 0, ARENA_W, ARENA_H);
      return;
    }

    if (state.roomTransitionKind === 'door') {
      const eased =
        progress < 0.5
          ? 4 * progress * progress * progress
          : 1 - Math.pow(-2 * progress + 2, 3) / 2;
      const dir = state.roomTransitionDir ?? 'north';

      let camOffsetX = 0;
      let camOffsetY = 0;
      if (dir === 'north') {
        camOffsetY = ARENA_H * (1 - eased);
      } else if (dir === 'south') {
        camOffsetY = -ARENA_H * (1 - eased);
      } else if (dir === 'east') {
        camOffsetX = -ARENA_W * (1 - eased);
      } else {
        camOffsetX = ARENA_W * (1 - eased);
      }

      cam.setZoom(this.baseZoom);
      cam.centerOn(ARENA_W / 2 + camOffsetX, ARENA_H / 2 + camOffsetY);

      if (progress < 0.28) {
        const u = progress / 0.28;
        if (dir === 'north') {
          this.heroTransitionPos = {
            x: ARENA_W / 2,
            y: ARENA_H + PLAY_MIN_Y + 8 - u * (PLAY_MIN_Y + 12),
            angle: -Math.PI / 2,
          };
        } else if (dir === 'south') {
          this.heroTransitionPos = {
            x: ARENA_W / 2,
            y: -PLAY_MIN_Y - 8 + u * (PLAY_MIN_Y + 12),
            angle: Math.PI / 2,
          };
        } else if (dir === 'east') {
          this.heroTransitionPos = {
            x: -PLAY_MIN_X - 8 + u * (PLAY_MIN_X + 12),
            y: ARENA_H / 2,
            angle: 0,
          };
        } else {
          this.heroTransitionPos = {
            x: ARENA_W + PLAY_MIN_X + 8 - u * (PLAY_MIN_X + 12),
            y: ARENA_H / 2,
            angle: Math.PI,
          };
        }
      } else {
        const u = Math.min(1, (progress - 0.28) / 0.64);
        if (dir === 'north') {
          const endY = PLAY_MAX_Y - 48;
          this.heroTransitionPos = {
            x: ARENA_W / 2,
            y: ARENA_H - 4 - u * (ARENA_H - 4 - endY),
            angle: -Math.PI / 2,
          };
        } else if (dir === 'south') {
          const endY = PLAY_MIN_Y + 48;
          this.heroTransitionPos = {
            x: ARENA_W / 2,
            y: 4 + u * (endY - 4),
            angle: Math.PI / 2,
          };
        } else if (dir === 'east') {
          const endX = PLAY_MIN_X + 48;
          this.heroTransitionPos = {
            x: 4 + u * (endX - 4),
            y: ARENA_H / 2,
            angle: 0,
          };
        } else {
          const endX = PLAY_MAX_X - 48;
          this.heroTransitionPos = {
            x: ARENA_W - 4 - u * (ARENA_W - 4 - endX),
            y: ARENA_H / 2,
            angle: Math.PI,
          };
        }
      }

      if (progress >= 0.88 && !this.transitionGateSlammed) {
        this.transitionGateSlammed = true;
        const entryDir = this.transitionEntryDir;
        if (state.roomState === 'combat' && entryDir) {
          const pair = this.doorSprites.get(entryDir);
          if (pair) {
            this.applyDoorFrame(entryDir, pair, false);
          }
          cam.shake(40, 0.0012);
          const boomPos =
            entryDir === 'south'
              ? { x: ARENA_W / 2, y: ARENA_H - 28 }
              : entryDir === 'north'
                ? { x: ARENA_W / 2, y: 28 }
                : entryDir === 'west'
                  ? { x: 28, y: ARENA_H / 2 }
                  : { x: ARENA_W - 28, y: ARENA_H / 2 };
          this.spawnBoom(boomPos.x, boomPos.y, 1.8);
        }
      }

      if (tG) {
        const veilAlpha = 0.24 * Math.sin(progress * Math.PI);
        tG.fillStyle(0x120d14, veilAlpha);
        tG.fillRect(camOffsetX, camOffsetY, ARENA_W, ARENA_H);
      }
      return;
    }

    if (state.roomTransitionKind === 'portal') {
      if (progress >= 0.48 && this.pendingPortalSwap) {
        this.prevRoomContainer?.destroy();
        this.prevRoomContainer = null;
        this.prevWallCapContainer?.destroy();
        this.prevWallCapContainer = null;
        this.releaseRoomProps();
        this.roomContainer?.destroy();
        this.wallCapContainer?.destroy();
        const built = this.buildRoomContainer(state, null);
        this.roomContainer = built.container;
        this.wallCapContainer = built.wallCap;
        this.prevEnemies.clear();
        this.builtRoomKey = this.pendingPortalKey;
        this.pendingPortalSwap = false;
      }

      const rawS =
        progress < 0.45
          ? 1 - Math.pow(1 - progress / 0.45, 2)
          : progress < 0.55
            ? 1
            : 1 - Math.pow((progress - 0.55) / 0.45, 2);
      const shutter = Math.max(0, Math.min(1, rawS));
      cam.setZoom(this.baseZoom * (1 + 0.14 * shutter));
      cam.centerOn(ARENA_W / 2, ARENA_H / 2);

      if (tG && shutter > 0.01) {
        const halfH = Math.ceil((ARENA_H / 2) * shutter);
        this.drawPortcullisShutter(tG, 0, halfH, true);
        this.drawPortcullisShutter(tG, ARENA_H - halfH, halfH, false);
      }
    }
  }

  private updateDeathVisuals(state: GameState): void {
    const tG = this.transitionGraphics;
    const cam = this.cameras.main;
    if (!tG) return;

    if (state.phase === 'ended' && !state.stats.extracted) {
      if (!this.prefersReducedMotion()) {
        cam.setZoom(this.baseZoom * 1.22);
        const targetX = ARENA_W / 2 + (state.player.x - ARENA_W / 2) * 0.45;
        const targetY = ARENA_H / 2 + (state.player.y - ARENA_H / 2) * 0.45;
        cam.centerOn(targetX, targetY);
      }
      tG.fillStyle(0x120d14, 0.86);
      tG.fillRect(-ARENA_W * 0.5, -ARENA_H * 0.5, ARENA_W * 2, ARENA_H * 2);
      return;
    }

    if (state.phase !== 'dying') return;

    const dur = Math.max(0.01, state.deathDuration);
    const progress = Math.max(0, Math.min(1, 1 - state.deathTimer / dur));

    if (!this.prefersReducedMotion()) {
      const zoomEase = 1 - Math.pow(1 - Math.min(1, progress / 0.65), 3);
      cam.setZoom(this.baseZoom * (1 + 0.22 * zoomEase));
      const targetX = ARENA_W / 2 + (state.player.x - ARENA_W / 2) * 0.45 * zoomEase;
      const targetY = ARENA_H / 2 + (state.player.y - ARENA_H / 2) * 0.45 * zoomEase;
      cam.centerOn(targetX, targetY);
    }

    if (progress < 0.14) {
      const flashAlpha = 0.28 * (1 - progress / 0.14);
      tG.fillStyle(0xef4444, flashAlpha);
      tG.fillRect(-ARENA_W * 0.5, -ARENA_H * 0.5, ARENA_W * 2, ARENA_H * 2);
    }

    if (progress > 0.74) {
      const veilProgress = Math.min(1, (progress - 0.74) / 0.18);
      const veilAlpha = 0.86 * Math.pow(veilProgress, 1.3);
      tG.fillStyle(0x120d14, veilAlpha);
      tG.fillRect(-ARENA_W * 0.5, -ARENA_H * 0.5, ARENA_W * 2, ARENA_H * 2);
    }
  }

  private drawPortcullisShutter(
    g: Phaser.GameObjects.Graphics,
    topY: number,
    height: number,
    isTop: boolean,
  ): void {
    if (height <= 0) return;
    g.fillStyle(0x161018, 0.98);
    g.fillRect(0, topY, ARENA_W, height);

    g.fillStyle(0x4a3b4c, 1);
    for (let bx = 48; bx < ARENA_W; bx += 64) {
      g.fillRect(bx - 5, topY, 10, height);
    }

    const barY = isTop ? topY + Math.max(0, height - 18) : topY + 6;
    if (height >= 20) {
      g.fillStyle(0x2d2231, 1);
      g.fillRect(0, barY, ARENA_W, 12);
      g.fillStyle(0xf5b82e, 0.9);
      for (let rx = 48; rx < ARENA_W; rx += 64) {
        g.fillRect(rx - 2, barY + 4, 4, 4);
      }
    }

    const edgeY = isTop ? topY + height : topY;
    g.lineStyle(3, 0x7c6582, 1);
    g.lineBetween(0, edgeY, ARENA_W, edgeY);
  }

  private renderFrame(state: GameState, dt = 0): void {
    const shadowG = this.shadowGraphics;
    const teleG = this.telegraphGraphics;
    const fxG = this.fxGraphics;
    const glowG = this.torchGlowGraphics;
    if (!shadowG || !teleG || !fxG || !glowG) return;

    this.ensureRoomBackdrop(state);
    this.updateRoomTransitionVisuals(state);
    this.updateDeathVisuals(state);

    shadowG.clear();
    teleG.clear();
    fxG.clear();
    glowG.clear();
    this.resetLabels();

    const live = state.phase === 'playing' || state.phase === 'dying';
    this.frameDt = live ? dt : 0;
    this.fxClock += this.frameDt;
    this.fxParticles.update(this.frameDt);

    this.processCombatEvents(state);
    this.drawAmbientMotes(glowG, state, dt);
    this.syncExitDoor(state);
    this.syncHazards(teleG, shadowG, state);
    this.syncFountain(shadowG, state);
    this.syncPortals(fxG, state);
    this.syncPedestals(fxG, shadowG, state);
    this.syncBreakables(shadowG, state);
    this.syncCoins(shadowG, state);
    this.syncGems(shadowG, state);
    this.syncHearts(shadowG, state);
    this.syncFirePatches(state);
    this.syncSporeClouds(state);
    this.syncDelayedBlasts(teleG, state);
    this.syncLobs(shadowG, teleG, state);
    this.drawTelegraphs(teleG, state);
    this.syncAfterimages(state);
    this.syncEnemies(shadowG, fxG, state);
    this.drawProjectileTelegraphs(fxG, state);
    this.syncPlayer(shadowG, fxG, state);
    this.syncProjectiles(shadowG, fxG, state);
    this.drawDebris(shadowG, fxG, state);
    this.drawSlashesRingsLightningsParticles(fxG, state);
    this.drawVortexPulses(teleG, fxG, state);
    this.spawnProjectileTrails(state);
    this.fxParticles.draw(fxG);
    this.drawFloatingTexts(state);
    this.drawOnboardingHint(fxG, state);
    this.drawTouchJoystick(fxG);
  }

  private processCombatEvents(state: GameState): void {
    const currentIds = new Set(state.enemies.map((e) => e.id));
    for (const [id, prev] of this.prevEnemies.entries()) {
      if (!currentIds.has(id)) {
        this.stampSplatter(prev.x, prev.y, prev.archetype);
        this.spawnBoom(prev.x, prev.y, prev.archetype === 'boss' ? 4.0 : PIXEL_SCALE);
      }
    }
    this.prevEnemies.clear();
    for (const e of state.enemies) {
      this.prevEnemies.set(e.id, { x: e.x, y: e.y, archetype: e.archetype });
    }

    if (state.player.swingCount > this.prevSwingCount && !this.prefersReducedMotion()) {
      this.spawnSwingBurst(state);
    }
    this.prevSwingCount = state.player.swingCount;

    if (this.prevAttackCooldown > 0 && state.player.attackCooldown <= 0) {
      this.readyFlashTimer = 0.08;
    }
    this.prevAttackCooldown = state.player.attackCooldown;
  }

  private stampSplatter(x: number, y: number, archetype: EnemyArchetype): void {
    const d = this.decalGraphics;
    if (!d) return;
    const color =
      archetype === 'chaser'
        ? 0x22c55e
        : archetype === 'myconid'
          ? 0x65a30d
          : archetype === 'imp'
            ? 0xf97316
            : archetype === 'archer'
              ? 0xe2e8f0
              : archetype === 'shooter' || archetype === 'shade'
                ? 0x9333ea
                : archetype === 'yeti'
                  ? 0x38bdf8
                  : archetype === 'bomber'
                    ? 0xf59e0b
                    : archetype === 'mortar_tank'
                      ? 0x64748b
                      : archetype === 'stampede'
                        ? 0x92400e
                        : archetype === 'boss'
                          ? 0xb02024
                          : 0x965630;
    const sx = snapPx(x);
    const sy = snapPx(y + 6);
    const s = PIXEL_SCALE;
    const rad = archetype === 'boss' ? 8 : 4;
    d.fillStyle(color, 0.36);
    for (let dy = -rad; dy <= rad; dy += 1) {
      for (let dx = -rad; dx <= rad; dx += 1) {
        if (dx * dx + dy * dy <= rad * rad) {
          d.fillRect(sx + dx * s, sy + dy * s, s, s);
        }
      }
    }
    d.fillRect(sx + (rad + 2) * s, sy - s, s * 2, s * 2);
    d.fillRect(sx - (rad + 2) * s, sy + 2 * s, s * 2, s * 2);
  }

  private spawnBoom(x: number, y: number, scale = PIXEL_SCALE): void {
    const sprite = this.boomPool[this.boomCursor];
    this.boomCursor = (this.boomCursor + 1) % this.boomPool.length;
    if (!sprite) return;
    sprite.setPosition(x, y).setScale(scale).setVisible(true).play('boom_pop');
  }

  private applyDoorFrame(
    dir: DoorDirection,
    pair: {
      left: Phaser.GameObjects.Image;
      right: Phaser.GameObjects.Image;
      openL: string;
      openR: string;
      closedL: string;
      closedR: string;
    },
    open: boolean,
  ): void {
    pair.left.setFrame(open ? pair.openL : pair.closedL);
    pair.right.setFrame(open ? pair.openR : pair.closedR);
    if (dir !== 'north') {
      const target = open ? this.roomContainer : this.wallCapContainer;
      if (target && pair.left.parentContainer !== target) {
        target.add([pair.left, pair.right]);
      }
    }
  }

  private syncExitDoor(state: GameState): void {
    const open = state.roomState === 'door_open' || state.roomState === 'boss_choice';

    for (const door of state.doors) {
      const pair = this.doorSprites.get(door.dir);
      const isTransitionEntry =
        door.dir === this.transitionEntryDir &&
        state.roomTransitionTimer > 0 &&
        !this.transitionGateSlammed;
      if (pair && !isTransitionEntry) {
        this.applyDoorFrame(door.dir, pair, open);
      }

      if (!open) continue;

      let posX = ARENA_W / 2;
      let posY = WALL_THICKNESS + 8;
      let labelOffsetX = 0;
      let labelOffsetY = 24;
      let arrow = '▲';

      if (door.dir === 'south') {
        posX = ARENA_W / 2;
        posY = ARENA_H - WALL_THICKNESS - 8;
        labelOffsetY = -26;
        arrow = '▼';
      } else if (door.dir === 'east') {
        posX = ARENA_W - WALL_THICKNESS - 8;
        posY = ARENA_H / 2;
        labelOffsetX = -30;
        labelOffsetY = 0;
        arrow = '▶';
      } else if (door.dir === 'west') {
        posX = WALL_THICKNESS + 8;
        posY = ARENA_H / 2;
        labelOffsetX = 30;
        labelOffsetY = 0;
        arrow = '◀';
      }

      if (door.targetIsBoss && !door.targetCleared) {
        this.nextLabel(posX + labelOffsetX, posY + labelOffsetY, 'BOSS', '#fecaca', 16);
      } else if (!door.targetCleared) {
        this.nextLabel(posX + labelOffsetX, posY + labelOffsetY, arrow, '#fde68a', 18);
      }
    }
  }

  private syncHazards(
    teleG: Phaser.GameObjects.Graphics,
    shadowG: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    if (this.pendingPortalSwap) return;
    const activeIds = new Set<number>();

    for (const haz of state.hazards) {
      if (haz.destroyed) continue;
      activeIds.add(haz.id);

      if (haz.type === 'currents') {
        const halfW = haz.w / 2;
        const halfH = haz.h / 2;
        teleG.fillStyle(0x38bdf8, 0.13);
        teleG.fillRect(haz.x - halfW, haz.y - halfH, haz.w, haz.h);
        teleG.lineStyle(2, 0x38bdf8, 0.34);
        teleG.strokeRect(haz.x - halfW, haz.y - halfH, haz.w, haz.h);

        const offset = ((state.elapsedTime * 90) % 44) * haz.dirX;
        teleG.lineStyle(3, hexNum(this.bridge.theme.hazardAccent), 0.75);
        for (let cx = haz.x - halfW + 30; cx <= haz.x + halfW - 30; cx += 44) {
          const px = snapPx(cx + offset);
          const py = snapPx(haz.y);
          if (px < haz.x - halfW + 14 || px > haz.x + halfW - 14) continue;
          const d = haz.dirX >= 0 ? 1 : -1;
          teleG.beginPath();
          teleG.moveTo(px - 6 * d, py - 9);
          teleG.lineTo(px + 6 * d, py);
          teleG.lineTo(px - 6 * d, py + 9);
          teleG.strokePath();
        }
        continue;
      }

      let spr = this.hazardSprites.get(haz.id);
      if (!spr) {
        spr = this.add.image(haz.x, haz.y, 'dungeon', 'spikes_0');
        this.hazardSprites.set(haz.id, spr);
      }

      if (haz.type === 'spikes') {
        const active = isSpikeActive(haz.timer);
        spr
          .setPosition(haz.x, haz.y)
          .setFrame(active ? 'spikes_2' : 'spikes_0')
          .setDisplaySize(haz.w, haz.h)
          .setDepth(5)
          .setVisible(true);
      } else {
        drawPixelShadow(shadowG, haz.x, haz.y + 24, 24, 6, 0.42);
        spr
          .setPosition(haz.x, haz.y)
          .setFrame('barrel_tnt')
          .setDisplaySize(haz.w, haz.h)
          .setDepth(yDepth(haz.y + 20))
          .setVisible(true);
      }
    }

    for (const [id, spr] of this.hazardSprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.hazardSprites.delete(id);
      }
    }
  }

  private syncFountain(shadowG: Phaser.GameObjects.Graphics, state: GameState): void {
    const f = state.fountain;
    if (!f || !this.fountainTop || !this.fountainBottom) {
      this.fountainTop?.setVisible(false);
      this.fountainBottom?.setVisible(false);
      return;
    }

    const active = !f.used;
    drawPixelShadow(shadowG, f.x, f.y + 21, 24, 9, 0.44);

    const fDepth = yDepth(f.y + 22);
    this.fountainTop.setPosition(f.x, f.y - 24).setDepth(fDepth + 0.02).setVisible(true);
    this.fountainBottom.setPosition(f.x, f.y + 18).setDepth(fDepth).setVisible(true);

    if (active) {
      this.fountainTop.play('fountain_flow', true);
      this.fountainBottom.setFrame('tile_032');
    } else {
      this.fountainTop.stop();
      this.fountainTop.setFrame('tile_019');
      this.fountainBottom.setFrame('tile_031');
    }

    if (active) {
      this.fountainLabel
        ?.setPosition(f.x, f.y - 54)
        .setText('+35% HP FOUNTAIN')
        .setColor('#86efac')
        .setVisible(true);
    } else {
      this.fountainLabel?.setVisible(false);
    }
  }

  private syncPortals(fxG: Phaser.GameObjects.Graphics, state: GameState): void {
    const activeKeys = new Set<string>();

    for (const portal of state.portals) {
      const key = `${portal.kind}:${portal.x}:${portal.y}`;
      activeKeys.add(key);

      let entry = this.portalSprites.get(key);
      if (!entry) {
        const hatch = this.add
          .image(portal.x, portal.y, 'dungeon', 'tile_056')
          .setScale(PIXEL_SCALE)
          .setDepth(7);
        entry = { hatch };
        this.portalSprites.set(key, entry);
      }
      entry.hatch.setPosition(portal.x, portal.y).setVisible(true);

      const primary = 0xf5c234;
      const sx = snapPx(portal.x);
      const sy = snapPx(portal.y);
      const box = Math.sin(state.elapsedTime * 5) > 0 ? 30 : 27;

      // Crisp stepped pixel rune brackets framing the descent stairs (zero mixels)
      fxG.fillStyle(primary, 0.16);
      fxG.fillRect(sx - 27, sy - 27, 54, 54);
      fxG.fillStyle(primary, 0.92);
      fxG.fillRect(sx - box, sy - box, 12, 3);
      fxG.fillRect(sx - box, sy - box, 3, 12);
      fxG.fillRect(sx + box - 12, sy - box, 12, 3);
      fxG.fillRect(sx + box - 3, sy - box, 3, 12);
      fxG.fillRect(sx - box, sy + box - 3, 12, 3);
      fxG.fillRect(sx - box, sy + box - 12, 3, 12);
      fxG.fillRect(sx + box - 12, sy + box - 3, 12, 3);
      fxG.fillRect(sx + box - 3, sy + box - 12, 3, 12);

      if (portal.progress > 0) {
        const segs = 16;
        const lit = Math.ceil(segs * portal.progress);
        for (let i = 0; i < lit; i += 1) {
          const ang = -Math.PI / 2 + (i / segs) * Math.PI * 2;
          const rx = snapPx(sx + Math.cos(ang) * 36);
          const ry = snapPx(sy + Math.sin(ang) * 36);
          fxG.fillStyle(0xfef08a, 1);
          fxG.fillRect(rx - 3, ry - 3, 6, 6);
        }
      }

      this.nextLabel(portal.x, portal.y - 48, portal.label, '#fff7e8', 17);
    }

    for (const [key, entry] of this.portalSprites.entries()) {
      if (!activeKeys.has(key)) {
        entry.hatch.destroy();
        this.portalSprites.delete(key);
      }
    }
  }

  private syncPedestals(
    fxG: Phaser.GameObjects.Graphics,
    shadowG: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    const activeIds = new Set<number>();

    if (state.pedestals.length > 0) {
      for (const ped of state.pedestals) {
        activeIds.add(ped.id);
        const itemFrame = RELIC_SPRITE_FRAMES[ped.relic.id];

        let entry = this.pedestalSprites.get(ped.id);
        if (!entry) {
          const plinth = this.add
            .image(ped.x, ped.y + 9, 'dungeon', 'tile_065')
            .setScale(PIXEL_SCALE)
            .setDepth(8);
          const item = this.add
            .image(ped.x, ped.y - 15, 'relics', itemFrame)
            .setScale(PIXEL_SCALE)
            .setDepth(10);
          entry = { plinth, item };
          this.pedestalSprites.set(ped.id, entry);
        }

        const bob = Math.round(Math.sin(state.elapsedTime * 4.2 + ped.id)) * PIXEL_SCALE;
        const pedDepth = yDepth(ped.y + 22);
        entry.plinth.setPosition(ped.x, ped.y + 9).setDepth(pedDepth).setVisible(true);
        entry.item
          .setFrame(itemFrame)
          .setPosition(ped.x, ped.y - 18 + bob)
          .setScale(PIXEL_SCALE)
          .setDepth(pedDepth + 0.02)
          .setVisible(true);
        if (ped.hovered) {
          entry.item.setTint(0xfef08a);
        } else {
          entry.item.clearTint();
        }

        drawPixelShadow(shadowG, ped.x, ped.y + 27, 21, 6, 0.44);

        const lvLabel = ped.nextLevel > 1 ? ` ${ped.nextLevel}` : '';
        this.nextLabel(ped.x, ped.y + 50, `${ped.relic.name}${lvLabel}`, ped.hovered ? '#fde047' : '#fff7e8', 17);
      }

      // Only describe a relic when you stand next to it.
      const hovered = state.pedestals.find((p) => p.hovered);
      if (!hovered) {
        this.tooltipText?.setVisible(false);
      } else {
        const tipText = hovered.relic.summary(hovered.nextLevel);

        this.tooltipText?.setText(tipText).setVisible(true);
        const measuredW = this.tooltipText?.width ?? 320;
        const measuredH = this.tooltipText?.height ?? 24;
        const boxW = Math.min(ARENA_W - 80, Math.max(360, Math.ceil(measuredW + 48)));
        const boxH = Math.max(42, Math.ceil(measuredH + 16));
        const boxX = ARENA_W / 2 - boxW / 2;
        const boxY = 104;
        fxG.fillStyle(0x140d1d, 0.94);
        fxG.fillRect(boxX, boxY, boxW, boxH);
        fxG.lineStyle(3, 0xf5c234, 1);
        fxG.strokeRect(boxX, boxY, boxW, boxH);

        this.tooltipText?.setPosition(ARENA_W / 2, boxY + boxH / 2);
      }
    }

    for (const [id, entry] of this.pedestalSprites.entries()) {
      if (!activeIds.has(id)) {
        entry.plinth.destroy();
        entry.item.destroy();
        this.pedestalSprites.delete(id);
      }
    }
  }

  private syncBreakables(shadowG: Phaser.GameObjects.Graphics, state: GameState): void {
    if (this.pendingPortalSwap) return;
    const activeIds = new Set<number>();

    for (const br of state.breakables) {
      activeIds.add(br.id);
      const tex = br.kind === 'chest' ? 'fx' : 'dungeon';
      const frame =
        br.kind === 'chest'
          ? br.opened
            ? br.hitFlash > 0.08
              ? 'chest_open_0'
              : br.hitFlash > 0.04
                ? 'chest_open_1'
                : 'chest_open_2'
            : 'chest_closed'
          : br.kind === 'pillar'
            ? 'tile_065'
            : 'tile_063';
      let spr = this.breakableSprites.get(br.id);
      if (!spr) {
        spr = this.add.image(br.x, br.y, tex, frame).setDisplaySize(CELL_SIZE, CELL_SIZE).setDepth(9);
        this.breakableSprites.set(br.id, spr);
      }

      drawPixelShadow(shadowG, br.x, br.y + 24, 24, 6, 0.38);

      const smashing = br.hitFlash > 0 && br.kind !== 'chest';
      const shakeX = smashing ? Math.sin(state.elapsedTime * 85 + br.id) * 3 : 0;
      const drawW = smashing ? Math.round(CELL_SIZE * 1.08) : CELL_SIZE;
      const drawH = smashing ? Math.round(CELL_SIZE * 0.92) : CELL_SIZE;
      spr
        .setPosition(br.x + shakeX, br.y + (CELL_SIZE - drawH) * 0.35)
        .setTexture(tex, frame)
        .setDisplaySize(drawW, drawH)
        .setDepth(yDepth(br.y + 20));
      if (smashing) {
        spr.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
      } else {
        spr.clearTint();
      }
    }

    for (const [id, spr] of this.breakableSprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.breakableSprites.delete(id);
      }
    }
  }

  private syncCoins(shadowG: Phaser.GameObjects.Graphics, state: GameState): void {
    const activeIds = new Set<number>();

    for (const coin of state.coins) {
      activeIds.add(coin.id);
      let spr = this.coinSprites.get(coin.id);
      if (!spr) {
        spr = this.add.sprite(coin.x, coin.y, 'dungeon', 'coin_0').setScale(PIXEL_SCALE).setDepth(9);
        spr.play('coin_spin');
        this.coinSprites.set(coin.id, spr);
      }

      const bob = Math.round(Math.sin(state.elapsedTime * 8 + coin.id)) * PIXEL_SCALE;
      drawPixelShadow(shadowG, coin.x, coin.y + 12, 9, 3, 0.34);
      spr.setPosition(this.posPx(coin.x), this.posPx(coin.y - 3 + bob)).setDepth(yDepth(coin.y + 10));
    }

    for (const [id, spr] of this.coinSprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.coinSprites.delete(id);
      }
    }
  }

  private syncGems(shadowG: Phaser.GameObjects.Graphics, state: GameState): void {
    const activeIds = new Set<number>();

    for (const gem of state.gems) {
      activeIds.add(gem.id);
      let spr = this.gemSprites.get(gem.id);
      if (!spr) {
        spr = this.add.sprite(gem.x, gem.y, 'dungeon', 'gem_0').setScale(PIXEL_SCALE).setDepth(9);
        spr.play('gem_spin');
        this.gemSprites.set(gem.id, spr);
      }

      const bob = Math.round(Math.sin(state.elapsedTime * 6 + gem.id)) * PIXEL_SCALE;
      drawPixelShadow(shadowG, gem.x, gem.y + 12, 9, 3, 0.36);
      spr.setPosition(this.posPx(gem.x), this.posPx(gem.y - 3 + bob)).setDepth(yDepth(gem.y + 10));
    }

    for (const [id, spr] of this.gemSprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.gemSprites.delete(id);
      }
    }
  }

  private syncHearts(shadowG: Phaser.GameObjects.Graphics, state: GameState): void {
    const activeIds = new Set<number>();

    for (const heart of state.hearts) {
      activeIds.add(heart.id);
      let spr = this.heartSprites.get(heart.id);
      if (!spr) {
        spr = this.add.sprite(heart.x, heart.y, 'dungeon', 'heart_0').setScale(PIXEL_SCALE).setDepth(9);
        spr.play('heart_pulse');
        this.heartSprites.set(heart.id, spr);
      }

      const bob = Math.round(Math.sin(state.elapsedTime * 5 + heart.id)) * PIXEL_SCALE;
      drawPixelShadow(shadowG, heart.x, heart.y + 9, 6, 3, 0.34);
      spr.setPosition(this.posPx(heart.x), this.posPx(heart.y - 3 + bob)).setDepth(yDepth(heart.y + 10));
    }

    for (const [id, spr] of this.heartSprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.heartSprites.delete(id);
      }
    }
  }

  private syncFirePatches(state: GameState): void {
    for (let i = 0; i < this.firePool.length; i += 1) {
      const spr = this.firePool[i];
      const patch = state.firePatches[i];
      if (!spr) continue;
      if (!patch) {
        spr.setVisible(false);
        continue;
      }
      const alpha = Math.min(1, patch.ttl / 0.5);
      spr.setPosition(patch.x, patch.y).setAlpha(alpha).setVisible(true);
      spr.play('fire_burn', true);
    }
  }

  private syncSporeClouds(state: GameState): void {
    const activeIds = new Set<number>();

    if (!this.pendingPortalSwap) {
      for (const cloud of state.sporeClouds) {
        activeIds.add(cloud.id);
        const life = Math.max(0, Math.min(1, cloud.ttl / Math.max(0.01, cloud.maxTtl)));
        const fade = life < 0.28 ? life / 0.28 : 1;

        let puffs = this.sporeCloudSprites.get(cloud.id);
        if (!puffs) {
          puffs = Array.from({ length: 4 }, (_, i) => {
            const s = this.add
              .sprite(cloud.x, cloud.y, 'fx', 'spore_cloud_0')
              .setScale(PIXEL_SCALE)
              .setDepth(7);
            s.play({ key: 'fx_spore_cloud', startFrame: i % 4 });
            return s;
          });
          this.sporeCloudSprites.set(cloud.id, puffs);
        }

        for (let i = 0; i < puffs.length; i += 1) {
          const spr = puffs[i];
          if (!spr) continue;
          const ang = state.elapsedTime * 0.5 + cloud.id * 1.3 + (i * Math.PI * 2) / Math.max(1, puffs.length - 1);
          const dist = i === puffs.length - 1 ? 0 : cloud.radius * 0.45;
          const bob = Math.sin(state.elapsedTime * 2.8 + i * 2.1 + cloud.id) * 4;
          spr
            .setPosition(cloud.x + Math.cos(ang) * dist, cloud.y + Math.sin(ang) * dist * 0.78 + bob)
            .setScale(PIXEL_SCALE * Math.max(0.8, cloud.radius / 72) * (0.9 + 0.1 * fade))
            .setAlpha(0.9 * fade)
            .setVisible(true);
        }
      }
    }

    for (const [id, puffs] of this.sporeCloudSprites.entries()) {
      if (!activeIds.has(id)) {
        for (const spr of puffs) {
          spr.destroy();
        }
        this.sporeCloudSprites.delete(id);
      }
    }
  }

  private syncDelayedBlasts(teleG: Phaser.GameObjects.Graphics, state: GameState): void {
    const isNeon = getFloorBiome(state.floor, state.utcDate).monsters === 'neon';
    for (let i = 0; i < this.blastPool.length; i += 1) {
      const spr = this.blastPool[i];
      const blast = state.delayedBlasts[i];
      if (!spr) continue;
      if (!blast) {
        spr.setVisible(false);
        continue;
      }

      const progress = 1 - blast.timer / blast.maxTimer;
      const stroke = blast.friendly
        ? 0xe6a82e
        : blast.kind === 'ice_mortar' || blast.kind === 'icicle'
          ? 0x9edbf7
          : blast.kind === 'spore_pod'
            ? 0x4eab5b
            : blast.kind === 'arcane_rune'
              ? isNeon
                ? 0xffe047
                : 0xd896ff
              : blast.kind === 'arrow_rain' || blast.kind === 'rock_impact'
                ? 0xd49562
                : 0xe04f44;
      if (blast.maxTimer <= 0.02) {
        // Lob impacts resolve instantly; their warning marker was drawn during the flight.
        spr.setVisible(false);
        continue;
      }
      const showGroundTarget =
        blast.kind === 'arrow_rain' ||
        blast.kind === 'icicle' ||
        blast.kind === 'ice_mortar' ||
        blast.kind === 'arcane_rune' ||
        blast.kind === 'tank_shell';
      this.drawBlastDecor(teleG, blast, progress, state.elapsedTime, isNeon);
      if (showGroundTarget) {
        const bracketAlpha = blast.friendly
          ? 0.52
          : blast.kind === 'arcane_rune'
            ? isNeon
              ? 0.9
              : 0.84
            : 0.72;
        drawPixelBrackets(
          teleG,
          blast.x,
          blast.y,
          Math.round(blast.radius * 0.72),
          12,
          stroke,
          bracketAlpha,
        );
        teleG.fillStyle(stroke, isNeon && blast.kind === 'arcane_rune' ? 0.95 : 0.85);
        teleG.fillRect(snapPx(blast.x) - 1, snapPx(blast.y) - 4, 3, 9);
        teleG.fillRect(snapPx(blast.x) - 4, snapPx(blast.y) - 1, 9, 3);
      }

      spr.setRotation(0);
      if (blast.kind === 'decoy_mine') {
        spr
          .setTexture('dungeon', 'barrel_tnt')
          .setScale(PIXEL_SCALE)
          .setPosition(blast.x, blast.y)
          .setAlpha(1)
          .clearTint()
          .setVisible(true);
      } else if (blast.kind === 'spore_pod') {
        spr
          .setTexture('fx', `spore_pod_${Math.floor(state.elapsedTime * 6) % 2}`)
          .setScale(PIXEL_SCALE)
          .setPosition(blast.x, blast.y)
          .setAlpha(0.92)
          .clearTint()
          .setVisible(true);
      } else if (blast.kind === 'barrel_blast') {
        const swell = CELL_SIZE * (1 + 0.26 * progress);
        spr
          .setTexture('dungeon', 'barrel_tnt')
          .setDisplaySize(swell, swell * (1 - 0.08 * progress))
          .setPosition(blast.x, blast.y)
          .setAlpha(1)
          .setVisible(true);
        if (Math.floor(progress * 10) % 2 === 0) {
          spr.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
        } else {
          spr.setTint(0xf0853a).setTintMode(Phaser.TintModes.MULTIPLY);
        }
      } else if (blast.kind === 'sapper_bomb') {
        const fizz = Math.floor(state.elapsedTime * (8 + 10 * progress)) % 2;
        spr
          .setTexture('fx', `bomb_${fizz}`)
          .setScale(PIXEL_SCALE * (1 + 0.12 * progress))
          .setPosition(blast.x, blast.y)
          .setAlpha(1)
          .clearTint()
          .setVisible(true);
      } else if (blast.kind === 'phantom_echo') {
        const weapon = getWeapon(state.player.weaponId);
        spr
          .setTexture('dungeon', weapon.sprite)
          .setScale(2.75 * (1 + 0.14 * progress))
          .setPosition(blast.x, blast.y)
          .setRotation((progress - 0.5) * 1.1)
          .setAlpha(0.78)
          .setTint(0xc084fc)
          .setTintMode(Phaser.TintModes.MULTIPLY)
          .setVisible(true);
      } else {
        spr.clearTint().setVisible(false);
      }
    }
  }

  /** Pixel-art warnings for ground attacks (runes, arrow rain, icicles). */
  private drawBlastDecor(
    g: Phaser.GameObjects.Graphics,
    blast: GameState['delayedBlasts'][number],
    progress: number,
    time: number,
    isNeon = false,
  ): void {
    const cx = snapPx(blast.x);
    const cy = snapPx(blast.y);
    if (blast.kind === 'arcane_rune') {
      const spin = time * 3;
      const pipCol = isNeon ? 0xfff5b8 : 0xe9d5ff;
      for (let i = 0; i < 4; i += 1) {
        const a = spin + (i * Math.PI) / 2;
        const r = blast.radius * 0.55;
        const px = snapPx(cx + Math.cos(a) * r);
        const py = snapPx(cy + Math.sin(a) * r);
        g.fillStyle(pipCol, 0.65 + 0.35 * progress);
        g.fillRect(px - 3, py - 3, 6, 6);
        if (isNeon) {
          g.fillStyle(0xffffff, 0.85);
          g.fillRect(px - 1, py - 1, 2, 2);
        }
      }
    } else if (blast.kind === 'arrow_rain' || blast.kind === 'icicle') {
      if (progress < 0.55) return;
      const fall = (progress - 0.55) / 0.45;
      const count = blast.kind === 'arrow_rain' ? 5 : 1;
      for (let i = 0; i < count; i += 1) {
        const ox = count === 1 ? 0 : Math.cos(i * 2.4) * blast.radius * 0.55;
        const oy = count === 1 ? 0 : Math.sin(i * 2.4) * blast.radius * 0.4;
        const x = snapPx(cx + ox);
        const y = snapPx(cy + oy - (1 - fall) * 150);
        if (blast.kind === 'arrow_rain') {
          g.fillStyle(0x8c5236, 1);
          g.fillRect(x - 1, y - 18, 3, 15);
          g.fillStyle(0xf2efe4, 1);
          g.fillRect(x - 3, y - 3, 6, 6);
        } else {
          g.fillStyle(0x14131a, 1);
          g.fillRect(x - 6, y - 24, 12, 21);
          g.fillStyle(0x9edbf7, 1);
          g.fillRect(x - 3, y - 21, 6, 18);
          g.fillStyle(0xf2efe4, 1);
          g.fillRect(x - 3, y - 6, 3, 6);
        }
      }
    }
  }

  /** Thrown bombs, shells, spore pods, snowballs and boulders flying in an arc. */
  private syncLobs(shadowG: Phaser.GameObjects.Graphics, teleG: Phaser.GameObjects.Graphics, state: GameState): void {
    const active = new Set<number>();
    for (const lob of state.lobs) {
      active.add(lob.id);
      const u = Math.max(0, Math.min(1, lob.timer / Math.max(0.01, lob.duration)));
      const gx = lob.sx + (lob.tx - lob.sx) * u;
      const gy = lob.sy + (lob.ty - lob.sy) * u;
      const lift = lob.peak * 4 * u * (1 - u);
      const prefix =
        lob.kind === 'bomb'
          ? 'bomb'
          : lob.kind === 'shell'
            ? 'shell'
            : lob.kind === 'spore_pod'
              ? 'spore_pod'
              : lob.kind === 'snowball'
                ? 'snowball'
                : 'rock';
      let spr = this.lobSprites.get(lob.id);
      if (!spr) {
        spr = this.add.sprite(gx, gy, 'fx', `${prefix}_0`).setScale(PIXEL_SCALE).setDepth(17);
        spr.play(`fx_${prefix}`);
        this.lobSprites.set(lob.id, spr);
      }
      if (lob.kind === 'shell') {
        const ltx = snapPx(lob.tx);
        const lty = snapPx(lob.ty);
        teleG.fillStyle(0xe04f44, 0.85);
        teleG.fillRect(ltx - 6, lty - 6, 3, 3);
        teleG.fillRect(ltx + 3, lty - 6, 3, 3);
        teleG.fillRect(ltx - 6, lty + 3, 3, 3);
        teleG.fillRect(ltx + 3, lty + 3, 3, 3);
      }
      drawPixelShadow(shadowG, gx, gy + 8, 9 + 4 * (1 - lift / Math.max(1, lob.peak)), 3, 0.3);
      const vx = lob.tx - lob.sx;
      const vy = lob.ty - lob.sy - lob.peak * 4 * (1 - 2 * u);
      spr
        .setPosition(this.posPx(gx), this.posPx(gy - lift))
        .setScale(this.pixelSnapMode ? PIXEL_SCALE : PIXEL_SCALE * (1 + 0.25 * (lift / Math.max(1, lob.peak))))
        .setRotation(lob.kind === 'shell' ? this.rotStep(Math.atan2(vy, vx)) : 0)
        .setVisible(true);
    }
    for (const [id, spr] of this.lobSprites.entries()) {
      if (!active.has(id)) {
        spr.destroy();
        this.lobSprites.delete(id);
      }
    }
  }

  private drawTelegraphs(teleG: Phaser.GameObjects.Graphics, state: GameState): void {
    for (const enemy of state.enemies) {
      if (enemy.dormant) continue;
      if (enemy.state === 'telegraph' && (enemy.attackKind === 'snipe' || enemy.attackKind === 'phase_strike')) {
        // Charged aim line: dotted pixels that fill in as the shot or dash locks.
        const t = 1 - enemy.stateTimer / Math.max(0.01, enemy.telegraphDuration);
        const len = enemy.attackKind === 'snipe' ? 620 : 210;
        const steps = enemy.attackKind === 'snipe' ? 40 : 18;
        const lineColor = enemy.attackKind === 'snipe' ? 0xe04f44 : 0xa770d6;
        for (let i = 2; i < steps; i += 1) {
          if (!enemy.telegraphLocked && i % 2 === 1) continue;
          const d = (i / steps) * len;
          const x = enemy.x + Math.cos(enemy.aimAngle) * d;
          const y = enemy.y + Math.sin(enemy.aimAngle) * d;
          if (x < PLAY_MIN_X || x > PLAY_MAX_X || y < PLAY_MIN_Y || y > PLAY_MAX_Y) break;
          teleG.fillStyle(lineColor, 0.25 + 0.6 * t);
          teleG.fillRect(snapPx(x) - 1, snapPx(y) - 1, 3, 3);
        }
      }
      if (
        (enemy.archetype === 'myconid' ||
          (enemy.archetype === 'boss' && enemy.bossBase === 'myconid')) &&
        enemy.state === 'telegraph' &&
        enemy.attackKind === 'spore_burst'
      ) {
        const pulse = Math.sin(state.elapsedTime * 16 + enemy.id) > 0 ? 0.9 : 0.45;
        const spread = enemy.archetype === 'boss' ? 32 : 22;
        teleG.fillStyle(0x4eab5b, pulse);
        teleG.fillRect(snapPx(enemy.x - spread) - 1, snapPx(enemy.y) - 1, 3, 3);
        teleG.fillRect(snapPx(enemy.x + spread) - 1, snapPx(enemy.y) - 1, 3, 3);
        teleG.fillRect(snapPx(enemy.x) - 1, snapPx(enemy.y - spread) - 1, 3, 3);
        teleG.fillRect(snapPx(enemy.x) - 1, snapPx(enemy.y + spread) - 1, 3, 3);
      }
    }
  }

  /** Renders crisp charge orbs, converging pinch motes, and release glints before ranged shots fire. */
  private drawProjectileTelegraphs(fxG: Phaser.GameObjects.Graphics, state: GameState): void {
    const directionalKinds = new Set([
      'arcane_bolt',
      'shoot_arrow',
      'arrow_volley',
      'imp_dart',
      'shade_fan',
      'tank_burst',
      'coin_spit',
      'shoot',
    ]);
    const radialKinds = new Set(['shade_ring', 'ember_nova', 'arcane_ring', 'boss_radial']);

    for (const enemy of state.enemies) {
      if (enemy.dormant) continue;
      const isBoss = enemy.archetype === 'boss';
      const spawnOffset = isBoss ? Math.round(enemy.radius * 0.62) : Math.round(enemy.radius * 0.78);
      const isNovaCharge = enemy.state === 'attack' && enemy.attackKind === 'blink_nova';

      if (enemy.state === 'telegraph' && directionalKinds.has(enemy.attackKind)) {
        const t = 1 - Math.max(0, Math.min(1, enemy.stateTimer / Math.max(0.01, enemy.telegraphDuration)));
        const col =
          enemy.attackKind === 'arcane_bolt' || enemy.attackKind === 'shade_fan'
            ? 0xc084fc
            : enemy.attackKind === 'shoot_arrow' || enemy.attackKind === 'arrow_volley' || enemy.attackKind === 'shoot'
              ? 0xfef08a
              : 0xfbbf24;
        const cos = Math.cos(enemy.aimAngle);
        const sin = Math.sin(enemy.aimAngle);
        const mx = snapPx(enemy.x + cos * spawnOffset);
        const my = snapPx(enemy.y + sin * spawnOffset);

        // Growing pixel charge orb anchored right where the shot leaves the sprite.
        const maxSize = isBoss ? 9 : 6;
        const orbSize = Math.max(3, Math.round(3 + (maxSize - 3) * t));
        const half = Math.floor(orbSize / 2);
        fxG.fillStyle(col, 0.5 + 0.45 * t);
        fxG.fillRect(mx - half, my - half, orbSize, orbSize);
        fxG.fillStyle(0xffffff, 0.7 + 0.3 * t);
        fxG.fillRect(mx - 1, my - 1, 3, 3);

        // 3 converging pinch motes collapsing into the charge orb to cue release timing.
        const pinchR = 18 * (1 - t);
        if (pinchR >= 2) {
          for (let i = 0; i < 3; i += 1) {
            const ang = enemy.aimAngle + ((i - 1) * Math.PI * 2) / 3 + t * 2.4;
            const px = snapPx(mx + Math.cos(ang) * pinchR);
            const py = snapPx(my + Math.sin(ang) * pinchR);
            fxG.fillStyle(i === 1 ? 0xffffff : col, 0.7 + 0.3 * t);
            fxG.fillRect(px - 1, py - 1, 3, 3);
          }
        }

        // Imminent-release star cross + two short forward aim pips right before firing.
        if (t > 0.68) {
          const flash = ((t - 0.68) / 0.32) * 0.95;
          const arm = isBoss ? 8 : 6;
          fxG.fillStyle(0xffffff, Math.min(1, flash));
          fxG.fillRect(mx - arm, my - 1, arm * 2 + 1, 2);
          fxG.fillRect(mx - 1, my - arm, 2, arm * 2 + 1);
          for (const distAhead of [10, 20]) {
            const ax = snapPx(mx + cos * distAhead);
            const ay = snapPx(my + sin * distAhead);
            fxG.fillStyle(col, 0.85);
            fxG.fillRect(ax - 1, ay - 1, 3, 3);
          }
        }
      } else if (isNovaCharge || (enemy.state === 'telegraph' && radialKinds.has(enemy.attackKind))) {
        const dur = isNovaCharge ? 0.5 : Math.max(0.01, enemy.telegraphDuration);
        const t = 1 - Math.max(0, Math.min(1, enemy.stateTimer / dur));
        const col =
          enemy.attackKind === 'ember_nova'
            ? 0xfbbf24
            : enemy.attackKind === 'boss_radial'
              ? 0x4eab5b
              : 0xc084fc;
        const cx = snapPx(enemy.x);
        const cy = snapPx(enemy.y);
        const collapseR = spawnOffset + 24 * (1 - t);

        // 8 rotating converging sparks around the boss collapsing inward until the nova fires.
        for (let i = 0; i < 8; i += 1) {
          const ang = (i * Math.PI) / 4 + t * 1.8;
          const sx = snapPx(cx + Math.cos(ang) * collapseR);
          const sy = snapPx(cy + Math.sin(ang) * collapseR);
          fxG.fillStyle(i % 2 === 0 ? 0xffffff : col, 0.55 + 0.45 * t);
          fxG.fillRect(sx - 1, sy - 1, 3, 3);
        }

        if (t > 0.7) {
          const arm = isBoss ? 10 : 7;
          fxG.fillStyle(0xffffff, 0.9);
          fxG.fillRect(cx - arm, cy - 1, arm * 2 + 1, 2);
          fxG.fillRect(cx - 1, cy - arm, 2, arm * 2 + 1);
        }
      }
    }
  }

  private syncAfterimages(state: GameState): void {
    const heroAsset = getHeroAsset(state.player.costume);
    const facingLeft = state.player.facingX < -0.1;
    for (let i = 0; i < this.afterimagePool.length; i += 1) {
      const spr = this.afterimagePool[i];
      const img = state.afterimages[i];
      if (!spr) continue;
      if (!img) {
        spr.setVisible(false);
        continue;
      }
      const alpha = Math.max(0, img.ttl / img.maxTtl) * 0.48;
      spr
        .setTexture(heroAsset.texture, `${heroAsset.prefix}_dash_0`)
        .setPosition(this.posPx(img.x), this.posPx(img.y))
        .setDepth(yDepth(img.y + 16) - 0.05)
        .setFlipX(facingLeft)
        .setTint(hexNum(img.color))
        .setAlpha(alpha)
        .setVisible(true);
    }
  }

  private syncEnemies(
    shadowG: Phaser.GameObjects.Graphics,
    fxG: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    const activeIds = new Set<number>();
    const themeKey = getFloorBiome(state.floor, state.utcDate).monsters;
    const dur = Math.max(0.01, state.roomTransitionDuration);
    const doorProgress =
      state.roomTransitionTimer > 0 && state.roomTransitionKind === 'door' && !this.prefersReducedMotion()
        ? Math.max(0, Math.min(1, 1 - state.roomTransitionTimer / dur))
        : 1;
    const hideEnemies = doorProgress < 0.7;

    for (const enemy of state.enemies) {
      activeIds.add(enemy.id);
      let spr = this.enemySprites.get(enemy.id);
      if (!spr) {
        const startAsset = this.getEnemyAsset(enemy, themeKey);
        spr = this.add.sprite(enemy.x, enemy.y, startAsset.texture, startAsset.frame).setDepth(10);
        this.enemySprites.set(enemy.id, spr);
      }

      if (hideEnemies) {
        spr.setVisible(false);
        continue;
      }

      spr.setVisible(true);
      if (enemy.dormant) {
        // A Mimic in disguise looks exactly like a closed treasure chest.
        drawPixelShadow(shadowG, enemy.x, enemy.y + 24, 24, 6, 0.38);
        spr.anims.stop();
        spr
          .setTexture('fx', 'chest_closed')
          .setDepth(yDepth(enemy.y + 20))
          .setPosition(enemy.x, enemy.y)
          .setRotation(0)
          .setAlpha(1)
          .setFlipX(false)
          .setScale(CELL_SIZE / 16)
          .clearTint();
        continue;
      }
      let popMult = 1;
      if (doorProgress < 1) {
        const u = (doorProgress - 0.7) / 0.3;
        popMult = u < 0.6 ? 0.15 + (u / 0.6) * 1.03 : 1.18 - ((u - 0.6) / 0.4) * 0.18;
        if (!this.transitionPoppedEnemyIds.has(enemy.id)) {
          this.transitionPoppedEnemyIds.add(enemy.id);
          this.spawnBoom(enemy.x, enemy.y, 1.9);
        }
      }

      const scale = this.getEnemyScale(enemy) * popMult;
      const themedMob = this.useThemedMobSprite(enemy, themeKey);
      const skin = themedMob ? null : this.getEnemySkin(enemy);
      const isMimicWake = skin === 'mimic' && enemy.state === 'spawning';
      const isBossLeapTelegraph =
        enemy.archetype === 'boss' &&
        enemy.attackKind === 'boss_leap' &&
        enemy.state === 'telegraph';
      const isBossLeapAir =
        enemy.archetype === 'boss' &&
        enemy.attackKind === 'boss_leap' &&
        enemy.state === 'attack' &&
        enemy.leapZ > 0;
      const heightRatio = Math.max(0, Math.min(1, enemy.leapZ / 135));
      const fading = enemy.state === 'telegraph' && enemy.attackKind === 'blink_nova';
      const alpha = isMimicWake
        ? 1
        : enemy.state === 'spawning'
          ? 0.45
          : fading
            ? Math.max(0.12, enemy.stateTimer / Math.max(0.01, enemy.telegraphDuration))
            : 1;
      const fx = this.updateEnemyFx(enemy, state);
      const inState = this.fxClock - fx.stateStartedAt;
      const pose = isMimicWake
        ? {
            sx: 1,
            sy: 1,
            rot: 0,
            ox: inState > 0.14 ? Math.sin(state.elapsedTime * 60 + enemy.id) * 1.8 : 0,
            oy: 0,
            charge: 0,
          }
        : computeEnemyPose(enemy, fx, inState, state.elapsedTime);
      const colors = ENEMY_COLORS[enemy.archetype];
      const airborne = Math.min(0, pose.oy);

      if (!isBossLeapAir && (!isMimicWake || inState >= 0.25)) {
        drawPixelShadow(
          shadowG,
          enemy.x,
          enemy.y + enemy.radius * 0.72,
          enemy.radius * 0.92 * popMult,
          Math.max(5, enemy.radius * 0.34 * popMult),
          0.36,
        );
      }

      if (isBossLeapAir) {
        const shadowMult = 1 - 0.34 * heightRatio;
        const shadowAlpha = 0.4 * (1 - 0.32 * heightRatio);
        drawPixelShadow(
          shadowG,
          enemy.x,
          enemy.y + enemy.radius * 0.78,
          enemy.radius * 1.05 * popMult * shadowMult * (1 + airborne / 110),
          Math.max(6, enemy.radius * 0.36 * popMult * shadowMult * (1 + airborne / 110)),
          shadowAlpha,
        );
      }

      let scaleX = scale;
      let scaleY = scale;
      let crouchY = 0;
      if (isBossLeapTelegraph) {
        const chargeT =
          1 - Math.max(0, enemy.stateTimer / Math.max(0.01, enemy.telegraphDuration));
        scaleX = scale * (1 + 0.18 * chargeT);
        scaleY = scale * (1 - 0.16 * chargeT);
        crouchY = 5 * chargeT;
      } else if (isBossLeapAir) {
        const airBoost = 1 + 0.58 * heightRatio;
        scaleX = scale * airBoost;
        scaleY = scale * airBoost;
      }

      const bobY =
        enemy.archetype === 'shade' ? Math.sin(state.elapsedTime * 6 + enemy.id) * 3 : 0;
      const ex = this.posPx(enemy.x + (this.pixelSnapMode ? 0 : pose.ox));
      const ey = this.posPx(enemy.y - enemy.leapZ + crouchY + bobY + (this.pixelSnapMode ? 0 : pose.oy));
      spr
        .setDepth(isBossLeapAir ? 18 : yDepth(enemy.y + enemy.radius * 0.75))
        .setPosition(ex, ey)
        .setScale(
          this.pixelSnapMode ? scale : scaleX * pose.sx,
          this.pixelSnapMode ? scale : scaleY * pose.sy,
        )
        .setRotation(this.pixelSnapMode ? 0 : pose.rot)
        .setAlpha(alpha)
        .setFlipX(state.player.x < enemy.x);

      const animKey = this.pickEnemyAnim(enemy, themeKey, fx.lastAttackKind, inState);
      spr.anims.timeScale = isBossLeapTelegraph ? 1.85 : isBossLeapAir ? 1.35 : 1;
      spr.play(animKey, true);

      if (enemy.hitFlashTimer > 0) {
        spr.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
      } else if (pose.charge > 0.75 && Math.sin(state.elapsedTime * 12) > 0) {
        const pulseColor = enemy.archetype === 'myconid' ? 0x96db6e : 0xe04f44;
        spr.setTint(pulseColor).setTintMode(Phaser.TintModes.MULTIPLY);
      } else if (enemy.archetype === 'shade' && !themedMob && enemy.state === 'telegraph') {
        spr.setTint(0xa770d6).setTintMode(Phaser.TintModes.MULTIPLY);
      } else {
        spr.clearTint();
      }

      this.spawnEnemyStateFx(enemy, fx, colors);

      if (enemy.state === 'staggered') {
        // Dizzy stars circling the head.
        for (let i = 0; i < 3; i += 1) {
          const a = state.elapsedTime * 5 + (i * Math.PI * 2) / 3;
          drawStar(
            fxG,
            enemy.x + Math.cos(a) * enemy.radius * 0.9,
            enemy.y - enemy.radius - 10 + Math.sin(a) * 4,
            4,
            i === 1 ? 0x9edbf7 : 0xf7df86,
            0.95,
          );
        }
      }
    }

    for (const id of this.enemyFx.keys()) {
      if (!activeIds.has(id)) this.enemyFx.delete(id);
    }

    for (const [id, spr] of this.enemySprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.enemySprites.delete(id);
      }
    }
  }

  private playerPalette(state: GameState): WeaponPalette {
    return WEAPON_PALETTES[state.player.weaponId] ?? WEAPON_PALETTES.longsword;
  }

  /** Track per-monster state changes and hits (client-side) for poses and effects. */
  private updateEnemyFx(enemy: EnemyEntity, state: GameState): EnemyFxState {
    let fx = this.enemyFx.get(enemy.id);
    if (!fx) {
      fx = {
        lastState: enemy.state,
        lastAttackKind: enemy.attackKind,
        stateStartedAt: this.fxClock,
        prevHp: enemy.hp,
        hitT: 0,
        hitDirX: 0,
        hitDirY: 0,
        trailCd: 0,
      };
      this.enemyFx.set(enemy.id, fx);
    }
    const colors = ENEMY_COLORS[enemy.archetype];
    if (enemy.state !== fx.lastState) {
      const wasLeap = fx.lastState === 'attack' && fx.lastAttackKind === 'boss_leap';
      if (wasLeap) {
        // Landing impact sparks.
        this.fxParticles.burst(enemy.x, enemy.y + enemy.radius * 0.6, [colors.main, colors.hot, 0xffffff], 18, 300, { shape: 'spark', ttl: 0.4 });
      }
      fx.lastState = enemy.state;
      fx.stateStartedAt = this.fxClock;
      if (enemy.state === 'attack') this.spawnAttackStartFx(enemy, colors);
    }
    if (enemy.attackKind !== 'none') fx.lastAttackKind = enemy.attackKind;

    if (enemy.hp < fx.prevHp - 0.5) {
      const dx = enemy.x - state.player.x;
      const dy = enemy.y - state.player.y;
      const d = Math.max(1, Math.hypot(dx, dy));
      fx.hitT = HIT_REACT_TIME;
      fx.hitDirX = dx / d;
      fx.hitDirY = dy / d;
      this.spawnHitFx(enemy, fx.hitDirX, fx.hitDirY, this.playerPalette(state));
    }
    fx.prevHp = enemy.hp;
    fx.hitT = Math.max(0, fx.hitT - this.frameDt);
    return fx;
  }

  private spawnHitFx(enemy: EnemyEntity, dirX: number, dirY: number, pal: WeaponPalette): void {
    if (this.prefersReducedMotion()) return;
    const colors = ENEMY_COLORS[enemy.archetype];
    const angle = Math.atan2(dirY, dirX);
    // Weapon-coloured sparks spraying away from the hit.
    this.fxParticles.burst(enemy.x, enemy.y, pal.sparks, 10, 340, { shape: 'spark', angle, spread: 1.8, ttl: 0.3, size: 3 });
    // Bits of the monster's own colour.
    this.fxParticles.burst(enemy.x, enemy.y, [colors.main, colors.hot], 6, 180, { size: 4, ttl: 0.45, gravity: 420, angle, spread: 2.4 });
  }

  private spawnAttackStartFx(enemy: EnemyEntity, colors: { main: number; hot: number }): void {
    if (this.prefersReducedMotion()) return;
    const kind = enemy.attackKind;
    const aimX = Math.cos(enemy.aimAngle);
    const aimY = Math.sin(enemy.aimAngle);
    const behindAngle = enemy.aimAngle + Math.PI;
    if (kind === 'lunge' || kind === 'charge' || kind === 'ricochet_charge' || kind === 'phase_strike') {
      this.fxParticles.burst(enemy.x - aimX * enemy.radius, enemy.y - aimY * enemy.radius + enemy.radius * 0.5, [colors.main, 0xe7d8c5], 8, 200, { angle: behindAngle, spread: 1.4, ttl: 0.4, size: 4 });
    } else if (kind === 'boss_radial') {
      this.fxParticles.burst(enemy.x, enemy.y, [colors.main, colors.hot, 0xffffff], 20, 360, { shape: 'spark', ttl: 0.45 });
    } else if (kind === 'boss_leap' || kind === 'drop_bomb') {
      this.fxParticles.burst(enemy.x, enemy.y + enemy.radius * 0.7, [0xe7d8c5, colors.main], 10, 160, { ttl: 0.4, size: 4 });
    } else {
      // Casting / firing: a muzzle flash aligned with projectile spawn offset.
      const spawnOffset =
        enemy.archetype === 'boss' ? enemy.radius * 0.62 : enemy.radius * 0.78;
      const mx = enemy.x + aimX * spawnOffset;
      const my = enemy.y + aimY * spawnOffset;
      this.fxParticles.burst(mx, my, [colors.hot, colors.main, 0xffffff], 10, 300, { shape: 'spark', angle: enemy.aimAngle, spread: 0.9, ttl: 0.25 });
    }
  }

  /** Continuous effects while a monster winds up or dashes. */
  private spawnEnemyStateFx(enemy: EnemyEntity, fx: EnemyFxState, colors: { main: number; hot: number }): void {
    if (this.prefersReducedMotion() || this.frameDt <= 0) return;
    fx.trailCd -= this.frameDt;
    if (fx.trailCd > 0) return;
    const charging =
      enemy.state === 'telegraph' ||
      (enemy.state === 'attack' && enemy.attackKind === 'blink_nova');
    if (charging) {
      // Energy gathering inward.
      fx.trailCd = 0.06;
      const a = Math.random() * Math.PI * 2;
      const r = enemy.radius * 2.2;
      this.fxParticles.add({
        x: enemy.x + Math.cos(a) * r,
        y: enemy.y + Math.sin(a) * r,
        vx: -Math.cos(a) * r * 4,
        vy: -Math.sin(a) * r * 4,
        color: Math.random() < 0.5 ? colors.hot : colors.main,
        size: 3,
        ttl: 0.22,
        drag: 0,
      });
    } else if (enemy.state === 'attack') {
      const kind = fx.lastAttackKind;
      if (kind === 'lunge' || kind === 'charge' || kind === 'ricochet_charge' || kind === 'phase_strike') {
        // Speed trail behind the dash.
        fx.trailCd = 0.025;
        const aimX = Math.cos(enemy.aimAngle);
        const aimY = Math.sin(enemy.aimAngle);
        const side = (Math.random() - 0.5) * enemy.radius * 1.4;
        this.fxParticles.add({
          x: enemy.x - aimX * enemy.radius + -aimY * side,
          y: enemy.y - aimY * enemy.radius + aimX * side,
          vx: -aimX * 220,
          vy: -aimY * 220,
          color: Math.random() < 0.6 ? colors.main : colors.hot,
          shape: 'spark',
          size: 3,
          ttl: 0.22,
        });
      } else if (kind === 'shade_fan') {
        fx.trailCd = 0.05;
        this.fxParticles.burst(enemy.x, enemy.y, [colors.main, colors.hot], 2, 120, { ttl: 0.3, size: 3 });
      }
    }
  }

  /** Weapon-coloured sparks along the swing arc (melee) or a muzzle flash (ranged). */
  private spawnSwingBurst(state: GameState): void {
    const p = state.player;
    const w = getWeapon(p.weaponId);
    const pal =
      (p.relics.rift_cleave ?? 0) > 0 && p.swingCount % 3 === 0
        ? GOLD_PALETTE
        : this.playerPalette(state);
    const angle = p.attackAngle;
    if (w.style === 'melee') {
      const arc = (Math.max(1, w.arcDeg) * Math.PI) / 180;
      const sign = p.swingCount % 2 === 1 ? 1 : -1;
      const n = w.id === 'hammer' ? 16 : 11;
      for (let i = 0; i < n; i += 1) {
        const u = i / (n - 1) - 0.5;
        const a = angle + sign * u * arc;
        const r = w.range * (0.65 + Math.random() * 0.3);
        const tang = a + sign * Math.PI * 0.5;
        const spd = 120 + Math.random() * 160;
        this.fxParticles.add({
          x: p.x + Math.cos(a) * r,
          y: p.y + Math.sin(a) * r,
          vx: Math.cos(tang) * spd + Math.cos(a) * 40,
          vy: Math.sin(tang) * spd + Math.sin(a) * 40,
          color: pal.sparks[i % pal.sparks.length] ?? pal.main,
          shape: i % 3 === 0 ? 'spark' : 'dot',
          size: w.id === 'hammer' ? 4 : 3,
          ttl: 0.28,
        });
      }
    } else {
      const mx = p.x + Math.cos(angle) * 24;
      const my = p.y + Math.sin(angle) * 24;
      this.fxParticles.burst(mx, my, pal.sparks, 10, 300, { shape: 'spark', angle, spread: 1.0, ttl: 0.22 });
    }
  }

  /** Sparse projectile trails: clean sky tones for friendly shots, warm ember for enemy orbs/darts. */
  private spawnProjectileTrails(state: GameState): void {
    if (this.prefersReducedMotion() || this.frameDt <= 0) return;
    for (const proj of state.projectiles) {
      if (proj.kind === 'arrow') continue;
      if (Math.random() > 0.15) continue;
      let colors: number[];
      if (!proj.friendly) colors = proj.kind === 'ember' ? [0xf0853a, 0xf7df86] : [0xf0853a, 0xf7df86, 0xe04f44];
      else if (proj.kind === 'lance') colors = WEAPON_PALETTES.arcane_lance.sparks;
      else if (proj.kind === 'bolt') colors = WEAPON_PALETTES.scatter_staff.sparks;
      else if (proj.kind === 'rift_wave') colors = [0xfbbf24, 0xfde68a, 0xfffbeb];
      else colors = [0x9edbf7, 0xf2efe4];
      this.fxParticles.add({
        x: proj.x + (Math.random() - 0.5) * 4,
        y: proj.y + (Math.random() - 0.5) * 4,
        vx: -proj.vx * 0.08,
        vy: -proj.vy * 0.08,
        color: colors[Math.floor(Math.random() * colors.length)] ?? 0xf2efe4,
        size: proj.kind === 'lance' ? 3 : 2,
        ttl: 0.18,
      });
    }
  }

  private useThemedMobSprite(enemy: EnemyEntity, themeKey: ThemeKey | undefined): boolean {
    if (enemy.archetype === 'boss') return false;
    return Boolean(
      themeKey &&
        !enemy.mimic &&
        THEMED_MOB_WORLDS.has(themeKey) &&
        CORE_THEMED_ROLES.has(enemy.archetype),
    );
  }

  /** The world whose themed monster variants to use (none on the Keep). */
  private themedWorld(themeKey: ThemeKey | undefined): ThemeKey | null {
    return themeKey && THEMED_VARIANT_WORLDS.has(themeKey) ? themeKey : null;
  }

  /** Biome-matched doorway sprites for the 6 themed worlds, dungeon wooden/iron gates for the Keep. */
  private getDoorSpec(themeKey: ThemeKey | undefined): {
    texture: 'dungeon' | 'doors';
    openL: string;
    openR: string;
    closedL: string;
    closedR: string;
  } {
    const world = this.themedWorld(themeKey);
    if (world) {
      return {
        texture: 'doors',
        openL: `${world}_door_open_l`,
        openR: `${world}_door_open_r`,
        closedL: `${world}_door_closed_l`,
        closedR: `${world}_door_closed_r`,
      };
    }
    return {
      texture: 'dungeon',
      openL: 'tile_022',
      openR: 'tile_023',
      closedL: 'tile_046',
      closedR: 'tile_047',
    };
  }

  private getEnemySkin(enemy: EnemyEntity): MonsterSkin {
    if (enemy.archetype === 'boss') {
      const base = enemy.bossBase ?? 'shooter';
      switch (base) {
        case 'chaser':
          return enemy.bossVariant === 1 ? 'mimic' : 'slime';
        case 'shooter':
          return 'mage';
        case 'charger':
          return enemy.bossVariant === 1 ? 'golem' : 'brute';
        case 'elite_charger':
          return 'warden';
        case 'shade':
          return 'shade';
        case 'yeti':
          return 'yeti';
        case 'bomber':
          return 'sapper';
        case 'mortar_tank':
          return 'tank';
        case 'stampede':
          return 'bull';
        case 'myconid':
          return 'myconid';
        case 'imp':
          return 'imp';
        case 'archer':
          return 'archer';
      }
    }
    const idx = Math.abs(enemy.id);
    switch (enemy.archetype) {
      case 'chaser':
        return enemy.mimic ? 'mimic' : 'slime';
      case 'shooter':
        return SHOOTER_SKINS[idx % SHOOTER_SKINS.length]!;
      case 'charger':
        return CHARGER_SKINS[idx % CHARGER_SKINS.length]!;
      case 'elite_charger':
        return 'warden';
      case 'shade':
        return 'shade';
      case 'yeti':
        return 'yeti';
      case 'bomber':
        return 'sapper';
      case 'mortar_tank':
        return 'tank';
      case 'stampede':
        return 'bull';
      case 'myconid':
        return 'myconid';
      case 'imp':
        return 'imp';
      case 'archer':
        return 'archer';
    }
  }

  private getEnemyAsset(
    enemy: EnemyEntity,
    themeKey: ThemeKey | undefined,
  ): {
    texture: 'monsters' | 'monsters_themed' | 'bosses' | 'bosses_themed' | 'fx' | ThemeKey;
    frame: string;
  } {
    if (enemy.dormant) return { texture: 'fx', frame: 'chest_closed' };
    if (enemy.archetype === 'boss') {
      const bossSkin = this.getEnemySkin(enemy);
      const world = bossSkin === 'mimic' ? null : this.themedWorld(themeKey);
      if (world) return { texture: 'bosses_themed', frame: `tboss_${world}_${bossSkin}_idle_0` };
      return { texture: 'bosses', frame: `boss_${bossSkin}_idle_0` };
    }
    if (this.useThemedMobSprite(enemy, themeKey) && themeKey) {
      return { texture: themeKey, frame: `${THEME_ROLE_FOR[enemy.archetype]}_idle_0` };
    }
    const skin = this.getEnemySkin(enemy);
    if (skin === 'mimic') {
      return {
        texture: 'monsters',
        frame: enemy.state === 'spawning' ? 'mimic_wake_0' : 'mimic_idle_0',
      };
    }
    const world = this.themedWorld(themeKey);
    if (world) return { texture: 'monsters_themed', frame: `${world}_${skin}_idle_0` };
    return { texture: 'monsters', frame: `${skin}_idle_0` };
  }

  private getEnemyScale(_enemy: EnemyEntity): number {
    return PIXEL_SCALE;
  }

  private pickEnemyAnim(
    enemy: EnemyEntity,
    themeKey?: ThemeKey,
    lastAttackKind?: string,
    inState = 0,
  ): string {
    if (enemy.archetype === 'boss') {
      const bossSkin = this.getEnemySkin(enemy);
      const world = bossSkin === 'mimic' ? null : this.themedWorld(themeKey);
      const base = world ? `tboss_${world}_${bossSkin}` : `boss_${bossSkin}`;
      if (bossSkin === 'slime') {
        if (enemy.attackKind === 'boss_leap' && enemy.state === 'telegraph') {
          return `${base}_crouch`;
        }
        if (enemy.leapZ > 0) {
          const u = 1 - Math.max(0, enemy.stateTimer) / Math.max(0.01, enemy.leapDuration);
          return u < 0.55 ? `${base}_air_up` : `${base}_air_down`;
        }
        if (enemy.state === 'recover' && lastAttackKind === 'boss_leap' && inState < 0.22) {
          return `${base}_splat`;
        }
      }
      if (enemy.attackKind === 'boss_leap') {
        if (enemy.state === 'telegraph') return `${base}_run`;
        if (enemy.state === 'attack') {
          const u = 1 - Math.max(0, enemy.stateTimer) / Math.max(0.01, enemy.leapDuration);
          return u < 0.55 ? `${base}_run` : `${base}_attack`;
        }
      }
      if (enemy.state === 'telegraph' || enemy.state === 'attack') return `${base}_attack`;
      return enemy.state === 'chase' ? `${base}_run` : `${base}_idle`;
    }
    if (this.useThemedMobSprite(enemy, themeKey) && themeKey) {
      const base = `${themeKey}_${THEME_ROLE_FOR[enemy.archetype]}`;
      if (enemy.state === 'telegraph' || enemy.state === 'attack') return `${base}_attack`;
      return enemy.state === 'chase' ? `${base}_run` : `${base}_idle`;
    }
    const skin = this.getEnemySkin(enemy);
    if (skin === 'mimic' && enemy.state === 'spawning') {
      return 'monster_mimic_wake';
    }
    const world = skin === 'mimic' ? null : this.themedWorld(themeKey);
    const base = world ? `tmon_${world}_${skin}` : `monster_${skin}`;
    if (enemy.attackKind === 'boss_leap') {
      if (enemy.state === 'telegraph') return `${base}_run`;
      if (enemy.state === 'attack') {
        const u = 1 - Math.max(0, enemy.stateTimer) / Math.max(0.01, enemy.leapDuration);
        return u < 0.55 ? `${base}_run` : `${base}_attack`;
      }
    }
    if (enemy.state === 'telegraph' || enemy.state === 'attack') return `${base}_attack`;
    return enemy.state === 'chase' ? `${base}_run` : `${base}_idle`;
  }

  private computeTwinDaggerStance(
    cx: number,
    cy: number,
    angle: number,
    heroDepth: number,
    walkSway: number,
  ): {
    main: { x: number; y: number; rot: number; depth: number; scale: number };
    offhand: { x: number; y: number; rot: number; depth: number; scale: number };
  } {
    const cosA = Math.cos(angle);
    const sinA = Math.sin(angle);
    const cant = 0.24 * (1 - Math.max(0, sinA));
    const facingNorth = sinA < -0.55;
    const facingSouth = sinA > 0.55;

    const mainDx = 17 + cosA * 5;
    const mainDy = sinA * 8 + walkSway;
    const mainOut = Math.atan2(sinA * 14, mainDx);
    const mainDepth = facingNorth
      ? heroDepth - 0.03
      : facingSouth
        ? heroDepth + 0.04
        : cosA >= 0
          ? heroDepth + 0.04
          : heroDepth - 0.04;

    const offDx = -17 + cosA * 5;
    const offDy = sinA * 8 - walkSway;
    const offOut = Math.atan2(sinA * 14, offDx);
    const offDepth = facingNorth
      ? heroDepth - 0.04
      : facingSouth
        ? heroDepth + 0.03
        : cosA < 0
          ? heroDepth + 0.04
          : heroDepth - 0.04;

    return {
      main: {
        x: cx + mainDx,
        y: cy + 4 + mainDy,
        rot: mainOut - cant + Math.PI / 2,
        depth: mainDepth,
        scale: 2.65,
      },
      offhand: {
        x: cx + offDx,
        y: cy + 4 + offDy,
        rot: offOut + cant + Math.PI / 2,
        depth: offDepth,
        scale: 2.65,
      },
    };
  }

  private syncPlayer(
    shadowG: Phaser.GameObjects.Graphics,
    fxG: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    const p = state.player;
    if (!this.heroSprite || !this.weaponSprite) return;

    const showHero = state.phase !== 'start';
    const dualWield = showHero && p.weaponId === 'dagger';
    this.heroSprite.setVisible(showHero);
    this.weaponSprite.setVisible(showHero);
    this.offhandWeaponSprite?.setVisible(dualWield);
    const accId = showHero ? getAccessoryId(p.cosmetic) : null;
    if (!showHero || accId === null) {
      this.hatSprite?.setVisible(false);
    }
    if (!showHero) return;

    const heroAsset = getHeroAsset(p.costume);
    const px = this.heroTransitionPos ? this.heroTransitionPos.x : p.x;
    const py = this.heroTransitionPos ? this.heroTransitionPos.y : p.y;

    drawPixelShadow(shadowG, px, py + 21, 18, 6, 0.45);

    if (state.phase === 'dying' || (state.phase === 'ended' && !state.stats.extracted)) {
      const dur = Math.max(0.01, state.deathDuration);
      const dp =
        state.phase === 'ended' ? 1 : Math.max(0, Math.min(1, 1 - state.deathTimer / dur));
      const fallDir = p.facingX < 0 ? -1 : 1;
      const facingLeft = p.facingX < -0.1;

      if (dp < 0.12) {
        const jitterX = Math.sin(dp * 165) * 3;
        const heroDepth = yDepth(p.y + 16);
        this.heroSprite
          .stop()
          .setTexture(heroAsset.texture, `${heroAsset.prefix}_idle_0`)
          .setPosition(p.x + jitterX, p.y)
          .setDepth(heroDepth)
          .setRotation(0)
          .setScale(PIXEL_SCALE, PIXEL_SCALE)
          .setAlpha(1)
          .setFlipX(facingLeft)
          .setTint(0xffffff)
          .setTintMode(Phaser.TintModes.FILL);
        if (this.hatSprite && accId !== null) {
          this.hatSprite
            .setVisible(true)
            .stop()
            .setTexture('cosmetics', `hat_${accId}_0`)
            .setPosition(p.x + jitterX, p.y)
            .setDepth(heroDepth + 0.02)
            .setRotation(0)
            .setScale(PIXEL_SCALE, PIXEL_SCALE)
            .setAlpha(1)
            .setFlipX(facingLeft)
            .setTint(0xffffff)
            .setTintMode(Phaser.TintModes.FILL);
        }
        this.weaponSprite
          .setPosition(p.x + jitterX + fallDir * 20, p.y + 3)
          .setDepth(heroDepth + 0.04)
          .setScale(dualWield ? 2.65 : 2.75)
          .setFlipX(false)
          .setRotation(fallDir * 0.25)
          .setAlpha(1)
          .setTint(0xffffff)
          .setTintMode(Phaser.TintModes.FILL);
        if (dualWield && this.offhandWeaponSprite) {
          this.offhandWeaponSprite
            .setFrame(getWeapon(p.weaponId).sprite)
            .setPosition(p.x + jitterX - fallDir * 20, p.y + 3)
            .setDepth(heroDepth - 0.04)
            .setScale(2.65)
            .setFlipX(true)
            .setRotation(-fallDir * 0.25)
            .setAlpha(1)
            .setTint(0xffffff)
            .setTintMode(Phaser.TintModes.FILL);
        }
      } else {
        const fallU = Math.min(1, (dp - 0.12) / 0.32);
        const fallEase = 1 - Math.pow(1 - fallU, 3);
        const alphaDrop = dp > 0.56 ? (dp - 0.56) / 0.44 : 0;
        const heroAlpha = 1 - 0.45 * alphaDrop;
        const weaponAlpha = 1 - 0.4 * alphaDrop;
        const heroDepth = yDepth(p.y + 16 + 8 * fallEase);

        this.heroSprite
          .stop()
          .setTexture(heroAsset.texture, `${heroAsset.prefix}_idle_0`)
          .setPosition(p.x, p.y + 8 * fallEase)
          .setDepth(heroDepth)
          .setRotation(fallDir * (Math.PI * 0.5) * fallEase)
          .setScale(PIXEL_SCALE, PIXEL_SCALE - 0.4 * fallEase)
          .setAlpha(heroAlpha)
          .setFlipX(facingLeft)
          .setTint(0xb87474)
          .setTintMode(Phaser.TintModes.MULTIPLY);

        if (this.hatSprite && accId !== null) {
          this.hatSprite
            .setVisible(true)
            .stop()
            .setTexture('cosmetics', `hat_${accId}_0`)
            .setPosition(p.x, p.y + 8 * fallEase)
            .setDepth(heroDepth + 0.02)
            .setRotation(fallDir * (Math.PI * 0.5) * fallEase)
            .setScale(PIXEL_SCALE, PIXEL_SCALE - 0.4 * fallEase)
            .setAlpha(heroAlpha)
            .setFlipX(facingLeft)
            .setTint(0xb87474)
            .setTintMode(Phaser.TintModes.MULTIPLY);
        }

        const clatterX = p.x + fallDir * (20 + 6 * fallEase);
        const clatterY = p.y + 3 + 9 * fallEase - 14 * Math.sin(fallU * Math.PI);
        this.weaponSprite
          .setPosition(clatterX, clatterY)
          .setDepth(heroDepth + 0.04)
          .setScale(dualWield ? 2.65 : 2.75)
          .setFlipX(false)
          .setRotation(fallDir * (0.25 + 1.2 * fallEase))
          .setAlpha(weaponAlpha)
          .setTint(0xb87474)
          .setTintMode(Phaser.TintModes.MULTIPLY);

        if (dualWield && this.offhandWeaponSprite) {
          const offClatterX = p.x - fallDir * (19 + 8 * fallEase);
          const offClatterY = p.y + 4 + 8 * fallEase - 11 * Math.sin(fallU * Math.PI);
          this.offhandWeaponSprite
            .setFrame(getWeapon(p.weaponId).sprite)
            .setPosition(offClatterX, offClatterY)
            .setDepth(heroDepth - 0.04)
            .setScale(2.65)
            .setFlipX(true)
            .setRotation(-fallDir * (0.3 + 1.35 * fallEase))
            .setAlpha(weaponAlpha)
            .setTint(0xb87474)
            .setTintMode(Phaser.TintModes.MULTIPLY);
        }

        if (state.phase === 'dying' && dp > 0.4 && dp < 0.78) {
          const soulT = Math.min(1, (dp - 0.4) / 0.34);
          const soulAlpha = Math.sin(soulT * Math.PI) * 0.95;
          const soulX = snapPx(p.x + Math.sin(soulT * Math.PI * 2.5) * 6);
          const soulY = snapPx(p.y - 12 - soulT * 48);
          fxG.fillStyle(0x1c1221, soulAlpha);
          fxG.fillRect(soulX - 9, soulY - 9, 18, 18);
          fxG.fillStyle(0xe0f2fe, soulAlpha);
          fxG.fillRect(soulX - 6, soulY - 6, 12, 12);
          fxG.fillStyle(0xffffff, soulAlpha);
          fxG.fillRect(soulX - 3, soulY - 3, 6, 6);
          fxG.fillStyle(0x1c1221, soulAlpha);
          fxG.fillRect(soulX - 3, soulY - 3, 3, 3);
          fxG.fillRect(soulX + 3, soulY - 3, 3, 3);
          fxG.fillStyle(0xe0f2fe, soulAlpha * 0.85);
          fxG.fillRect(soulX - 6, soulY + 12, 3, 3);
          fxG.fillRect(soulX + 3, soulY + 15, 3, 3);
        }
      }
      return;
    }

    if (this.heroTransitionPos) {
      const walkAngle = this.heroTransitionPos.angle;
      const facingLeft = walkAngle > Math.PI * 0.55 || walkAngle < -Math.PI * 0.55;
      const heroDepth = yDepth(py + 16);
      const tpx = this.posPx(px);
      const tpy = this.posPx(py);
      this.heroSprite
        .setPosition(tpx, tpy)
        .setDepth(heroDepth)
        .setRotation(0)
        .setScale(PIXEL_SCALE, PIXEL_SCALE)
        .setAlpha(1)
        .setFlipX(facingLeft)
        .clearTint()
        .play(`${heroAsset.prefix}_run`, true);
      if (this.hatSprite && accId !== null) {
        const bob = heroFrameBobPx(this.heroSprite.frame?.name ?? '') * PIXEL_SCALE;
        this.hatSprite
          .setVisible(true)
          .setPosition(tpx, this.posPx(py + bob))
          .setDepth(heroDepth + 0.02)
          .setRotation(0)
          .setScale(PIXEL_SCALE, PIXEL_SCALE)
          .setAlpha(1)
          .setFlipX(facingLeft)
          .clearTint()
          .play(`hat_${accId}`, true);
      }
      if (dualWield && this.offhandWeaponSprite) {
        const walkSway = !this.prefersReducedMotion() ? Math.sin(this.fxClock * 11) * 2.5 : 0;
        const stance = this.computeTwinDaggerStance(tpx, tpy, walkAngle, heroDepth, walkSway);
        const frame = getWeapon(p.weaponId).sprite;
        this.weaponSprite
          .setPosition(this.posPx(stance.main.x), this.posPx(stance.main.y))
          .setDepth(stance.main.depth)
          .setScale(this.pixelSnapMode ? PIXEL_SCALE : stance.main.scale)
          .setFlipX(false)
          .setAlpha(1)
          .clearTint()
          .setFrame(frame)
          .setRotation(this.rotStep(stance.main.rot));
        this.offhandWeaponSprite
          .setPosition(this.posPx(stance.offhand.x), this.posPx(stance.offhand.y))
          .setDepth(stance.offhand.depth)
          .setScale(this.pixelSnapMode ? PIXEL_SCALE : stance.offhand.scale)
          .setFlipX(true)
          .setAlpha(1)
          .clearTint()
          .setFrame(frame)
          .setRotation(this.rotStep(stance.offhand.rot));
      } else {
        this.weaponSprite
          .setPosition(
            this.posPx(tpx + Math.cos(walkAngle) * 20),
            this.posPx(tpy + Math.sin(walkAngle) * 20 + 3),
          )
          .setDepth(Math.sin(walkAngle) < -0.55 ? heroDepth - 0.02 : heroDepth + 0.04)
          .setScale(this.pixelSnapMode ? PIXEL_SCALE : 2.75)
          .setFlipX(false)
          .setAlpha(1)
          .clearTint()
          .setFrame(getWeapon(p.weaponId).sprite)
          .setRotation(this.rotStep(walkAngle + Math.PI / 2));
      }
      return;
    }

    if (p.shields > 0) {
      const sx = snapPx(px);
      const sy = snapPx(py);
      const r = snapPx(p.radius + 9);
      fxG.fillStyle(0x38bdf8, 0.82);
      fxG.fillRect(sx - r, sy - r, 9, 3);
      fxG.fillRect(sx - r, sy - r, 3, 9);
      fxG.fillRect(sx + r - 9, sy - r, 9, 3);
      fxG.fillRect(sx + r - 3, sy - r, 3, 9);
      fxG.fillRect(sx - r, sy + r - 3, 9, 3);
      fxG.fillRect(sx - r, sy + r - 9, 3, 9);
      fxG.fillRect(sx + r - 9, sy + r - 3, 9, 3);
      fxG.fillRect(sx + r - 3, sy + r - 9, 3, 9);
    }

    if (p.mirrorBubbleTimer > 0) {
      const fade = Math.max(0, Math.min(1, p.mirrorBubbleTimer / 0.28));
      const bubbleR = snapPx(p.radius + 14);
      const bx = snapPx(px);
      const by = snapPx(py);
      drawPixelBrackets(fxG, bx, by, bubbleR, 12, 0x38bdf8, 0.85 * fade);
      const gOff = snapPx(bubbleR * 0.58);
      fxG.fillStyle(0xffffff, 0.9 * fade);
      fxG.fillRect(bx - gOff, by - gOff, 6, 3);
      fxG.fillRect(bx - gOff, by - gOff, 3, 6);
      fxG.fillStyle(0x9edbf7, 0.7 * fade);
      fxG.fillRect(bx + gOff - 3, by + gOff - 3, 3, 3);
    }

    const weaponDef = getWeapon(p.weaponId);
    const animDur = Math.max(0.01, weaponDef.animDuration);
    const swingT = p.attackAnimTimer > 0 ? 1 - p.attackAnimTimer / animDur : 1;
    const sign = p.swingCount % 2 === 1 ? 1 : -1;

    let drawPx = p.x;
    let drawPy = p.y;
    let scaleX = PIXEL_SCALE;
    let scaleY = PIXEL_SCALE;
    if (!this.prefersReducedMotion()) {
      if (p.attackAnimTimer > 0) {
        const punch = Math.sin(Math.min(1, swingT * 1.35) * Math.PI);
        drawPx += Math.cos(p.attackAngle) * 6 * punch;
        drawPy += Math.sin(p.attackAngle) * 6 * punch;
        if (!this.pixelSnapMode) {
          scaleX = PIXEL_SCALE + 0.25 * punch;
          scaleY = PIXEL_SCALE - 0.2 * punch;
        }
      } else if (p.attackEndlagTimer > 0) {
        drawPx += Math.cos(p.attackAngle) * 2;
        drawPy += Math.sin(p.attackAngle) * 2;
        if (!this.pixelSnapMode) {
          scaleX = PIXEL_SCALE + 0.08;
          scaleY = PIXEL_SCALE - 0.08;
        }
      }
    }
    drawPx = this.posPx(drawPx);
    drawPy = this.posPx(drawPy);

    const moving = Math.hypot(p.vx, p.vy) > 25;
    if (moving && !this.prefersReducedMotion() && this.frameDt > 0) {
      this.heroStepDustTimer -= this.frameDt;
      if (this.heroStepDustTimer <= 0) {
        this.heroStepDustTimer = 0.18;
        this.fxParticles.add({
          x: p.x + (Math.random() - 0.5) * 8,
          y: p.y + 18,
          vx: -p.vx * 0.12 + (Math.random() - 0.5) * 18,
          vy: -p.vy * 0.08 - 8,
          color: Math.random() < 0.5 ? 0xb8a8c0 : 0x8f7a98,
          shape: 'dot',
          size: 3,
          ttl: 0.22,
        });
      }
    } else {
      this.heroStepDustTimer = 0.04;
    }
    const animSuffix = p.attackAnimTimer > 0 ? 'dash' : moving ? 'run' : 'idle';
    const facingLeft = p.facingX < -0.1;
    const heroDepth = yDepth(drawPy + 16);

    this.heroSprite
      .setPosition(drawPx, drawPy)
      .setDepth(heroDepth)
      .setRotation(0)
      .setScale(scaleX, scaleY)
      .setAlpha(1)
      .setFlipX(facingLeft)
      .play(`${heroAsset.prefix}_${animSuffix}`, true);

    if (p.hurtFlashTimer > 0) {
      this.heroSprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
    } else {
      this.heroSprite.clearTint();
    }

    if (this.hatSprite && accId !== null) {
      const bob = heroFrameBobPx(this.heroSprite.frame?.name ?? '') * scaleY;
      this.hatSprite
        .setVisible(true)
        .setPosition(drawPx, drawPy + bob)
        .setDepth(heroDepth + 0.02)
        .setRotation(0)
        .setScale(scaleX, scaleY)
        .setAlpha(1)
        .setFlipX(facingLeft)
        .play(`hat_${accId}`, true);
      if (p.hurtFlashTimer > 0) {
        this.hatSprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
      } else {
        this.hatSprite.clearTint();
      }
    }

    // Held pixel sword 3-phase swing: whip arc -> heavy endlag follow-through -> eased reset
    const baseAngle =
      p.attackAnimTimer > 0 || p.attackEndlagTimer > 0
        ? p.attackAngle
        : Math.atan2(p.facingY, p.facingX);

    if (dualWield && this.offhandWeaponSprite) {
      const walkSway =
        moving && !this.prefersReducedMotion() ? Math.sin(this.fxClock * 11) * 2.5 : 0;
      const stance = this.computeTwinDaggerStance(drawPx, drawPy, baseAngle, heroDepth, walkSway);

      const leadIsOffhand = p.swingCount % 2 === 1;
      const leadSign = leadIsOffhand ? 1 : -1;

      const buildSwingPose = (
        angle: number,
        dist: number,
        scale: number,
        isLead: boolean,
      ): { x: number; y: number; rot: number; depth: number; scale: number } => {
        const behind = Math.sin(angle) < -0.55;
        return {
          x: drawPx + Math.cos(angle) * dist,
          y: drawPy + Math.sin(angle) * dist + 3,
          rot: angle + Math.PI / 2,
          depth: behind
            ? heroDepth - (isLead ? 0.02 : 0.04)
            : heroDepth + (isLead ? 0.04 : 0.03),
          scale,
        };
      };

      let mainPose = stance.main;
      let offPose = stance.offhand;

      if (p.attackAnimTimer > 0) {
        const leadWhip = 1 - Math.pow(1 - Math.min(1, swingT / 0.55), 3);
        const leadAngle = baseAngle + leadSign * (-1.05 + leadWhip * 2.05);
        const leadDist = 20 + Math.sin(Math.min(1, swingT / 0.7) * Math.PI) * 13;
        const leadScale = 2.75 + Math.sin(Math.min(1, swingT / 0.65) * Math.PI) * 0.75;

        const followT = Math.max(0, Math.min(1, (swingT - 0.14) / 0.72));
        const followWhip = 1 - Math.pow(1 - followT, 3);
        const followAngle = baseAngle - leadSign * (-0.75 + followWhip * 1.45);
        const followDist = 18 + Math.sin(followT * Math.PI) * 8;
        const followScale = 2.6 + Math.sin(followT * Math.PI) * 0.45;

        const leadPose = buildSwingPose(leadAngle, leadDist, leadScale, true);
        const followPose = buildSwingPose(followAngle, followDist, followScale, false);
        mainPose = leadIsOffhand ? followPose : leadPose;
        offPose = leadIsOffhand ? leadPose : followPose;
      } else if (p.attackEndlagTimer > 0) {
        const leadPose = buildSwingPose(baseAngle + leadSign * 1.0, 21, 2.85, true);
        const followPose = buildSwingPose(baseAngle - leadSign * 0.7, 19, 2.65, false);
        mainPose = leadIsOffhand ? followPose : leadPose;
        offPose = leadIsOffhand ? leadPose : followPose;
      } else if (p.attackCooldown > 0) {
        const endlagDur = Math.min(
          p.attackMaxCooldown,
          weaponDef.endlag * state.modifier.attackCdMult,
        );
        const recoverSpan = Math.max(0.01, p.attackMaxCooldown - endlagDur);
        const recoverT = 1 - Math.min(1, p.attackCooldown / recoverSpan);
        const ease = recoverT * recoverT * (3 - 2 * recoverT);

        const leadEnd = buildSwingPose(baseAngle + leadSign * 1.0, 21, 2.85, true);
        const followEnd = buildSwingPose(baseAngle - leadSign * 0.7, 19, 2.65, false);
        const fromMain = leadIsOffhand ? followEnd : leadEnd;
        const fromOff = leadIsOffhand ? leadEnd : followEnd;

        const lerpPose = (
          from: { x: number; y: number; rot: number; depth: number; scale: number },
          to: { x: number; y: number; rot: number; depth: number; scale: number },
        ) => ({
          x: from.x + (to.x - from.x) * ease,
          y: from.y + (to.y - from.y) * ease,
          rot: from.rot + Phaser.Math.Angle.Wrap(to.rot - from.rot) * ease,
          depth: ease < 0.5 ? from.depth : to.depth,
          scale: from.scale + (to.scale - from.scale) * ease,
        });

        mainPose = lerpPose(fromMain, stance.main);
        offPose = lerpPose(fromOff, stance.offhand);
      }

      this.weaponSprite
        .setPosition(this.posPx(mainPose.x), this.posPx(mainPose.y))
        .setDepth(mainPose.depth)
        .setScale(this.pixelSnapMode ? PIXEL_SCALE : mainPose.scale)
        .setFlipX(false)
        .setAlpha(1)
        .setFrame(weaponDef.sprite)
        .setRotation(this.rotStep(mainPose.rot));

      this.offhandWeaponSprite
        .setPosition(this.posPx(offPose.x), this.posPx(offPose.y))
        .setDepth(offPose.depth)
        .setScale(this.pixelSnapMode ? PIXEL_SCALE : offPose.scale)
        .setFlipX(true)
        .setAlpha(1)
        .setFrame(weaponDef.sprite)
        .setRotation(this.rotStep(offPose.rot));

      if (p.attackAnimTimer > 0 && swingT < 0.35) {
        this.weaponSprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
        this.offhandWeaponSprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
      } else if (this.readyFlashTimer > 0) {
        this.weaponSprite.setTint(0xfde68a).setTintMode(Phaser.TintModes.FILL);
        this.offhandWeaponSprite.setTint(0xfde68a).setTintMode(Phaser.TintModes.FILL);
      } else {
        this.weaponSprite.clearTint();
        this.offhandWeaponSprite.clearTint();
      }
      return;
    }

    let swingOffset = 0;
    let handDist = 20;
    let weaponScale = 2.75;
    if (p.attackAnimTimer > 0) {
      const whip = 1 - Math.pow(1 - Math.min(1, swingT / 0.55), 3);
      swingOffset = sign * (-0.92 + whip * 1.8);
      handDist = 20 + Math.sin(Math.min(1, swingT / 0.7) * Math.PI) * 11;
      weaponScale = 2.75 + Math.sin(Math.min(1, swingT / 0.65) * Math.PI) * 0.75;
    } else if (p.attackEndlagTimer > 0) {
      swingOffset = sign * 0.88;
      handDist = 22;
      weaponScale = 2.85;
    } else if (p.attackCooldown > 0) {
      const endlagDur = Math.min(
        p.attackMaxCooldown,
        weaponDef.endlag * state.modifier.attackCdMult,
      );
      const recoverSpan = Math.max(0.01, p.attackMaxCooldown - endlagDur);
      const recoverT = 1 - Math.min(1, p.attackCooldown / recoverSpan);
      const ease = recoverT * recoverT * (3 - 2 * recoverT);
      swingOffset = sign * 0.88 * (1 - ease);
      handDist = 22 - 2 * ease;
    }

    if (weaponDef.style === 'ranged') {
      // Staffs point at the target and kick back instead of swinging.
      swingOffset = 0;
      const recoil = p.attackAnimTimer > 0 ? Math.sin(swingT * Math.PI) : 0;
      handDist = 22 - 7 * recoil;
      weaponScale = 2.8;
    }
    const handAngle = baseAngle + swingOffset;
    this.weaponSprite
      .setPosition(
        this.posPx(drawPx + Math.cos(handAngle) * handDist),
        this.posPx(drawPy + Math.sin(handAngle) * handDist + 3),
      )
      .setDepth(Math.sin(handAngle) < -0.55 ? heroDepth - 0.02 : heroDepth + 0.04)
      .setScale(this.pixelSnapMode ? PIXEL_SCALE : weaponScale)
      .setFlipX(false)
      .setAlpha(1)
      .setFrame(weaponDef.sprite)
      .setRotation(this.rotStep(handAngle + Math.PI / 2));

    if (p.attackAnimTimer > 0 && swingT < 0.35) {
      this.weaponSprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
    } else if (this.readyFlashTimer > 0) {
      this.weaponSprite.setTint(0xfde68a).setTintMode(Phaser.TintModes.FILL);
    } else {
      this.weaponSprite.clearTint();
    }
  }

  /** Pick a projectile sprite that matches who threw it (and the world you are in). */
  private projectileVisual(
    kind: GameState['projectiles'][number]['kind'],
    friendly: boolean,
    themeKey: ThemeKey | undefined,
  ): { texture: string; frame: string; anim: string; directional: boolean } {
    const fx = (prefix: string): { texture: string; frame: string; anim: string; directional: boolean } => ({
      texture: 'fx',
      frame: `${prefix}_0`,
      anim: `fx_${prefix}`,
      directional: DIRECTIONAL_FX.has(prefix),
    });
    switch (kind) {
      case 'arrow':
        return { texture: 'monsters', frame: 'arrow_0', anim: 'arrow_fly', directional: true };
      case 'ember':
        return { texture: 'monsters', frame: 'ember_dart_0', anim: 'ember_dart_fly', directional: true };
      case 'arcane': {
        const casterShot: Partial<Record<ThemeKey, string>> = {
          neon: 'laser',
          space: 'laser',
          reef: 'bubble',
          haunted: 'wisp',
          candy: 'candy_drop',
          sky: 'feather',
        };
        return fx((themeKey && casterShot[themeKey]) ?? 'arcane_bolt');
      }
      case 'shadow':
        return fx(themeKey === 'haunted' ? 'wisp' : 'shadow_orb');
      case 'ice':
        return fx(themeKey === 'reef' ? 'bubble' : 'snowball');
      case 'shell':
        return fx('shell');
      case 'rock':
        return fx(themeKey === 'candy' ? 'candy_drop' : 'rock');
      case 'coin':
        return { texture: 'dungeon', frame: 'coin_0', anim: 'coin_spin', directional: false };
      default:
        return friendly
          ? { texture: 'dungeon', frame: 'orb_friendly_0', anim: 'orb_friendly', directional: false }
          : { texture: 'dungeon', frame: 'orb_enemy_0', anim: 'orb_enemy', directional: false };
    }
  }

  private syncProjectiles(
    shadowG: Phaser.GameObjects.Graphics,
    fxG: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    const activeIds = new Set<number>();
    const themeKey = getFloorBiome(state.floor, state.utcDate).monsters;

    for (const proj of state.projectiles) {
      if (proj.kind === 'lance') {
        const steps = 6;
        for (let i = steps; i >= 0; i -= 1) {
          const bx = snapPx(proj.x - Math.cos(proj.angle) * i * 5);
          const by = snapPx(proj.y - Math.sin(proj.angle) * i * 5);
          if (i <= 2) {
            fxG.fillStyle(0x1c1221, 1);
            fxG.fillRect(bx - 6, by - 6, 12, 12);
          }
          fxG.fillStyle(i === 0 ? 0xffffff : i <= 2 ? 0xe0f2fe : 0x38bdf8, i === 0 ? 1 : 0.85);
          fxG.fillRect(bx - 3, by - 3, 6, 6);
        }
        continue;
      }
      if (proj.kind === 'bolt') {
        const tx = snapPx(proj.x - Math.cos(proj.angle) * 9);
        const ty = snapPx(proj.y - Math.sin(proj.angle) * 9);
        const px = snapPx(proj.x);
        const py = snapPx(proj.y);
        fxG.fillStyle(0x1c1221, 1);
        fxG.fillRect(px - 6, py - 6, 12, 12);
        fxG.fillStyle(0xc084fc, 0.78);
        fxG.fillRect(tx - 3, ty - 3, 6, 6);
        fxG.fillStyle(0xf5d0fe, 1);
        fxG.fillRect(px - 3, py - 3, 6, 6);
        continue;
      }
      if (proj.kind === 'rift_wave') {
        drawPixelShadow(shadowG, proj.x, proj.y + 12, 12, 4, 0.28);
        const span = 1.02;
        const steps = 11;
        const arcR = 24;
        const cosDir = Math.cos(proj.angle);
        const sinDir = Math.sin(proj.angle);
        const originX = proj.x - cosDir * 12;
        const originY = proj.y - sinDir * 12;
        const pts: Array<{ bx: number; by: number; thick: boolean }> = [];
        for (let i = 0; i <= steps; i += 1) {
          const s = i / steps;
          const a = proj.angle + (s - 0.5) * 2 * span;
          const belly = Math.sin(s * Math.PI);
          const r = arcR + belly * 4;
          pts.push({
            bx: snapPx(originX + Math.cos(a) * r),
            by: snapPx(originY + Math.sin(a) * r),
            thick: s > 0.16 && s < 0.84,
          });
        }
        // Pass 1: Dark-plum outline & trailing shadow blocks
        fxG.fillStyle(0x1c1221, 1);
        for (const pt of pts) {
          const pad = pt.thick ? 6 : 3;
          fxG.fillRect(pt.bx - pad, pt.by - pad, pad * 2, pad * 2);
          const backX = snapPx(pt.bx - cosDir * 3);
          const backY = snapPx(pt.by - sinDir * 3);
          fxG.fillRect(backX - 3, backY - 3, 6, 6);
        }
        // Pass 2: Deep amber trailing crescent fill
        fxG.fillStyle(0xd97706, 0.95);
        for (const pt of pts) {
          const tx = snapPx(pt.bx - cosDir * 3);
          const ty = snapPx(pt.by - sinDir * 3);
          fxG.fillRect(tx - 3, ty - 3, 6, 6);
        }
        // Pass 3: Golden crescent body
        fxG.fillStyle(0xfbbf24, 1);
        for (const pt of pts) {
          if (pt.thick) {
            fxG.fillRect(pt.bx - 3, pt.by - 3, 6, 6);
          } else {
            fxG.fillRect(pt.bx, pt.by, 3, 3);
          }
        }
        // Pass 4: Ivory-white blazing leading edge
        fxG.fillStyle(0xfffbeb, 1);
        for (let i = 2; i <= steps - 2; i += 1) {
          const pt = pts[i]!;
          const lx = snapPx(pt.bx + cosDir * 3);
          const ly = snapPx(pt.by + sinDir * 3);
          fxG.fillRect(lx - (i > 3 && i < steps - 3 ? 3 : 0), ly, i > 3 && i < steps - 3 ? 6 : 3, 3);
        }
        continue;
      }
      activeIds.add(proj.id);
      const vis = this.projectileVisual(proj.kind, proj.friendly, themeKey);
      let spr = this.projectileSprites.get(proj.id);
      if (!spr) {
        spr = this.add.sprite(proj.x, proj.y, vis.texture, vis.frame).setScale(PIXEL_SCALE).setDepth(14.5);
        spr.play(vis.anim);
        this.projectileSprites.set(proj.id, spr);
      }
      drawPixelShadow(shadowG, proj.x, proj.y + 12, vis.directional ? 6 : 9, 3, 0.3);
      spr
        .setPosition(this.posPx(proj.x), this.posPx(proj.y))
        .setRotation(vis.directional ? this.rotStep(Math.atan2(proj.vy, proj.vx)) : 0);
    }

    for (const [id, spr] of this.projectileSprites.entries()) {
      if (!activeIds.has(id)) {
        spr.destroy();
        this.projectileSprites.delete(id);
      }
    }
  }

  private drawDebris(
    shadowG: Phaser.GameObjects.Graphics,
    g: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    for (const d of state.debris) {
      const lifeRatio = Math.max(0, Math.min(1, d.ttl / Math.max(0.01, d.maxTtl)));
      const fade = lifeRatio < 0.3 ? lifeRatio / 0.3 : 1;
      drawPixelShadow(
        shadowG,
        d.x,
        d.y + 4,
        Math.max(3, Math.round(d.w * 0.45)),
        Math.max(2, Math.round(d.h * 0.3)),
        0.3 * fade,
      );

      const cos = Math.cos(d.angle);
      const sin = Math.sin(d.angle);
      const hw = d.w / 2;
      const hh = d.h / 2;
      const cy = d.y - d.z;
      const pts = [
        { x: d.x + (-hw * cos - -hh * sin), y: cy + (-hw * sin + -hh * cos) },
        { x: d.x + (hw * cos - -hh * sin), y: cy + (hw * sin + -hh * cos) },
        { x: d.x + (hw * cos - hh * sin), y: cy + (hw * sin + hh * cos) },
        { x: d.x + (-hw * cos - hh * sin), y: cy + (-hw * sin + hh * cos) },
      ];
      g.fillStyle(hexNum(d.color), fade);
      this.tracePolygon(g, pts, true);
      g.fillPath();
      g.lineStyle(1.5, hexNum(d.borderColor), fade);
      this.tracePolygon(g, pts, true);
      g.strokePath();
    }
  }

  private drawSlashesRingsLightningsParticles(
    g: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    for (const slash of state.slashes) {
      const t = 1 - Math.max(0, Math.min(1, slash.ttl / slash.maxTtl));
      const fade = Math.max(0, 1 - Math.pow(t, 1.55));
      const head = 1 - Math.pow(1 - Math.min(1, t / 0.36), 3);
      const tail = Math.pow(Math.max(0, (t - 0.14) / 0.86), 1.5);
      const span = Math.max(0.04, head - tail);
      const steps = 10;
      const maxThick =
        (slash.hitCount > 0 ? 28 : 22) * (slash.heavy ? 1.35 : 1) * (1 - t * 0.32);
      const outerR = slash.radius * (slash.heavy ? 0.94 : 0.88);

      const outerPts: Array<{ x: number; y: number }> = [];
      const innerPts: Array<{ x: number; y: number }> = [];
      const coreInnerPts: Array<{ x: number; y: number }> = [];

      for (let i = 0; i <= steps; i += 1) {
        const s = i / steps;
        const u = tail + span * s;
        const a = slash.angle + slash.sign * (-slash.arc / 2 + u * slash.arc);
        const cosA = Math.cos(a);
        const sinA = Math.sin(a);
        const belly = Math.sin(Math.pow(s, 0.7) * Math.PI);
        const thick = Math.max(1.5, maxThick * belly);
        outerPts.push({ x: slash.x + cosA * outerR, y: slash.y + sinA * outerR });
        innerPts.push({
          x: slash.x + cosA * Math.max(8, outerR - thick),
          y: slash.y + sinA * Math.max(8, outerR - thick),
        });
        coreInnerPts.push({
          x: slash.x + cosA * Math.max(10, outerR - thick * 0.55),
          y: slash.y + sinA * Math.max(10, outerR - thick * 0.55),
        });
      }

      const pal = slash.color === '#fbbf24' ? GOLD_PALETTE : this.playerPalette(state);
      const outerCol = pal.main;
      const outerPoly = [...outerPts, ...[...innerPts].reverse()];
      // Soft outer glow in the weapon's secondary colour.
      const glowPts = outerPts.map((pt) => ({
        x: slash.x + (pt.x - slash.x) * 1.12,
        y: slash.y + (pt.y - slash.y) * 1.12,
      }));
      g.fillStyle(pal.glow, fade * (slash.hitCount > 0 ? 0.5 : 0.32));
      this.tracePolygon(g, [...glowPts, ...[...innerPts].reverse()], true);
      g.fillPath();
      g.fillStyle(outerCol, fade * 0.92);
      this.tracePolygon(g, outerPoly, true);
      g.fillPath();
      g.lineStyle(3, 0x120d14, fade * 0.9);
      this.tracePolygon(g, outerPoly, true);
      g.strokePath();

      const corePoly = [...outerPts, ...[...coreInnerPts].reverse()];
      g.fillStyle(0xffffff, fade);
      this.tracePolygon(g, corePoly, true);
      g.fillPath();

      g.lineStyle(2.5, 0xffffff, fade);
      this.tracePolygon(g, outerPts, false);
      g.strokePath();

      const headPt = outerPts[outerPts.length - 1];
      if (headPt && t < 0.45) {
        const arm = 7 * (1 - t / 0.45);
        g.lineStyle(2, 0xffffff, fade);
        g.lineBetween(headPt.x - arm, headPt.y, headPt.x + arm, headPt.y);
        g.lineBetween(headPt.x, headPt.y - arm, headPt.x, headPt.y + arm);
      }

      if (slash.hitCount > 0 && t < 0.42) {
        const ix = slash.x + Math.cos(slash.angle) * slash.radius * 0.58;
        const iy = slash.y + Math.sin(slash.angle) * slash.radius * 0.58;
        const crossLen = 10 * (1 - (t / 0.42) * 0.4);
        g.lineStyle(4, 0x120d14, fade);
        g.lineBetween(ix - crossLen, iy - crossLen, ix + crossLen, iy + crossLen);
        g.lineBetween(ix + crossLen, iy - crossLen, ix - crossLen, iy + crossLen);
        g.lineStyle(2, pal.sparks[0] ?? 0xfff7e8, fade);
        g.lineBetween(ix - crossLen, iy - crossLen, ix + crossLen, iy + crossLen);
        g.lineBetween(ix + crossLen, iy - crossLen, ix - crossLen, iy + crossLen);
      }
    }

    for (const bolt of state.lightnings) {
      if (bolt.points.length < 2) continue;
      const alpha = Math.max(0, bolt.ttl / bolt.maxTtl);
      g.lineStyle(3, 0x7dd3fc, alpha);
      this.tracePolygon(g, bolt.points, false);
      g.strokePath();
    }

    for (const pt of state.particles) {
      const alpha = Math.max(0, pt.ttl / pt.maxTtl);
      g.fillStyle(hexNum(pt.color), alpha);
      g.fillRect(pt.x - pt.radius, pt.y - pt.radius, pt.radius * 2, pt.radius * 2);
    }
  }

  /** Renders inward-spiraling wind arms, perimeter motes, and pull streaks for Vortex Slam. */
  private drawVortexPulses(
    teleG: Phaser.GameObjects.Graphics,
    fxG: Phaser.GameObjects.Graphics,
    state: GameState,
  ): void {
    for (const vp of state.vortexPulses) {
      const t = 1 - Math.max(0, Math.min(1, vp.ttl / vp.maxTtl));
      const ease = 1 - Math.pow(1 - t, 2.2);
      const fade = Math.sin(Math.min(1, t * 1.15) * Math.PI);
      if (fade <= 0.02) continue;

      const cx = snapPx(vp.x);
      const cy = snapPx(vp.y);
      const rStart = vp.maxRadius * (1 - 0.62 * ease);
      const rEnd = Math.max(20, vp.maxRadius * (0.34 - 0.22 * ease));

      // 4 swirling spiral wind-arms pulling inward toward the player.
      for (let arm = 0; arm < 4; arm += 1) {
        const baseAng = (arm * Math.PI) / 2 + vp.spinDir * t * 2.2;
        const pts: Array<{ x: number; y: number }> = [];
        const steps = 6;
        for (let i = 0; i <= steps; i += 1) {
          const frac = i / steps;
          const r = rStart + (rEnd - rStart) * frac;
          const ang = baseAng + vp.spinDir * frac * 0.9;
          pts.push({
            x: snapPx(cx + Math.cos(ang) * r),
            y: snapPx(cy + Math.sin(ang) * r),
          });
        }
        teleG.lineStyle(3, 0xa855f7, 0.78 * fade);
        this.tracePolygon(teleG, pts, false);
        teleG.strokePath();

        // Inner bright leading edge on the last 3 segments + crisp pixel tip.
        const tipPts = pts.slice(steps - 2);
        teleG.lineStyle(1.5, 0xe9d5ff, 0.9 * fade);
        this.tracePolygon(teleG, tipPts, false);
        teleG.strokePath();

        const lead = pts[pts.length - 1];
        if (lead) {
          teleG.fillStyle(0xf5f3ff, 0.95 * fade);
          teleG.fillRect(lead.x - 1, lead.y - 1, 3, 3);
        }
      }

      // 8 collapsing outer-range wind motes showing exact pull reach without a heavy ring.
      const moteR = vp.maxRadius * (1 - 0.45 * ease);
      for (let m = 0; m < 8; m += 1) {
        const ang = (m * Math.PI) / 4 + vp.spinDir * t * 1.4;
        const mx = snapPx(cx + Math.cos(ang) * moteR);
        const my = snapPx(cy + Math.sin(ang) * moteR);
        teleG.fillStyle(m % 2 === 0 ? 0xc084fc : 0x7c3aed, 0.85 * fade);
        teleG.fillRect(mx - 1, my - 1, 3, 3);
      }

      // Suction streaks showing each pulled enemy's displacement vector.
      for (const pull of vp.pulled) {
        const fx0 = snapPx(pull.fromX);
        const fy0 = snapPx(pull.fromY);
        const tx0 = snapPx(pull.toX);
        const ty0 = snapPx(pull.toY);
        fxG.lineStyle(3, 0xa855f7, 0.75 * fade);
        fxG.lineBetween(fx0, fy0, tx0, ty0);
        fxG.lineStyle(1.5, 0xf5f3ff, 0.9 * fade);
        fxG.lineBetween(fx0, fy0, tx0, ty0);
        fxG.fillStyle(0xf5f3ff, 0.95 * fade);
        fxG.fillRect(tx0 - 1, ty0 - 1, 3, 3);
      }
    }
  }

  private drawFloatingTexts(state: GameState): void {
    for (const ft of state.floatingTexts) {
      const alpha = Math.max(0, ft.ttl / ft.maxTtl);
      this.nextLabel(ft.x, ft.y, ft.text, ft.color, Math.round(20 * ft.scale), alpha);
    }
  }

  private drawOnboardingHint(g: Phaser.GameObjects.Graphics, state: GameState): void {
    if (state.onboardingTimer <= 0 || state.roomIndex !== 1 || state.phase !== 'playing') return;
    const alpha = Math.min(1, state.onboardingTimer / 0.8);
    const p = state.player;
    const measuredW = this.onboardingText?.width ?? 0;
    const measuredH = this.onboardingText?.height ?? 0;
    const boxW = Math.min(PLAY_MAX_X - PLAY_MIN_X - 16, Math.max(360, Math.ceil(measuredW + 32)));
    const boxH = Math.max(36, Math.ceil(measuredH + 16));
    const bx = Math.max(PLAY_MIN_X + 8, Math.min(PLAY_MAX_X - boxW - 8, p.x - boxW / 2));
    const by = Math.min(PLAY_MAX_Y - boxH - 4, p.y + 26);

    g.fillStyle(0x1d1520, 0.94 * alpha);
    g.fillRect(bx, by, boxW, boxH);
    g.lineStyle(2, 0x5b485e, alpha);
    g.strokeRect(bx, by, boxW, boxH);

    this.onboardingText
      ?.setPosition(bx + boxW / 2, by + boxH / 2)
      .setAlpha(alpha * 0.95)
      .setVisible(true);
  }

  private drawTouchJoystick(g: Phaser.GameObjects.Graphics): void {
    const joy = this.bridge.getInput()?.getTouchJoystickVisual();
    if (!joy?.active) return;

    const origin = this.screenToArena(joy.originX, joy.originY);
    const knob = this.screenToArena(joy.knobX, joy.knobY);
    const invZoom = 1 / Math.max(0.1, this.cameras.main.zoom);

    drawPixelBrackets(
      g,
      origin.x,
      origin.y,
      joy.maxRadius * invZoom,
      14 * invZoom,
      0xf2efe4,
      0.45,
      Math.max(2, Math.round(PIXEL_SCALE * invZoom)),
    );

    const kSize = Math.max(12, Math.round(28 * invZoom));
    g.fillStyle(0x45a2e5, 0.78);
    g.fillRect(knob.x - kSize / 2, knob.y - kSize / 2, kSize, kSize);
    g.lineStyle(2 * invZoom, 0x14131a, 0.9);
    g.strokeRect(knob.x - kSize / 2, knob.y - kSize / 2, kSize, kSize);
  }

  private drawAmbientMotes(
    g: Phaser.GameObjects.Graphics,
    state: GameState,
    dt: number,
  ): void {
    if (this.prefersReducedMotion()) return;
    const biome = getFloorBiome(state.floor, state.utcDate);
    const moteColor =
      biome.id === 'candy'
        ? 0xff9ccc
        : biome.id === 'neon'
          ? 0x22f0ff
          : biome.id === 'space'
            ? 0xfff7b0
            : biome.id === 'reef'
              ? 0xbfe9ff
              : biome.id === 'haunted'
                ? 0x9dff8a
                : biome.id === 'sky'
                  ? 0xffffff
                  : biome.id === 'snow'
        ? 0xe0f2fe
        : biome.id === 'farm' || biome.id === 'town'
          ? 0xfef08a
          : biome.id === 'battle'
            ? 0xfca5a5
            : 0xfb923c;
    const minY = PLAY_MIN_Y + 6;
    const maxY = PLAY_MAX_Y - 6;
    const minX = PLAY_MIN_X + 6;
    const maxX = PLAY_MAX_X - 6;

    for (const m of this.ambientMotes) {
      if (dt > 0) {
        const yStep = biome.id === 'snow' ? -m.vy : m.vy;
        m.x += (m.vx + Math.sin(state.elapsedTime * 1.4 + m.phase) * 6) * dt;
        m.y += yStep * dt;
        if (m.y < minY) m.y = maxY;
        if (m.y > maxY) m.y = minY;
        if (m.x < minX) m.x = maxX;
        if (m.x > maxX) m.x = minX;
      }
      const alpha = 0.08 + 0.08 * (0.5 + 0.5 * Math.sin(state.elapsedTime * 2.6 + m.phase));
      g.fillStyle(moteColor, alpha);
      g.fillRect(snapPx(m.x), snapPx(m.y), PIXEL_SCALE, PIXEL_SCALE);
    }
  }

  private resetLabels(): void {
    this.poolCursor = 0;
    for (const txt of this.labelPool) {
      txt.setVisible(false);
    }
    this.fountainLabel?.setVisible(false);
    this.tooltipText?.setVisible(false);
    this.onboardingText?.setVisible(false);
  }

  private nextLabel(
    x: number,
    y: number,
    text: string,
    color: string,
    fontSize = 13,
    alpha = 1,
  ): void {
    const label = this.labelPool[this.poolCursor];
    if (!label) return;
    this.poolCursor += 1;
    label
      .setPosition(x, y)
      .setText(text)
      .setColor(color)
      .setFontSize(`${fontSize}px`)
      .setAlpha(alpha)
      .setVisible(true);
  }

  private tracePolygon(
    g: Phaser.GameObjects.Graphics,
    pts: ReadonlyArray<{ x: number; y: number }>,
    closed: boolean,
  ): void {
    const first = pts[0];
    if (!first) return;
    g.beginPath();
    g.moveTo(first.x, first.y);
    for (let i = 1; i < pts.length; i += 1) {
      const pt = pts[i];
      if (pt) {
        g.lineTo(pt.x, pt.y);
      }
    }
    if (closed) {
      g.closePath();
    }
  }
}
