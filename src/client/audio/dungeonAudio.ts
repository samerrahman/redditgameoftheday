import {
  MUSIC_TRACK_FILES,
  SFX_SPECS,
  pickMusicTrack,
  type MusicTrackKey,
  type SfxCue,
  type SfxSpec,
} from '../../shared/music.ts';
import type { GameState } from '../../shared/game/simulation.ts';

export { MUSIC_TRACK_FILES, SFX_SPECS, pickMusicTrack, type MusicTrackKey, type SfxCue };

type Mix = { music: number; effects: number; muted: boolean };
type Cue = SfxCue;

type Snapshot = {
  phase: GameState['phase'];
  floor: number;
  room: number;
  swings: number;
  damage: number;
  coins: number;
  gems: number;
  cleared: number;
  hp: number;
  kills: number;
  bossDefeated: boolean;
  relics: number;
  blasts: number;
  hits: Map<number, number>;
  dormantMimics: Set<number>;
  crateIds: Set<number>;
  openedChests: Set<number>;
  barrelIds: Set<number>;
  enemyProjIds: Set<number>;
};
type DecodedTrack = {
  buffer: AudioBuffer;
  loopStart: number;
  loopEnd: number;
};
type ActiveMusic = {
  key: MusicTrackKey;
  source: AudioBufferSourceNode;
  gain: GainNode;
};

const STORAGE_KEY = 'dungeonle_audio_v1';
const CROSSFADE_SEC = 0.45;
const SILENCE_THRESHOLD = 0.0025;

function findLoopBounds(buffer: AudioBuffer): { loopStart: number; loopEnd: number } {
  const sr = buffer.sampleRate;
  const len = buffer.length;
  const channels = buffer.numberOfChannels;
  if (sr <= 0 || len <= 0 || channels <= 0) {
    return { loopStart: 0, loopEnd: buffer.duration };
  }
  const chData: Float32Array[] = [];
  for (let c = 0; c < channels; c += 1) chData.push(buffer.getChannelData(c));

  let first = 0;
  while (first < len) {
    let loud = false;
    for (let c = 0; c < channels; c += 1) {
      if (Math.abs(chData[c]![first]!) >= SILENCE_THRESHOLD) {
        loud = true;
        break;
      }
    }
    if (loud) break;
    first += 1;
  }

  let last = len - 1;
  while (last > first) {
    let loud = false;
    for (let c = 0; c < channels; c += 1) {
      if (Math.abs(chData[c]![last]!) >= SILENCE_THRESHOLD) {
        loud = true;
        break;
      }
    }
    if (loud) break;
    last -= 1;
  }

  const loopStart = first / sr;
  const loopEnd = (last + 1) / sr;
  if (loopEnd - loopStart < 0.5) {
    return { loopStart: 0, loopEnd: buffer.duration };
  }
  return { loopStart, loopEnd };
}

export class DungeonAudio {
  private context: AudioContext | null = null;
  private music: GainNode | null = null;
  private effects: GainNode | null = null;
  private ui: GainNode | null = null;
  private master: GainNode | null = null;
  private musicDuck: GainNode | null = null;
  private voices = 0;
  private desiredTrack: MusicTrackKey = 'title';
  private activeTrack: MusicTrackKey | null = null;
  private activeMusic: ActiveMusic | null = null;
  private transitionSeq = 0;
  private readonly trackBuffers = new Map<MusicTrackKey, DecodedTrack>();
  private readonly trackLoads = new Map<MusicTrackKey, Promise<DecodedTrack | null>>();
  private readonly sfxBuffers = new Map<Cue, AudioBuffer>();
  private readonly sfxLoads = new Map<Cue, Promise<AudioBuffer | null>>();
  private sfxPreloaded = false;
  private readonly fadeTimers = new Set<number>();
  private phase: GameState['phase'] = 'start';
  private previous: Snapshot | null = null;
  private readonly lastCue = new Map<Cue, number>();
  private readonly listeners = new AbortController();
  private readonly panel = document.createElement('details');
  private readonly status = document.createElement('p');
  private settings: Mix = { music: 0.55, effects: 0.5, muted: false };
  private disposed = false;

