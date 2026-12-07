import * as Phaser from 'phaser';
import { DungeonAudio } from './audio/dungeonAudio.ts';
import { ARENA_H, ARENA_W } from '../shared/game/constants.ts';
import { GameSimulation } from '../shared/game/simulation.ts';
import { getDailyTheme } from './config/theme.ts';
import { InputController } from './game/input.ts';
import { HybridDevvitAdapter } from './platform/adapter.ts';
import { resolvePostUtcDate } from './platform/postDate.ts';
import { DungeonScene } from './scenes/DungeonScene.ts';
import { GameUIController } from './ui/controller.ts';

async function bootstrap(): Promise<void> {
  const params = new URLSearchParams(window.location.search);
  const utcDate = await resolvePostUtcDate();
  // Always open on the menu; `?autostart=1` skips straight into a run (handy for testing).
  const autoStart = params.get('autostart') === '1';
  const theme = getDailyTheme(utcDate);

  const adapter = new HybridDevvitAdapter();
  const session = await adapter.loadSession(utcDate);

  // Phaser bakes text into textures, so make sure the pixel font is ready first.
  try {
    await Promise.all([
      document.fonts.load('16px "Pixelify Sans"'),
      document.fonts.load('700 16px "Pixelify Sans"'),
    ]);
  } catch {
    // Fall back to system fonts if the font can't load.
  }

  const sim = new GameSimulation(utcDate, session.profile);
  const audio = new DungeonAudio();

  let input: InputController | null = null;
  let uiController: GameUIController | null = null;

  const scene = new DungeonScene({
    sim,
    theme,
    onAudioSync: (state) => audio.sync(state),
    getInput: () => input,
    onHudSync: () => {
      uiController?.syncHud();
    },
  });

  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent: 'game-container',
    backgroundColor: '#120d14',
    pixelArt: true,
    antialias: false,
    roundPixels: true,
    scale: {
      mode: Phaser.Scale.RESIZE,
      autoCenter: Phaser.Scale.CENTER_BOTH,
      width: ARENA_W,
      height: ARENA_H,
    },
    scene: [scene],
  });

  const touchActionBtn = document.getElementById('touch-action-btn');
  input = new InputController(
    game.canvas,
    touchActionBtn,
    (clientX, clientY) => scene.screenToArena(clientX, clientY),
    () => {
      uiController?.showTouchButton();
    },
  );

  // Local-only developer helpers (never on Reddit): window.dungeonleDev.floor(3),
  // .fps(24), .snap(true), or ?floor=3&fps=24&snap=0 when a run starts.
  const isLocalDev = ['localhost', '127.0.0.1'].includes(window.location.hostname);
  const devFloor = Number(params.get('floor') ?? '');
  const initialFps = Number(params.get('fps') ?? '');
  const initialSnap = params.get('snap') !== '0';
  if (isLocalDev) {
    const fpsModes: Array<number | null> = [null, 30, 24, 15];
    const fpsModeIdx =
      Number.isFinite(initialFps) && fpsModes.includes(initialFps)
        ? fpsModes.indexOf(initialFps)
        : 0;
    scene.setVisualFpsCap(fpsModes[fpsModeIdx] ?? null);
    scene.setPixelSnapMode(initialSnap);

    const jump = (floor: number): string => {
      if (sim.state.phase !== 'playing') return 'Start a run first, then call floor(n).';
      sim.debugJumpToFloor(floor);
      return `Jumped to floor ${sim.state.floor}`;
    };
    const setFps = (fps: number | null): string => {
      scene.setVisualFpsCap(fps);
      return fps ? `Visual FPS capped at ${fps}` : 'Visual FPS uncapped';
    };
    const setSnap = (on: boolean): string => {
      scene.setPixelSnapMode(on);
      return `Pixel snap ${on ? 'ON' : 'OFF'}`;
    };
    Object.assign(window, { dungeonleDev: { floor: jump, fps: setFps, snap: setSnap } });

    // HUD button: skip to the next floor (keeps HP and relics).
    const pauseBtn = document.getElementById('hud-pause-btn');
    if (pauseBtn?.parentElement) {
      const skipBtn = document.createElement('button');
      skipBtn.type = 'button';
      skipBtn.className = 'hud-btn hud-dev-skip';
      skipBtn.textContent = 'Skip floor ⏭';
      skipBtn.title = 'Dev only: jump to the next floor';
      skipBtn.tabIndex = -1;
      // Don't take focus, or Space (attack) would press the button again.
      skipBtn.addEventListener('mousedown', (e) => e.preventDefault());
      skipBtn.addEventListener('click', () => {
        jump(sim.state.floor + 1);
        skipBtn.blur();
      });
      pauseBtn.parentElement.insertBefore(skipBtn, pauseBtn);
    }
    if (Number.isFinite(devFloor) && devFloor > 1) {
      const waitForRun = window.setInterval(() => {
        if (sim.state.phase === 'playing') {
          window.clearInterval(waitForRun);
          jump(devFloor);
        }
      }, 100);
    }
  }

  uiController = new GameUIController(
    utcDate,
    session.profile,
    session.leaderboard,
    session.subredditName,
    sim,
    adapter,
    input,
    autoStart,
  );
}

void bootstrap();
