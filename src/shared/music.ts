import { getBiomeIdForFloor } from './game/rooms.ts';
import type { GameState } from './game/simulation.ts';

export type MusicTrackKey =
  | 'title'
  | 'keep'
  | 'boss'
  | 'tech'
  | 'haunted'
  | 'candy'
  | 'sky';

export const MUSIC_TRACK_FILES: Record<MusicTrackKey, string> = {
  title: './assets/audio/title_ending.mp3',
  keep: './assets/audio/dungeon_keep.mp3',
  boss: './assets/audio/boss_theme.mp3',
  tech: './assets/audio/biome_tech.mp3',
  haunted: './assets/audio/biome_haunted.mp3',
  candy: './assets/audio/biome_candy.mp3',
  sky: './assets/audio/biome_sky.mp3',
};

export type SfxCue =
  | 'sword'
  | 'dagger'
  | 'hammer'
  | 'lance'
  | 'scatter'
  | 'enemy_shoot'
  | 'hit'
  | 'crate_break'
  | 'hurt'
  | 'explosion'
  | 'coin'
  | 'gem'
  | 'heal'
  | 'relic'
  | 'chest_open'
  | 'room_clear'
  | 'boss_kill'
  | 'floor'
  | 'door'
  | 'pause'
  | 'click'
  | 'enemy_die'
  | 'mimic_wake'
  | 'death';

export type SfxSpec = {
  file: string;
  gain: number;
  /** Playback-rate random spread (+/-) so repeated hits feel organic. */
  jitter: number;
  minInterval: number;
};

export const SFX_SPECS: Record<SfxCue, SfxSpec> = {
  sword: { file: './assets/audio/sfx/sword.mp3', gain: 0.24, jitter: 0.07, minInterval: 0.08 },
  dagger: { file: './assets/audio/sfx/dagger.mp3', gain: 0.22, jitter: 0.09, minInterval: 0.06 },
  hammer: { file: './assets/audio/sfx/hammer.mp3', gain: 0.3, jitter: 0.05, minInterval: 0.1 },
  lance: { file: './assets/audio/sfx/lance.mp3', gain: 0.2, jitter: 0.06, minInterval: 0.08 },
  scatter: { file: './assets/audio/sfx/scatter.mp3', gain: 0.24, jitter: 0.05, minInterval: 0.1 },
  enemy_shoot: { file: './assets/audio/sfx/enemy_shoot.mp3', gain: 0.12, jitter: 0.08, minInterval: 0.14 },
  hit: { file: './assets/audio/sfx/hit.mp3', gain: 0.26, jitter: 0.08, minInterval: 0.055 },
  crate_break: { file: './assets/audio/sfx/crate_break.mp3', gain: 0.28, jitter: 0.08, minInterval: 0.06 },
  hurt: { file: './assets/audio/sfx/hurt.mp3', gain: 0.36, jitter: 0.04, minInterval: 0.14 },
  explosion: { file: './assets/audio/sfx/explosion.mp3', gain: 0.36, jitter: 0.06, minInterval: 0.09 },
  coin: { file: './assets/audio/sfx/coin.mp3', gain: 0.2, jitter: 0.06, minInterval: 0.05 },
  gem: { file: './assets/audio/sfx/gem.mp3', gain: 0.26, jitter: 0.02, minInterval: 0.08 },
  heal: { file: './assets/audio/sfx/heal.mp3', gain: 0.26, jitter: 0.02, minInterval: 0.12 },
  relic: { file: './assets/audio/sfx/relic.mp3', gain: 0.3, jitter: 0, minInterval: 0.15 },
  chest_open: { file: './assets/audio/sfx/chest_open.mp3', gain: 0.26, jitter: 0.03, minInterval: 0.12 },
  room_clear: { file: './assets/audio/sfx/room_clear.mp3', gain: 0.28, jitter: 0, minInterval: 0.2 },
  boss_kill: { file: './assets/audio/sfx/boss_kill.mp3', gain: 0.36, jitter: 0, minInterval: 0.3 },
  floor: { file: './assets/audio/sfx/floor.mp3', gain: 0.28, jitter: 0, minInterval: 0.3 },
  door: { file: './assets/audio/sfx/door.mp3', gain: 0.18, jitter: 0.04, minInterval: 0.15 },
  pause: { file: './assets/audio/sfx/pause.mp3', gain: 0.24, jitter: 0, minInterval: 0.12 },
  click: { file: './assets/audio/sfx/click.mp3', gain: 0.24, jitter: 0.03, minInterval: 0.05 },
  enemy_die: { file: './assets/audio/sfx/enemy_die.mp3', gain: 0.24, jitter: 0.08, minInterval: 0.07 },
  mimic_wake: { file: './assets/audio/sfx/mimic_wake.mp3', gain: 0.32, jitter: 0.03, minInterval: 0.2 },
  death: { file: './assets/audio/sfx/death.mp3', gain: 0.36, jitter: 0, minInterval: 0.4 },
};

export function pickMusicTrack(
  state: Pick<GameState, 'phase' | 'roomType' | 'roomState' | 'floor' | 'utcDate'>,
): MusicTrackKey {
  if (state.phase === 'start') return 'title';
  if (state.roomType === 'boss' && state.roomState === 'combat') return 'boss';
  switch (getBiomeIdForFloor(state.floor, state.utcDate)) {
    case 'neon':
    case 'space':
      return 'tech';
    case 'haunted':
      return 'haunted';
    case 'candy':
    case 'reef':
      return 'candy';
    case 'sky':
      return 'sky';
    default:
      return 'keep';
  }
}