  constructor() {
    try {
      const saved: unknown = JSON.parse(
        localStorage.getItem(STORAGE_KEY) ?? 'null'
      );
      if (saved && typeof saved === 'object') {
        if (
          'music' in saved &&
          typeof saved.music === 'number' &&
          Number.isFinite(saved.music)
        ) {
          this.settings.music = Math.max(0, Math.min(1, saved.music));
        }
        if (
          'effects' in saved &&
          typeof saved.effects === 'number' &&
          Number.isFinite(saved.effects)
        ) {
          this.settings.effects = Math.max(0, Math.min(1, saved.effects));
        }
        if ('muted' in saved && typeof saved.muted === 'boolean')
          this.settings.muted = saved.muted;
      }
    } catch {
      /* Storage is optional. */
    }
    this.mountControls();
    const signal = this.listeners.signal;
    document.addEventListener(
      'pointerdown',
      () => {
        void this.unlock();
      },
      { signal }
    );
    document.addEventListener(
      'keydown',
      (event) => {
        if (!event.repeat) void this.unlock();
      },
      { signal }
    );
    document.addEventListener(
      'click',
      (event) => {
        if (
          event.target instanceof Element &&
          event.target.closest('button, summary')
        )
          this.cue('click');
      },
      { signal }
    );
    document.addEventListener(
      'visibilitychange',
      () => {
        if (document.hidden) void this.context?.suspend().catch(() => {});
        else if (this.context && !this.settings.muted) void this.unlock();
      },
      { signal }
    );
    window.addEventListener(
      'pagehide',
      (event) => {
        if (!event.persisted) this.destroy();
      },
      { signal }
    );
  }

  private async unlock(): Promise<void> {
    if (this.disposed || document.hidden || this.settings.muted) return;
    try {
      if (!this.context) {
        const ctx = new AudioContext();
        this.context = ctx;
        ctx.addEventListener('statechange', () => this.updateStatus());
        this.master = ctx.createGain();
        this.master.gain.value = 0.6;
        // Conservative voice levels and a compressor leave room for overlapping effects.
        const limiter = ctx.createDynamicsCompressor();
        limiter.threshold.value = -8;
        limiter.knee.value = 6;
        limiter.ratio.value = 12;
        limiter.attack.value = 0.003;
        limiter.release.value = 0.15;
        this.master.connect(limiter).connect(ctx.destination);
        this.music = ctx.createGain();
        this.musicDuck = ctx.createGain();
        this.music.connect(this.musicDuck).connect(this.master);
        this.effects = ctx.createGain();
        this.effects.connect(this.master);
        this.ui = ctx.createGain();
        this.ui.connect(this.master);
        this.applyMix();
      }
      if (this.context.state === 'suspended') await this.context.resume();
      this.updateStatus();
      void this.preloadSfx();
      void this.ensureMusicPlaying();
    } catch {
      this.status.textContent = 'Audio unavailable in browser.';
    }
  }

  private applyMix(): void {
    const ctx = this.context;
    if (!ctx) return;
    const t = ctx.currentTime;
    this.master?.gain.setTargetAtTime(this.settings.muted ? 0 : 0.6, t, 0.025);
    const intensity =
      this.phase === 'paused'
        ? 0.2
        : this.phase === 'playing'
          ? 0.72
          : this.phase === 'dying' || this.phase === 'ended'
            ? 0.25
            : 0.55;
    this.music?.gain.setTargetAtTime(
      this.settings.music ** 2 * intensity,
      t,
      0.15
    );
    this.effects?.gain.setTargetAtTime(this.settings.effects ** 2 * 0.75, t, 0.025);
    this.ui?.gain.setTargetAtTime(this.settings.effects ** 2 * 0.4, t, 0.025);
  }

  private tone(
    bus: GainNode | null,
    midi: number,
    time: number,
    duration: number,
    volume: number,
    wave: OscillatorType = 'square',
    endMidi = midi
  ): void {
    const ctx = this.context;
    if (!ctx || !bus || this.voices >= 48) return;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = wave;
    osc.frequency.setValueAtTime(440 * 2 ** ((midi - 69) / 12), time);
    if (endMidi !== midi)
      osc.frequency.exponentialRampToValueAtTime(
        440 * 2 ** ((endMidi - 69) / 12),
        time + duration
      );
    gain.gain.setValueAtTime(0, time);
    gain.gain.linearRampToValueAtTime(volume, time + 0.004);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    osc.connect(gain).connect(bus);
    this.voices++;
    osc.onended = () => {
      osc.disconnect();
      gain.disconnect();
      this.voices--;
    };
    osc.start(time);
    osc.stop(time + duration + 0.01);
  }

