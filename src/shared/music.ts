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