  private loadTrack(key: MusicTrackKey): Promise<DecodedTrack | null> {
    const cached = this.trackBuffers.get(key);
    if (cached) return Promise.resolve(cached);
    const pending = this.trackLoads.get(key);
    if (pending) return pending;

    const job = (async (): Promise<DecodedTrack | null> => {
      try {
        const res = await fetch(MUSIC_TRACK_FILES[key]);
        if (!res.ok) return null;
        const arr = await res.arrayBuffer();
        const ctx = this.context;
        if (!ctx || this.disposed) return null;
        const buffer = await ctx.decodeAudioData(arr);
        const { loopStart, loopEnd } = findLoopBounds(buffer);
        const decoded: DecodedTrack = { buffer, loopStart, loopEnd };
        this.trackBuffers.set(key, decoded);
        return decoded;
      } catch {
        return null;
      } finally {
        this.trackLoads.delete(key);
      }
    })();

    this.trackLoads.set(key, job);
    return job;
  }

  private fadeOutMusic(target: ActiveMusic | null): void {
    const ctx = this.context;
    if (!target || !ctx) return;
    const now = ctx.currentTime;
    target.gain.gain.cancelScheduledValues(now);
    target.gain.gain.setValueAtTime(target.gain.gain.value, now);
    target.gain.gain.linearRampToValueAtTime(0, now + CROSSFADE_SEC);
    const timer = window.setTimeout(() => {
      this.fadeTimers.delete(timer);
      try {
        target.source.stop();
      } catch {
        /* Already stopped. */
      }
      target.source.disconnect();
      target.gain.disconnect();
    }, Math.ceil((CROSSFADE_SEC + 0.06) * 1000));
    this.fadeTimers.add(timer);
  }

  private async ensureMusicPlaying(): Promise<void> {
    const ctx = this.context;
    if (
      this.disposed ||
      this.settings.muted ||
      document.hidden ||
      !ctx ||
      ctx.state !== 'running' ||
      !this.music
    ) {
      return;
    }
    const targetKey = this.desiredTrack;
    if (this.activeTrack === targetKey && this.activeMusic) return;

    const seq = ++this.transitionSeq;
    const decoded = await this.loadTrack(targetKey);
    if (
      !decoded ||
      this.disposed ||
      this.settings.muted ||
      document.hidden ||
      !this.context ||
      this.context.state !== 'running' ||
      !this.music ||
      seq !== this.transitionSeq ||
      this.desiredTrack !== targetKey
    ) {
      return;
    }

    const prev = this.activeMusic;
    const now = this.context.currentTime;
    const gain = this.context.createGain();
    const fadeIn = prev ? CROSSFADE_SEC : 0.25;
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(1, now + fadeIn);
    gain.connect(this.music);

    const source = this.context.createBufferSource();
    source.buffer = decoded.buffer;
    source.loop = true;
    source.loopStart = decoded.loopStart;
    source.loopEnd = decoded.loopEnd;
    source.connect(gain);
    source.start(now, decoded.loopStart);

    this.activeMusic = { key: targetKey, source, gain };
    this.activeTrack = targetKey;
    if (prev) this.fadeOutMusic(prev);
  }

  private loadSfx(key: Cue): Promise<AudioBuffer | null> {
    const cached = this.sfxBuffers.get(key);
    if (cached) return Promise.resolve(cached);
    const pending = this.sfxLoads.get(key);
    if (pending) return pending;

    const job = (async (): Promise<AudioBuffer | null> => {
      try {
        const res = await fetch(SFX_SPECS[key].file);
        if (!res.ok) return null;
        const arr = await res.arrayBuffer();
        const ctx = this.context;
        if (!ctx || this.disposed) return null;
        const buffer = await ctx.decodeAudioData(arr);
        this.sfxBuffers.set(key, buffer);
        return buffer;
      } catch {
        return null;
      } finally {
        this.sfxLoads.delete(key);
      }
    })();

    this.sfxLoads.set(key, job);
    return job;
  }

  private async preloadSfx(): Promise<void> {
    if (this.sfxPreloaded || this.disposed) return;
    this.sfxPreloaded = true;
    const keys = Object.keys(SFX_SPECS) as Cue[];
    await Promise.all(keys.map((key) => this.loadSfx(key)));
  }

  private playSample(
    bus: GainNode | null,
    buffer: AudioBuffer,
    spec: SfxSpec,
    time: number
  ): void {
    const ctx = this.context;
    if (!ctx || !bus || this.voices >= 48) return;
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    if (spec.jitter > 0) {
      src.playbackRate.value = 1 + (Math.random() * 2 - 1) * spec.jitter;
    }
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(spec.gain, time);
    src.connect(gain).connect(bus);
    this.voices++;
    src.onended = () => {
      src.disconnect();
      gain.disconnect();
      this.voices--;
    };
    src.start(time);
  }

  private weaponCue(weaponId: GameState['player']['weaponId']): Cue {
    switch (weaponId) {
      case 'dagger':
        return 'dagger';
      case 'hammer':
        return 'hammer';
      case 'arcane_lance':
        return 'lance';
      case 'scatter_staff':
        return 'scatter';
      case 'longsword':
      default:
        return 'sword';
    }
  }

  private cue(kind: Cue): void {
    const ctx = this.context;
    if (
      !ctx ||
      ctx.state !== 'running' ||
      this.settings.muted ||
      document.hidden
    )
      return;
    const t = ctx.currentTime;
    const spec = SFX_SPECS[kind];
    if (t - (this.lastCue.get(kind) ?? -10) < spec.minInterval) return;
    this.lastCue.set(kind, t);
    const bus = kind === 'click' || kind === 'pause' ? this.ui : this.effects;
    const sample = this.sfxBuffers.get(kind);
    if (sample) {
      this.playSample(bus, sample, spec, t);
    } else {
      void this.loadSfx(kind);
      // Lightweight fallback only before sample preload completes.
      if (kind === 'click') this.tone(bus, 76, t, 0.03, 0.04, 'triangle');
    }
    if (kind === 'hurt' || kind === 'death' || kind === 'boss_kill') {
      this.musicDuck?.gain.cancelScheduledValues(t);
      this.musicDuck?.gain.setValueAtTime(0.42, t);
      this.musicDuck?.gain.setTargetAtTime(1, t + 0.15, 0.18);
    }
  }

  sync(state: GameState): void {
    const prev = this.previous;
    if (this.phase !== state.phase) {
      const wasPhase = this.phase;
      this.phase = state.phase;
      this.panel.hidden = state.phase === 'playing' || state.phase === 'dying';
      this.applyMix();
      if (
        (wasPhase === 'playing' && state.phase === 'paused') ||
        (wasPhase === 'paused' && state.phase === 'playing')
      ) {
        this.cue('pause');
      }
    }
    if (state.phase !== 'dying' && state.phase !== 'ended') {
      const nextTrack = pickMusicTrack(state);
      if (nextTrack !== this.desiredTrack || this.activeTrack !== nextTrack) {
        this.desiredTrack = nextTrack;
        void this.ensureMusicPlaying();
      }
    }
    const relics = Object.values(state.player.relics).reduce(
      (sum, level) => sum + (level ?? 0),
      0
    );
    const dormantMimics = new Set<number>();
    for (const e of state.enemies) {
      if (e.mimic && e.dormant) dormantMimics.add(e.id);
    }
    const crateIds = new Set<number>();
    const openedChests = new Set<number>();
    for (const b of state.breakables) {
      if (b.kind === 'chest') {
        if (b.opened) openedChests.add(b.id);
      } else {
        crateIds.add(b.id);
      }
    }
    const barrelIds = new Set<number>();
    for (const h of state.hazards) {
      if (h.type === 'barrels') barrelIds.add(h.id);
    }
    const enemyProjIds = new Set<number>();
    for (const p of state.projectiles) {
      if (!p.friendly) enemyProjIds.add(p.id);
    }

    if (prev && state.elapsedTime > 0 && state.phase !== 'start') {
      if (state.phase === 'dying' && prev.phase !== 'dying') this.cue('death');
      if (state.phase === 'playing' && prev.phase === 'playing') {
        const sameFloor = state.floor === prev.floor;
        const sameRoom = sameFloor && state.currentRoomId === prev.room;

        if (state.player.swingCount > prev.swings) {
          this.cue(this.weaponCue(state.player.weaponId));
        }
        if (state.stats.damageTaken > prev.damage) this.cue('hurt');
        else if (state.player.hp > prev.hp) this.cue('heal');

        if (relics > prev.relics) this.cue('relic');
        if (state.stats.gemsEarned > prev.gems) this.cue('gem');
        else if (state.stats.coinsEarned > prev.coins) this.cue('coin');

        if (!sameFloor && state.floor > prev.floor) {
          this.cue('floor');
        } else if (state.stats.bossDefeated && !prev.bossDefeated) {
          this.cue('boss_kill');
        } else if (state.roomsClearedTotal > prev.cleared) {
          this.cue('room_clear');
        } else if (sameFloor && state.currentRoomId !== prev.room) {
          this.cue('door');
        }

        if (sameRoom) {
          if (state.stats.enemiesKilled > prev.kills) {
            this.cue('enemy_die');
          } else if (state.enemies.some((e) => e.hp < (prev.hits.get(e.id) ?? e.hp))) {
            this.cue('hit');
          }
          for (const id of prev.dormantMimics) {
            if (!dormantMimics.has(id) && state.enemies.some((e) => e.id === id)) {
              this.cue('mimic_wake');
              break;
            }
          }
          for (const id of prev.crateIds) {
            if (!crateIds.has(id)) {
              this.cue('crate_break');
              break;
            }
          }
          for (const id of openedChests) {
            if (!prev.openedChests.has(id)) {
              this.cue('chest_open');
              break;
            }
          }
          const barrelExploded = [...prev.barrelIds].some((id) => !barrelIds.has(id));
          if (barrelExploded || state.delayedBlasts.length < prev.blasts) {
            this.cue('explosion');
          }
          for (const id of enemyProjIds) {
            if (!prev.enemyProjIds.has(id)) {
              this.cue('enemy_shoot');
              break;
            }
          }
        }
      }
    }
    this.previous = {
      phase: state.phase,
      floor: state.floor,
      room: state.currentRoomId,
      swings: state.player.swingCount,
      damage: state.stats.damageTaken,
      coins: state.stats.coinsEarned,
      gems: state.stats.gemsEarned,
      cleared: state.roomsClearedTotal,
      hp: state.player.hp,
      kills: state.stats.enemiesKilled,
      bossDefeated: state.stats.bossDefeated,
      relics,
      blasts: state.delayedBlasts.length,
      hits: new Map(state.enemies.map((e) => [e.id, e.hp])),
      dormantMimics,
      crateIds,
      openedChests,
      barrelIds,
      enemyProjIds,
    };
  }

  private mountControls(): void {
    this.panel.className = 'audio-controls';
    this.panel.addEventListener('keydown', (event) => event.stopPropagation());
    this.panel.addEventListener('keyup', (event) => event.stopPropagation());
    const summary = document.createElement('summary');
    summary.textContent = 'Audio';
    this.panel.appendChild(summary);
    this.status.setAttribute('role', 'status');
    this.panel.appendChild(this.status);
    this.updateStatus();
    const mute = document.createElement('button');
    mute.type = 'button';
    const updateMute = () => {
      mute.textContent = this.settings.muted ? 'Unmute audio' : 'Mute audio';
      mute.setAttribute('aria-pressed', String(this.settings.muted));
    };
    updateMute();
    mute.addEventListener('click', () => {
      this.settings.muted = !this.settings.muted;
      updateMute();
      this.save();
      if (!this.settings.muted) void this.unlock();
    });
    this.panel.appendChild(mute);
    for (const key of ['music', 'effects'] as const) {
      const label = document.createElement('label');
      label.textContent = key === 'music' ? 'Music' : 'Effects';
      const range = document.createElement('input');
      range.type = 'range';
      range.min = '0';
      range.max = '100';
      range.value = String(Math.round(this.settings[key] * 100));
      range.addEventListener('input', () => {
        this.settings[key] = Number(range.value) / 100;
        this.save();
      });
      label.appendChild(range);
      this.panel.appendChild(label);
    }
    document.body.appendChild(this.panel);
  }

  private updateStatus(): void {
    this.status.textContent = this.settings.muted
      ? 'Audio muted'
      : this.context?.state === 'running'
        ? 'Sound on'
        : 'Interact to enable sound';
  }

  private save(): void {
    this.applyMix();
    this.updateStatus();
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.settings));
    } catch {
      /* Optional. */
    }
  }

  destroy(): void {
    this.disposed = true;
    this.transitionSeq += 1;
    this.listeners.abort();
    for (const timer of this.fadeTimers) window.clearTimeout(timer);
    this.fadeTimers.clear();
    if (this.activeMusic) {
      try {
        this.activeMusic.source.stop();
      } catch {
        /* Already stopped. */
      }
      this.activeMusic.source.disconnect();
      this.activeMusic.gain.disconnect();
      this.activeMusic = null;
    }
    this.activeTrack = null;
    void this.context?.close().catch(() => {});
    this.panel.remove();
  }
}
