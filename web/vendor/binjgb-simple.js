/*
 * Copyright (C) 2020 Ben Smith
 *
 * This software may be modified and distributed under the terms
 * of the MIT license.  See the LICENSE file for details.
 *
 *
 * Some code from GB-Studio, see LICENSE.gbstudio
 */
"use strict";

// User configurable.
// 黄泉津宿り supplies exactly one fixed ROM. Do not add a ROM picker here.
const ROM_FILENAME = './rom/yomotsu-yadori.gb';
// Use the same version for the player and its ROM to avoid mixing cached builds.
const ROM_CACHE_KEY = new URL(document.currentScript.src).search;
let diaryVersion;
const ENABLE_FAST_FORWARD = false;
const ENABLE_REWIND = false;
const ENABLE_PAUSE = false;
const ENABLE_SWITCH_PALETTES = false;
const OSGP_DEADZONE = 0.1;    // On screen gamepad deadzone range
const CGB_COLOR_CURVE = 2;    // 0: none, 1: Sameboy "Emulate Hardware" 2: Gambatte/Gameboy Online

// List of DMG palettes to switch between. By default it includes all 84
// built-in palettes. If you want to restrict this, change it to an array of
// the palettes you want to use and change DEFAULT_PALETTE_IDX to the index of the
// default palette in that list.
//
// Example: (only allow one palette with index 16):
//   const DEFAULT_PALETTE_IDX = 0;
//   const PALETTES = [16];
//
// Example: (allow three palettes, 16, 32, 64, with default 32):
//   const DEFAULT_PALETTE_IDX = 1;
//   const PALETTES = [16, 32, 64];
//
const DEFAULT_PALETTE_IDX = 79;
const PALETTES = [
  0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  10, 11, 12, 13, 14, 15, 16,
  17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33,
  34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50,
  51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67,
  68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83,
];

// It's probably OK to leave these alone. But you can tweak them to get better
// rewind performance.
const REWIND_FRAMES_PER_BASE_STATE = 45;  // How many delta frames until keyframe
const REWIND_BUFFER_CAPACITY = 4 * 1024 * 1024;  // Total rewind capacity
const REWIND_FACTOR = 1.5;    // How fast is rewind compared to normal speed
const REWIND_UPDATE_MS = 16;  // Rewind setInterval rate

// Probably OK to leave these alone too.
const AUDIO_FRAMES = 4096;      // Number of audio frames pushed per buffer
const AUDIO_LATENCY_SEC = 0.1;
const AUDIO_DIAGNOSTIC_VERSION = '20261208-audio-foreground-rearm-v5';
const MAX_UPDATE_SEC = 5 / 60;  // Max. time to run emulator per step (== 5 frames)

// Constants
const RESULT_OK = 0;
const RESULT_ERROR = 1;
const SCREEN_WIDTH = 160;
const SCREEN_HEIGHT = 144;
const CPU_TICKS_PER_SECOND = 4194304;
const EVENT_NEW_FRAME = 1;
const EVENT_AUDIO_BUFFER_FULL = 2;
const EVENT_UNTIL_TICKS = 4;

const $ = document.querySelector.bind(document);
let emulator = null;

const controllerEl = $('#controller');
const dpadEl = $('#controller_dpad');
const selectEl = $('#controller_select');
const startEl = $('#controller_start');
const bEl = $('#controller_b');
const aEl = $('#controller_a');
const startupHintEl = $('#startup-hint');
const saveWarningEl = $('#save-warning');
const canvasEl = $('#mainCanvas');
const audioRetryEl = $('#audio-retry');
const audioDiagnosticsEl = $('#audio-diagnostics');
const audioDiagnosticResultEl = $('#audio-diagnostic-result');

window.__yomotsuYadoriStartup = { state: 'loading', audio: 'pending', emulatorStarted: false };
let startupRequested = false;
let startupResources = null;

const binjgbPromise = Binjgb();

// Extract stuff from the vue.js implementation in demo.js.
class VM {
  constructor() {
    this.ticks = 0;
    this.paused_ = false;
    this.volume = 0.5;
    this.palIdx = DEFAULT_PALETTE_IDX;
    this.rewind = {
      minTicks: 0,
      maxTicks: 0,
    };
  }

  get paused() { return this.paused_; }
  set paused(newPaused) {
    let oldPaused = this.paused_;
    this.paused_ = newPaused;
    if (!emulator) return;
    if (newPaused == oldPaused) return;
    if (newPaused) {
      emulator.pause();
      this.ticks = emulator.ticks;
      this.rewind.minTicks = emulator.rewind.oldestTicks;
      this.rewind.maxTicks = emulator.rewind.newestTicks;
    } else {
      emulator.resume();
    }
  }

  togglePause() {
    this.paused = !this.paused;
  }

  updateExtRam() {
    if (!emulator) return;
    try {
      if (!window.DiaryStorage.save(localStorage, diaryVersion, emulator.getExtRam())) {
        saveWarningEl.textContent = newerDiaryMessage;
        saveWarningEl.hidden = false;
      } else {
        saveWarningEl.hidden = true;
      }
    } catch (error) {
      saveWarningEl.textContent = 'このブラウザーでは記録を保存できません。ページを閉じると記録は消えます。';
      saveWarningEl.hidden = false;
    }
  }
};

const vm = new VM();
const newerDiaryMessage = '新しい版の記録があるため、この版では読み込みや上書きができません。最新版を開いてください。';

function startEmulator(module, romBuffer, extRam, audioEnabled) {
  if (window.__yomotsuYadoriStartup.emulatorStarted) return;
  window.__yomotsuYadoriStartup.emulatorStarted = true;
  window.__yomotsuYadoriStartup.audio = audioEnabled ? 'enabled' : 'disabled';
  Emulator.start(module, romBuffer, extRam, audioEnabled);
  emulator.setDmgPalette();
  window.__yomotsuYadoriStartup.state = 'started';
  startupHintEl.hidden = true;
}

function startFromUserGesture() {
  if (window.__yomotsuYadoriStartup.emulatorStarted) return;
  if (startupRequested && !startupResources) return;
  startupRequested = true;
  // Invoke resume synchronously inside the trusted gesture before any await.
  // The bounded continuation below never prevents the emulator from starting.
  let resumePromise = null;
  if (Audio.ctx && Audio.ctx.state !== 'running') {
    try { resumePromise = Audio.ctx.resume(); } catch (error) { console.info('Audio could not be enabled:', error); }
  }
  const finish = () => {
    if (!startupResources) return;
    startEmulator(startupResources.module, startupResources.romBuffer, startupResources.extRam,
                  !!Audio.ctx && Audio.ctx.state === 'running');
  };
  if (resumePromise && typeof resumePromise.then === 'function') {
    Promise.race([resumePromise.catch(() => undefined), new Promise((resolve) => setTimeout(resolve, 250))])
      .then(finish);
  } else {
    finish();
  }
}

function isGameScreenEvent(event) {
  return event.currentTarget === canvasEl;
}

canvasEl.addEventListener('click', (event) => {
  if (!isGameScreenEvent(event)) return;
  event.preventDefault();
  canvasEl.focus();
  startFromUserGesture();
}, { passive: false });
canvasEl.addEventListener('keydown', (event) => {
  if (!isGameScreenEvent(event) || window.__yomotsuYadoriStartup.emulatorStarted) return;
  event.preventDefault();
  startFromUserGesture();
});

// Load the fixed ROM, but never advance it until the game screen receives a
// user gesture. This also covers browsers that permit autoplay: the page is
// intentionally idle until the user starts the game screen.
(async function go() {
  try {
    let response = await fetch(ROM_FILENAME + ROM_CACHE_KEY);
    if (!response.ok) throw new Error(`ROM HTTP ${response.status}`);
    let romBuffer = await response.arrayBuffer();
    let extRam = new Uint8Array(0);
    diaryVersion = window.DiaryStorage.romVersion(new Uint8Array(romBuffer));
    try {
      const loaded = window.DiaryStorage.load(localStorage, diaryVersion);
      extRam = loaded.ram;
      if (loaded.status === 'discarded' || loaded.status === 'newer') {
        saveWarningEl.textContent = loaded.status === 'newer' ? newerDiaryMessage :
          'セーブ形式が変わったため、以前の記録を削除しました。';
        saveWarningEl.hidden = false;
      } else if (loaded.status === 'migration-pending') {
        saveWarningEl.textContent = '以前の記録は読み込めましたが、新しい保存方法に移行できませんでした。';
        saveWarningEl.hidden = false;
      }
    } catch (error) {
      saveWarningEl.textContent = 'ブラウザーの記録を読み込めませんでした。';
      saveWarningEl.hidden = false;
    }
    const module = await binjgbPromise;
    startupResources = { module, romBuffer, extRam };
    window.__yomotsuYadoriStartup.state = 'waiting-for-user';
    if (startupRequested) startFromUserGesture();
  } catch (error) {
    window.__yomotsuYadoriStartup.state = 'error';
    const errorEl = $('#build-error');
    errorEl.textContent = String(error && error.stack || error);
    errorEl.hidden = false;
    startupHintEl.hidden = true;
  }
})();


// Copied from demo.js
function makeWasmBuffer(module, ptr, size) {
  return new Uint8Array(module.HEAP8.buffer, ptr, size);
}

class Emulator {
  static start(module, romBuffer, extRamBuffer, audioEnabled) {
    Emulator.stop();
    emulator = new Emulator(module, romBuffer, extRamBuffer, audioEnabled);
    emulator.run();
  }

  static stop() {
    if (emulator) {
      emulator.destroy();
      emulator = null;
    }
  }

  constructor(module, romBuffer, extRamBuffer, audioEnabled) {
    this.module = module;
    // Align size up to 32k.
    const size = (romBuffer.byteLength + 0x7fff) & ~0x7fff;
    this.romDataPtr = this.module._malloc(size);
    makeWasmBuffer(this.module, this.romDataPtr, size)
        .fill(0)
        .set(new Uint8Array(romBuffer));
    this.e = this.module._emulator_new_simple(
        this.romDataPtr, size, Audio.ctx ? Audio.ctx.sampleRate : 48000, AUDIO_FRAMES,
        CGB_COLOR_CURVE);
    if (this.e == 0) {
      throw new Error('Invalid ROM.');
    }

    this.audio = new Audio(module, this.e, audioEnabled);
    this.video = new Video(module, this.e, $('canvas'));
    this.rewind = new Rewind(module, this.e);
    this.rewindIntervalId = 0;

    this.lastRafSec = 0;
    this.leftoverTicks = 0;
    this.fps = 60;
    this.fastForward = false;

    if (extRamBuffer && extRamBuffer.byteLength > 0) {
      this.loadExtRam(extRamBuffer);
    }

    this.bindKeys();
    this.bindTouch();

    this.touchEnabled = 'ontouchstart' in document.documentElement;
    this.updateOnscreenGamepad();
  }

  destroy() {
    this.unbindTouch();
    this.unbindKeys();
    this.cancelAnimationFrame();
    clearInterval(this.rewindIntervalId);
    this.rewind.destroy();
    this.audio.destroy();
    this.module._emulator_delete(this.e);
    this.module._free(this.romDataPtr);
  }

  withNewFileData(fileDataPtr, cb) {
    const buffer = makeWasmBuffer(
        this.module, this.module._get_file_data_ptr(fileDataPtr),
        this.module._get_file_data_size(fileDataPtr));
    const result = cb(fileDataPtr, buffer);
    this.module._file_data_delete(fileDataPtr);
    this.module._free(fileDataPtr);
    return result;
  }

  withNewExtRamFileData(cb) {
    return this.withNewFileData(this.module._ext_ram_file_data_new(this.e), cb);
  }

  withNewStateFileData(cb) {
    return this.withNewFileData(this.module._state_file_data_new(this.e), cb);
  }

  loadExtRam(extRamBuffer) {
    this.withNewExtRamFileData((fileDataPtr, buffer) => {
      if (buffer.byteLength === extRamBuffer.byteLength) {
        buffer.set(new Uint8Array(extRamBuffer));
        this.module._emulator_read_ext_ram(this.e, fileDataPtr);
      }
    });
  }

  getExtRam() {
    return this.withNewExtRamFileData((fileDataPtr, buffer) => {
      this.module._emulator_write_ext_ram(this.e, fileDataPtr);
      return new Uint8Array(buffer);
    });
  }

  loadState() {
    const saveStateBuffer =
        new Uint8Array(JSON.parse(localStorage.getItem('yomotsu-yadori:saveState')));
    this.withNewStateFileData((fileDataPtr, buffer) => {
      if (buffer.byteLength === saveStateBuffer.byteLength) {
        buffer.set(new Uint8Array(saveStateBuffer));
        this.module._emulator_read_state(this.e, fileDataPtr);
      }
    });
  }

  saveState() {
    const saveStateBuffer = this.withNewStateFileData((fileDataPtr, buffer) => {
      this.module._emulator_write_state(this.e, fileDataPtr);
      return new Uint8Array(buffer);
    });
    localStorage.setItem('yomotsu-yadori:saveState', JSON.stringify(Array.from(saveStateBuffer)));
  }

  get isPaused() {
    return this.rafCancelToken === null;
  }

  pause() {
    if (!this.isPaused) {
      this.cancelAnimationFrame();
      this.audio.pause();
      this.beginRewind();
    }
  }

  resume() {
    if (this.isPaused) {
      this.endRewind();
      this.requestAnimationFrame();
      this.audio.resume();
    }
  }

  setBuiltinPalette(palIdx) {
    this.module._emulator_set_builtin_palette(this.e, PALETTES[palIdx]);
  }

  setDmgPalette() {
    // Original Game Boy green palette (ABGR u32 values).
    const white = 0xff8cdec6;
    const lightGray = 0xff63a584;
    const darkGray = 0xff396139;
    const black = 0xff101808;
    for (const type of [0, 1, 2]) {
      this.module._emulator_set_bw_palette_simple(
          this.e, type, white, lightGray, darkGray, black);
    }
  }

  get isRewinding() {
    return ENABLE_REWIND && this.rewind.isRewinding;
  }

  beginRewind() {
    if (!ENABLE_REWIND) { return; }
    this.rewind.beginRewind();
  }

  rewindToTicks(ticks) {
    if (!ENABLE_REWIND) { return; }
    if (this.rewind.rewindToTicks(ticks)) {
      this.runUntil(ticks);
      this.video.renderTexture();
    }
  }

  endRewind() {
    if (!ENABLE_REWIND) { return; }
    this.rewind.endRewind();
    this.lastRafSec = 0;
    this.leftoverTicks = 0;
    this.audio.startSec = 0;
  }

  set autoRewind(enabled) {
    if (!ENABLE_REWIND) { return; }
    if (enabled) {
      this.rewindIntervalId = setInterval(() => {
        const oldest = this.rewind.oldestTicks;
        const start = this.ticks;
        const delta =
            REWIND_FACTOR * REWIND_UPDATE_MS / 1000 * CPU_TICKS_PER_SECOND;
        const rewindTo = Math.max(oldest, start - delta);
        this.rewindToTicks(rewindTo);
        vm.ticks = emulator.ticks;
      }, REWIND_UPDATE_MS);
    } else {
      clearInterval(this.rewindIntervalId);
      this.rewindIntervalId = 0;
    }
  }

  requestAnimationFrame() {
    this.rafCancelToken = requestAnimationFrame(this.rafCallback.bind(this));
  }

  cancelAnimationFrame() {
    cancelAnimationFrame(this.rafCancelToken);
    this.rafCancelToken = null;
  }

  run() {
    this.requestAnimationFrame();
  }

  get ticks() {
    return this.module._emulator_get_ticks_f64(this.e);
  }

  runUntil(ticks) {
    while (true) {
      const event = this.module._emulator_run_until_f64(this.e, ticks);
      if (event & EVENT_NEW_FRAME) {
        this.rewind.pushBuffer();
        this.video.uploadTexture();
        if (!this.isRewinding) this.audio.stepHeartbeat();
      }
      if ((event & EVENT_AUDIO_BUFFER_FULL) && !this.isRewinding) {
        this.audio.pushBuffer();
      }
      if (event & EVENT_UNTIL_TICKS) {
        break;
      }
    }
    if (this.module._emulator_was_ext_ram_updated(this.e)) {
      vm.updateExtRam();
    }
  }

  rafCallback(startMs) {
    this.requestAnimationFrame();
    let deltaSec = 0;
    if (!this.isRewinding) {
      const startSec = startMs / 1000;
      deltaSec = Math.max(startSec - (this.lastRafSec || startSec), 0);

      const startTimeMs = performance.now();
      const deltaTicks =
          Math.min(deltaSec, MAX_UPDATE_SEC) * CPU_TICKS_PER_SECOND;
      let runUntilTicks = this.ticks + deltaTicks - this.leftoverTicks;
      this.runUntil(runUntilTicks);
      const deltaTimeMs = performance.now() - startTimeMs;
      const deltaTimeSec = deltaTimeMs / 1000;

      if (this.fastForward) {
        // Estimate how much faster we can run in fast-forward, keeping the
        // same rAF update rate.
        const speedUp = (deltaTicks / CPU_TICKS_PER_SECOND) / deltaTimeSec;
        const extraFrames = Math.floor(speedUp - deltaTimeSec);
        const extraTicks = extraFrames * deltaTicks;
        runUntilTicks = this.ticks + extraTicks - this.leftoverTicks;
        this.runUntil(runUntilTicks);
      }

      this.leftoverTicks = (this.ticks - runUntilTicks) | 0;
      this.lastRafSec = startSec;
    }
    const lerp = (from, to, alpha) => (alpha * from) + (1 - alpha) * to;
    this.fps = lerp(this.fps, Math.min(1 / deltaSec, 10000), 0.3);
    this.video.renderTexture();
  }

  updateOnscreenGamepad() {
    $('#controller').style.display = this.touchEnabled ? 'block' : 'none';
  }

  bindTouch() {
    this.touchFuncs = {
      'controller_b': this.setJoypB.bind(this),
      'controller_a': this.setJoypA.bind(this),
      'controller_start': this.setJoypStart.bind(this),
      'controller_select': this.setJoypSelect.bind(this),
    };

    this.boundButtonTouchStart = this.buttonTouchStart.bind(this);
    this.boundButtonTouchEnd = this.buttonTouchEnd.bind(this);
    selectEl.addEventListener('touchstart', this.boundButtonTouchStart);
    selectEl.addEventListener('touchend', this.boundButtonTouchEnd);
    startEl.addEventListener('touchstart', this.boundButtonTouchStart);
    startEl.addEventListener('touchend', this.boundButtonTouchEnd);
    bEl.addEventListener('touchstart', this.boundButtonTouchStart);
    bEl.addEventListener('touchend', this.boundButtonTouchEnd);
    aEl.addEventListener('touchstart', this.boundButtonTouchStart);
    aEl.addEventListener('touchend', this.boundButtonTouchEnd);

    this.boundDpadTouchStartMove = this.dpadTouchStartMove.bind(this);
    this.boundDpadTouchEnd = this.dpadTouchEnd.bind(this);
    dpadEl.addEventListener('touchstart', this.boundDpadTouchStartMove);
    dpadEl.addEventListener('touchmove', this.boundDpadTouchStartMove);
    dpadEl.addEventListener('touchend', this.boundDpadTouchEnd);

    this.boundTouchRestore = this.touchRestore.bind(this);
    window.addEventListener('touchstart', this.boundTouchRestore);
  }

  unbindTouch() {
    selectEl.removeEventListener('touchstart', this.boundButtonTouchStart);
    selectEl.removeEventListener('touchend', this.boundButtonTouchEnd);
    startEl.removeEventListener('touchstart', this.boundButtonTouchStart);
    startEl.removeEventListener('touchend', this.boundButtonTouchEnd);
    bEl.removeEventListener('touchstart', this.boundButtonTouchStart);
    bEl.removeEventListener('touchend', this.boundButtonTouchEnd);
    aEl.removeEventListener('touchstart', this.boundButtonTouchStart);
    aEl.removeEventListener('touchend', this.boundButtonTouchEnd);

    dpadEl.removeEventListener('touchstart', this.boundDpadTouchStartMove);
    dpadEl.removeEventListener('touchmove', this.boundDpadTouchStartMove);
    dpadEl.removeEventListener('touchend', this.boundDpadTouchEnd);

    window.removeEventListener('touchstart', this.boundTouchRestore);
  }

  buttonTouchStart(event) {
    if (event.currentTarget.id in this.touchFuncs) {
      this.touchFuncs[event.currentTarget.id](true);
      event.currentTarget.classList.add('btnPressed');
      event.preventDefault();
    }
  }

  buttonTouchEnd(event) {
    if (event.currentTarget.id in this.touchFuncs) {
      this.touchFuncs[event.currentTarget.id](false);
      event.currentTarget.classList.remove('btnPressed');
      event.preventDefault();
    }
  }

  dpadTouchStartMove(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = (2 * (event.targetTouches[0].clientX - rect.left)) / rect.width - 1;
    const y = (2 * (event.targetTouches[0].clientY - rect.top)) / rect.height - 1;

    if (Math.abs(x) > OSGP_DEADZONE) {
      if (y > x && y < -x) {
        this.setJoypLeft(true);
        this.setJoypRight(false);
      } else if (y < x && y > -x) {
        this.setJoypLeft(false);
        this.setJoypRight(true);
      }
    } else {
      this.setJoypLeft(false);
      this.setJoypRight(false);
    }

    if (Math.abs(y) > OSGP_DEADZONE) {
      if (x > y && x < -y) {
        this.setJoypUp(true);
        this.setJoypDown(false);
      } else if (x < y && x > -y) {
        this.setJoypUp(false);
        this.setJoypDown(true);
      }
    } else {
      this.setJoypUp(false);
      this.setJoypDown(false);
    }
    event.preventDefault();
  }

  dpadTouchEnd(event) {
    this.setJoypLeft(false);
    this.setJoypRight(false);
    this.setJoypUp(false);
    this.setJoypDown(false);
    event.preventDefault();
  }

  touchRestore() {
    this.touchEnabled = true;
    this.updateOnscreenGamepad();
  }

  bindKeys() {
    this.keyFuncs = {
      'ArrowDown': this.setJoypDown.bind(this),
      'ArrowLeft': this.setJoypLeft.bind(this),
      'ArrowRight': this.setJoypRight.bind(this),
      'ArrowUp': this.setJoypUp.bind(this),
      'KeyZ': this.setJoypB.bind(this),
      'KeyX': this.setJoypA.bind(this),
      'Enter': this.setJoypStart.bind(this),
      'Tab': this.setJoypSelect.bind(this),
      'Backspace': this.keyRewind.bind(this),
      'Space': this.keyPause.bind(this),
      'BracketLeft': this.keyPrevPalette.bind(this),
      'BracketRight': this.keyNextPalette.bind(this),
      'ShiftLeft': this.setFastForward.bind(this),
      'F6': this.saveState.bind(this),
      'F9': this.loadState.bind(this),
    };
    this.boundKeyDown = this.keyDown.bind(this);
    this.boundKeyUp = this.keyUp.bind(this);

    window.addEventListener('keydown', this.boundKeyDown);
    window.addEventListener('keyup', this.boundKeyUp);
  }

  unbindKeys() {
    window.removeEventListener('keydown', this.boundKeyDown);
    window.removeEventListener('keyup', this.boundKeyUp);
  }

  keyDown(event) {
    if (event.code in this.keyFuncs) {
      if (this.touchEnabled) {
        this.touchEnabled = false;
        this.updateOnscreenGamepad();
      }
      this.keyFuncs[event.code](true);
      event.preventDefault();
    }
  }

  keyUp(event) {
    if (event.code in this.keyFuncs) {
      this.keyFuncs[event.code](false);
      event.preventDefault();
    }
  }

  keyRewind(isKeyDown) {
    if (!ENABLE_REWIND) { return; }
    if (this.isRewinding !== isKeyDown) {
      if (isKeyDown) {
        vm.paused = true;
        this.autoRewind = true;
      } else {
        this.autoRewind = false;
        vm.paused = false;
      }
    }
  }

  keyPause(isKeyDown) {
    if (!ENABLE_PAUSE) { return; }
    if (isKeyDown) vm.togglePause();
  }

  keyPrevPalette(isKeyDown) {
    if (!ENABLE_SWITCH_PALETTES) { return; }
    if (isKeyDown) {
      vm.palIdx = (vm.palIdx + PALETTES.length - 1) % PALETTES.length;
      emulator.setBuiltinPalette(vm.palIdx);
    }
  }

  keyNextPalette(isKeyDown) {
    if (!ENABLE_SWITCH_PALETTES) { return; }
    if (isKeyDown) {
      vm.palIdx = (vm.palIdx + 1) % PALETTES.length;
      emulator.setBuiltinPalette(vm.palIdx);
    }
  }

  setFastForward(isKeyDown) {
    if (!ENABLE_FAST_FORWARD) { return; }
    this.fastForward = isKeyDown;
  }

  setJoypDown(set) { this.module._set_joyp_down(this.e, set); }
  setJoypUp(set) { this.module._set_joyp_up(this.e, set); }
  setJoypLeft(set) { this.module._set_joyp_left(this.e, set); }
  setJoypRight(set) { this.module._set_joyp_right(this.e, set); }
  setJoypSelect(set) { this.module._set_joyp_select(this.e, set); }
  setJoypStart(set) { this.module._set_joyp_start(this.e, set); }
  setJoypB(set) { this.module._set_joyp_B(this.e, set); }
  setJoypA(set) { this.module._set_joyp_A(this.e, set); }
}

class Audio {
  constructor(module, e, started) {
    this.started = !!started && !!Audio.ctx && Audio.ctx.state === 'running';
    this.destroyed = false;
    this.intentionalSuspend = false;
    this.hidden = false;
    this.recoveryPending = false;
    this.recoveryAttempt = 0;
    this.bufferPushes = 0;
    this.lastBufferFrames = 0;
    this.module = module;
    this.e = e;
    this.heartbeat = window.GameHeartbeat ? new window.GameHeartbeat(module, e) : null;
    this.buffer = makeWasmBuffer(
        this.module, this.module._get_audio_buffer_ptr(e),
        this.module._get_audio_buffer_capacity(e));
    this.startSec = 0;
    this.analyser = null;
    if (Audio.ctx) {
      this.analyser = Audio.ctx.createAnalyser();
      this.analyser.fftSize = 256;
      this.analyser.connect(Audio.ctx.destination);
      window.__yomotsuYadoriAudio = {
        version: AUDIO_DIAGNOSTIC_VERSION,
        contextState: Audio.ctx.state,
        sampleRate: Audio.ctx.sampleRate,
        recoveryState: 'idle',
        resumeResult: 'not-requested',
        bufferPushes: 0,
        lastBufferFrames: 0,
        recoveryAttempt: 0,
        foregroundResumeCount: 0,
        manualRetryClicks: 0,
        foregroundSuspendState: 'idle',
        readLevel: () => {
          const data = new Uint8Array(this.analyser.frequencyBinCount);
          this.analyser.getByteTimeDomainData(data);
          return Math.max(...data.map((value) => Math.abs(value - 128)));
        },
      };
    }
    this.stateGeneration = 1;
    const generation = this.stateGeneration;
    this.boundStateChange = () => {
      if (this.destroyed || !Audio.ctx) return;
      if (generation !== this.stateGeneration) return;
      this.handleStateChange();
    };
    if (Audio.ctx) Audio.ctx.addEventListener('statechange', this.boundStateChange);
    if (Audio.ctx && !this.started) audioRetryEl.style.display = 'inline-block';
    this.resume();

  }

  get sampleRate() { return Audio.ctx ? Audio.ctx.sampleRate : 48000; }

  handleStateChange() {
    this.updateDiagnostics({contextState: Audio.ctx.state, statechangeAt: Audio.ctx.currentTime});
    if (this.recoveryPending || this.intentionalSuspend || this.hidden || vm.paused) return;
    if (Audio.ctx.state === 'running') this.markRunning();
    else this.showRetry();
  }

  updateDiagnostics(fields) {
    if (window.__yomotsuYadoriAudio) Object.assign(window.__yomotsuYadoriAudio, fields);
  }

  markRunning(resetSchedule = true) {
    this.started = true;
    if (resetSchedule) this.startSec = 0;
    this.updateDiagnostics({contextState: 'running', sampleRate: Audio.ctx.sampleRate,
      recoveryState: 'verified'});
    audioRetryEl.style.display = 'none';
  }

  showRetry() {
    this.started = false;
    this.updateDiagnostics({contextState: Audio.ctx ? Audio.ctx.state : 'unavailable',
      recoveryState: 'retry-required'});
    audioRetryEl.style.display = 'inline-block';
  }

  stepHeartbeat() {
    const context = this.started && !this.hidden && !this.intentionalSuspend
      ? Audio.ctx : null;
    this.heartbeat?.step(context, this.analyser);
  }

  pushBuffer() {
    if (!this.started || !Audio.ctx || Audio.ctx.state !== 'running') { return; }
    const nowSec = Audio.ctx.currentTime;
    const nowPlusLatency = nowSec + AUDIO_LATENCY_SEC;
    const volume = vm.volume;
    this.startSec = (this.startSec || nowPlusLatency);
    if (this.startSec >= nowSec) {
      const buffer = Audio.ctx.createBuffer(2, AUDIO_FRAMES, this.sampleRate);
      const channel0 = buffer.getChannelData(0);
      const channel1 = buffer.getChannelData(1);
      for (let i = 0; i < AUDIO_FRAMES; i++) {
        channel0[i] = this.buffer[2 * i] * volume / 255;
        channel1[i] = this.buffer[2 * i + 1] * volume / 255;
      }
      const bufferSource = Audio.ctx.createBufferSource();
      bufferSource.buffer = buffer;
      bufferSource.connect(this.analyser || Audio.ctx.destination);
      bufferSource.start(this.startSec);
      this.bufferPushes += 1;
      this.lastBufferFrames = AUDIO_FRAMES;
      this.updateDiagnostics({bufferPushes: this.bufferPushes,
        lastBufferFrames: this.lastBufferFrames, lastBufferAt: nowSec});
      const bufferSec = AUDIO_FRAMES / this.sampleRate;
      this.startSec += bufferSec;
    } else {
      console.log(
          'Resetting audio (' + this.startSec.toFixed(2) + ' < ' +
          nowSec.toFixed(2) + ')');
      this.startSec = nowPlusLatency;
    }
  }

  pause() {
    this.heartbeat?.stopAll();
    this.cancelRecovery();
    if (!this.started || !Audio.ctx) { return; }
    this.intentionalSuspend = true;
    const suspended = Audio.ctx.suspend();
    if (suspended && typeof suspended.finally === 'function') {
      suspended.finally(() => { this.intentionalSuspend = false; });
    } else {
      this.intentionalSuspend = false;
    }
  }

  resume(updateUi = true, expectedContext = Audio.ctx, expectedAttempt = null) {
    const requestedContext = expectedContext;
    if (!requestedContext || Audio.ctx !== requestedContext) return Promise.resolve(false);
    this.intentionalSuspend = false;
    this.updateDiagnostics({resumeResult: 'pending', contextState: requestedContext.state,
      sampleRate: requestedContext.sampleRate});
    let request;
    try { request = requestedContext.resume(); } catch (error) { request = Promise.reject(error); }
    return Promise.resolve(request).then(() => {
      if (this.destroyed || Audio.ctx !== requestedContext ||
          (expectedAttempt !== null && expectedAttempt !== this.recoveryAttempt)) return false;
      if (requestedContext.state !== 'running') {
        this.updateDiagnostics({resumeResult: 'resolved-nonrunning', contextState: requestedContext.state});
        if (updateUi) this.showRetry();
        return false;
      }
      this.updateDiagnostics({resumeResult: 'resolved-running', contextState: requestedContext.state});
      if (updateUi) this.markRunning();
      return true;
    }).catch(() => {
      if (this.destroyed || Audio.ctx !== requestedContext ||
          (expectedAttempt !== null && expectedAttempt !== this.recoveryAttempt)) return false;
      this.updateDiagnostics({resumeResult: 'rejected', contextState: requestedContext.state});
      if (updateUi) this.showRetry();
      return false;
    });
  }

  recreateContext() {
    this.heartbeat?.stopAll();
    if (typeof AudioContext === 'undefined') return false;
    const oldContext = Audio.ctx;
    let newContext;
    try {
      const options = oldContext && oldContext.sampleRate ? {sampleRate: oldContext.sampleRate} : undefined;
      newContext = new AudioContext(options);
    } catch (error) {
      try { newContext = new AudioContext(); } catch (retryError) { return false; }
    }
    if (oldContext && this.boundStateChange && typeof oldContext.removeEventListener === 'function') {
      oldContext.removeEventListener('statechange', this.boundStateChange);
    }
    this.stateGeneration += 1;
    Audio.ctx = newContext;
    // A fresh context has its own clock. Do not carry a schedule from the
    // closed context into it, or the first output buffer can be queued far in
    // the future while recovery is being verified.
    this.startSec = 0;
    if (this.analyser) this.analyser.disconnect();
    this.analyser = newContext.createAnalyser();
    this.analyser.fftSize = 256;
    this.analyser.connect(newContext.destination);
    if (window.__yomotsuYadoriAudio) {
      window.__yomotsuYadoriAudio.contextState = newContext.state;
      window.__yomotsuYadoriAudio.sampleRate = newContext.sampleRate;
      window.__yomotsuYadoriAudio.readLevel = () => {
        const data = new Uint8Array(this.analyser.frequencyBinCount);
        this.analyser.getByteTimeDomainData(data);
        return Math.max(...data.map((value) => Math.abs(value - 128)));
      };
    }
    if (oldContext && oldContext !== newContext && typeof oldContext.close === 'function') {
      const closed = oldContext.close();
      if (closed && typeof closed.catch === 'function') closed.catch(() => undefined);
    }
    const generation = this.stateGeneration;
    this.boundStateChange = () => {
      if (this.destroyed || !Audio.ctx || generation !== this.stateGeneration) return;
      this.handleStateChange();
    };
    newContext.addEventListener('statechange', this.boundStateChange);
    this.updateDiagnostics({recoveryState: 'context-recreated', contextState: newContext.state,
      sampleRate: newContext.sampleRate});
    return true;
  }

  recoverFromPageResume(allowRecreate = false, rearmOutput = false) {
    if (this.destroyed || !Audio.ctx || vm.paused || this.hidden || this.recovering) return;
    this.recovering = true;
    const attempt = ++this.recoveryAttempt;
    this.recoveryPending = true;
    this.updateDiagnostics({recoveryState: 'recovering', recoveryAttempt: attempt,
      recoveryFailure: 'pending', resumeResult: 'not-requested', recoveryClockCheck: 'pending',
      recoveryBufferCheck: 'pending', recoveryClockAfter: null,
      recoveryBuffersBefore: this.bufferPushes, recoveryBuffersAfter: this.bufferPushes,
      ...(allowRecreate ? {manualRetryClicks: (window.__yomotsuYadoriAudio.manualRetryClicks || 0) + 1} :
        {foregroundResumeCount: (window.__yomotsuYadoriAudio.foregroundResumeCount || 0) + 1}),
      recoveryMode: allowRecreate ? 'manual-recreate' : rearmOutput ? 'foreground-rearm' : 'automatic',
      foregroundSuspendState: 'not-needed',
      recoveryClockBefore: Audio.ctx.currentTime});
    if (allowRecreate && !this.recreateContext()) {
      this.updateDiagnostics({recoveryFailure: 'context-recreate-failed'});
      this.finishRecovery(attempt, false);
      return;
    }
    const context = Audio.ctx;
    const requiresBufferCheck = !!this.buffer && typeof context.createBuffer === 'function';
    let settled = false;
    const fail = () => {
      if (settled || this.destroyed || attempt !== this.recoveryAttempt) return;
      settled = true;
      this.finishRecovery(attempt, false);
    };
    const success = () => {
      if (settled || this.destroyed || attempt !== this.recoveryAttempt) return;
      settled = true;
      this.finishRecovery(attempt, true);
    };
    const startResume = () => {
      const before = context.currentTime;
      const buffersBefore = this.bufferPushes;
      this.updateDiagnostics({recoveryClockBefore: before, recoveryBuffersBefore: buffersBefore});
      // Do not wait forever for a WebKit resume promise. A later resolution is
      // ignored after the bounded retry state has been shown.
      const timeout = setTimeout(() => {
        if (this.destroyed || attempt !== this.recoveryAttempt || Audio.ctx !== context) return;
        const diagnostics = window.__yomotsuYadoriAudio || {};
        const clockAdvanced = context.currentTime > before;
        const bufferQueued = this.bufferPushes > buffersBefore;
        const failure = diagnostics.resumeResult === 'pending' ? 'resume-timeout' :
          (context.state !== 'running' ?
            (diagnostics.resumeResult === 'resolved-nonrunning' ? 'resume-nonrunning' : 'context-not-running') :
            (!clockAdvanced ? 'clock-stalled' :
              (requiresBufferCheck && !bufferQueued ? 'buffer-not-queued' : 'recovery-timeout')));
        this.updateDiagnostics({recoveryClockCheck: clockAdvanced ? 'advanced' : 'stalled',
          recoveryBufferCheck: requiresBufferCheck ? (bufferQueued ? 'queued' : 'not-queued') : 'not-available',
          recoveryClockAfter: context.currentTime, recoveryFailure: failure});
        fail();
      }, 700);
      this.recoveryTimer = timeout;
      this.resume(false, context, attempt).then((resumed) => {
        if (this.destroyed || settled || attempt !== this.recoveryAttempt || Audio.ctx !== context) return;
        if (!resumed) {
          this.updateDiagnostics({recoveryFailure: (window.__yomotsuYadoriAudio && window.__yomotsuYadoriAudio.resumeResult) === 'resolved-nonrunning' ?
            'resume-nonrunning' : 'resume-rejected'});
          fail();
          return;
        }
        // Let the normal emulator loop produce the next PCM buffer. Do not
        // replay the old WASM contents merely to probe the new context.
        this.started = true;
        this.updateDiagnostics({recoveryBuffersBefore: buffersBefore,
          recoveryBuffersAfter: this.bufferPushes});
        const checkOutput = () => {
          if (this.destroyed || settled || attempt !== this.recoveryAttempt || Audio.ctx !== context) return;
          const clockAdvanced = context.currentTime > before;
          const bufferQueued = this.bufferPushes > buffersBefore;
          this.updateDiagnostics({recoveryClockCheck: clockAdvanced ? 'advanced' : 'stalled',
            recoveryBufferCheck: requiresBufferCheck ? (bufferQueued ? 'queued' : 'not-queued') : 'not-available',
            recoveryClockAfter: context.currentTime});
          if (context.state === 'running' && clockAdvanced && (!requiresBufferCheck || bufferQueued)) {
            clearTimeout(timeout);
            success();
          } else if (context.state !== 'running') {
            this.updateDiagnostics({recoveryFailure: 'context-not-running'});
            fail();
          } else {
            setTimeout(checkOutput, 50);
          }
        };
        checkOutput();
      }, fail);
    };

    // On iOS, an interrupted output may remain marked running even though
    // its audio clock is stopped. Re-arm the same context in the foreground
    // and only resume after suspend has really completed.
    if (!rearmOutput || (context.state !== 'running' && context.state !== 'interrupted')) {
      startResume();
      return;
    }
    const active = () => !settled && !this.destroyed && attempt === this.recoveryAttempt &&
      Audio.ctx === context && !this.hidden && !vm.paused;
    const suspendFailed = (state) => {
      if (!active()) return;
      this.updateDiagnostics({foregroundSuspendState: state, recoveryFailure: 'foreground-suspend-' + state});
      fail();
    };
    this.updateDiagnostics({foregroundSuspendState: 'requested'});
    this.recoveryTimer = setTimeout(() => suspendFailed('timeout'), 400);
    let request;
    try { request = context.suspend(); } catch (error) { suspendFailed('rejected'); return; }
    Promise.resolve(request).then(() => {
      if (!active()) return;
      if (context.state !== 'suspended') {
        suspendFailed('not-suspended');
        return;
      }
      clearTimeout(this.recoveryTimer);
      this.updateDiagnostics({foregroundSuspendState: 'completed'});
      startResume();
    }, () => suspendFailed('rejected'));
  }

  finishRecovery(attempt, success) {
    if (attempt !== this.recoveryAttempt || this.destroyed) return;
    if (this.recoveryTimer) clearTimeout(this.recoveryTimer);
    this.recoveryTimer = 0;
    this.recovering = false;
    if (success) {
      this.recoveryPending = false;
      this.updateDiagnostics({recoveryState: 'verified', recoveryFailure: 'none', recoveryClockAfter: Audio.ctx.currentTime});
      this.markRunning(false);
    } else {
      // Keep late running events from being mistaken for a verified clock.
      this.showRetry();
      this.updateDiagnostics({recoveryState: 'retry-required'});
    }
  }

  cancelRecovery() {
    this.recoveryAttempt += 1;
    this.recoveryPending = false;
    this.recovering = false;
    if (this.recoveryTimer) clearTimeout(this.recoveryTimer);
    this.recoveryTimer = 0;
    this.updateDiagnostics({recoveryState: 'cancelled'});
  }

  destroy() {
    this.heartbeat?.stopAll();
    this.cancelRecovery();
    this.destroyed = true;
    if (Audio.ctx) Audio.ctx.removeEventListener('statechange', this.boundStateChange);
    this.buffer = null;
    this.started = false;
  }
}

Audio.ctx = typeof AudioContext === 'undefined' ? null : new AudioContext;
audioRetryEl.addEventListener('click', () => {
  if (emulator && emulator.audio) emulator.audio.recoverFromPageResume(true);
});

let audioDiagnosticRun = 0;
function formatAudioDiagnostic() {
  const state = window.__yomotsuYadoriAudio;
  if (!state) return 'Audio diagnostics\nAudio state is not available yet.';
  const heartbeat = emulator?.audio?.heartbeat;
  return [
    `Audio diagnostics (${state.version || 'unknown'})`,
    `Recovery: ${state.recoveryState || 'unknown'}; mode: ${state.recoveryMode || 'none'}; failure: ${state.recoveryFailure || 'none'}`,
    `Foreground suspend: ${state.foregroundSuspendState || 'none'}`,
    `Foreground resumes: ${state.foregroundResumeCount || 0}; retry taps: ${state.manualRetryClicks || 0}`,
    `Last resume: ${state.resumeResult || 'unknown'}`,
    `心音: ${heartbeat?.lastOutput || '未再生'}（録音の再生回数: ${heartbeat?.recordedPlays ?? 0}）`,
    `Context: ${state.contextState || 'unknown'}; clock: ${typeof state.recoveryClockAfter === 'number' ? state.recoveryClockAfter.toFixed(3) : 'n/a'} s`,
    `Checks: clock=${state.recoveryClockCheck || 'n/a'}; buffer=${state.recoveryBufferCheck || 'n/a'}`,
    `Buffers: ${state.bufferPushes || 0} (+BUFFER_DELTA); level max: LEVEL_MAX; volume: ${typeof vm.volume === 'number' ? vm.volume.toFixed(2) : 'n/a'}`,
  ].join('\n');
}

if (typeof audioDiagnosticsEl !== 'undefined' && audioDiagnosticsEl) audioDiagnosticsEl.addEventListener('click', async () => {
  const run = ++audioDiagnosticRun;
  audioDiagnosticsEl.disabled = true;
  const before = window.__yomotsuYadoriAudio && window.__yomotsuYadoriAudio.bufferPushes || 0;
  const levels = [];
  const started = performance.now();
  while (performance.now() - started < 250) {
    const state = window.__yomotsuYadoriAudio;
    if (state && typeof state.readLevel === 'function') levels.push(Number(state.readLevel()) || 0);
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  if (run !== audioDiagnosticRun) return;
  const state = window.__yomotsuYadoriAudio || {};
  const levelMax = levels.length ? Math.max(...levels) : 0;
  const bufferDelta = Math.max(0, (state.bufferPushes || 0) - before);
  let text = formatAudioDiagnostic().replace('BUFFER_DELTA', String(bufferDelta)).replace('LEVEL_MAX', String(levelMax));
  if (!levels.length) text += '\nNo analyser snapshot was available.';
  audioDiagnosticResultEl.textContent = text + (levelMax > 0 ? '\nNon-zero signal observed in snapshot interval.' : '\nNo non-zero signal observed in snapshot interval.');
  audioDiagnosticResultEl.hidden = false;
  audioDiagnosticsEl.setAttribute('aria-expanded', 'true');
  try {
    await navigator.clipboard.writeText(text);
    audioDiagnosticResultEl.textContent += '\nCopied to clipboard.';
  } catch (error) {
    audioDiagnosticResultEl.textContent += '\nCopy unavailable; screenshot this result.';
  }
  audioDiagnosticsEl.disabled = false;
});

function noteAudioPageHidden() {
  if (emulator && emulator.audio && !emulator.audio.hidden) {
    emulator.audio.hidden = true;
    emulator.audio.heartbeat?.stopAll();
    emulator.audio.cancelRecovery();
  }
}

function recoverAudioAfterPageResume() {
  if (document.visibilityState === 'hidden' || !emulator || !emulator.audio || !emulator.audio.hidden) return;
  emulator.audio.hidden = false;
  emulator.audio.recoverFromPageResume(false, true);
}

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') recoverAudioAfterPageResume();
  else noteAudioPageHidden();
});
window.addEventListener('pagehide', noteAudioPageHidden);
window.addEventListener('pageshow', recoverAudioAfterPageResume);

class Video {
  constructor(module, e, el) {
    this.module = module;
    // iPhone Safari doesn't upscale using image-rendering: pixelated on webgl
    // canvases. See https://bugs.webkit.org/show_bug.cgi?id=193895.
    // For now, default to Canvas2D.
    if (window.navigator.userAgent.match(/iPhone|iPad/)) {
      this.renderer = new Canvas2DRenderer(el);
    } else {
      try {
        this.renderer = new WebGLRenderer(el);
      } catch (error) {
        console.log(`Error creating WebGLRenderer: ${error}`);
        this.renderer = new Canvas2DRenderer(el);
      }
    }
    this.buffer = makeWasmBuffer(
        this.module, this.module._get_frame_buffer_ptr(e),
        this.module._get_frame_buffer_size(e));
  }

  uploadTexture() {
    this.renderer.uploadTexture(this.buffer);
  }

  renderTexture() {
    this.renderer.renderTexture();
  }
}

class Canvas2DRenderer {
  constructor(el) {
    this.ctx = el.getContext('2d');
    this.imageData = this.ctx.createImageData(el.width, el.height);
  }

  renderTexture() {
    this.ctx.putImageData(this.imageData, 0, 0);
  }

  uploadTexture(buffer) {
    this.imageData.data.set(buffer);
  }
}

class WebGLRenderer {
  constructor(el) {
    const gl = this.gl = el.getContext('webgl', {preserveDrawingBuffer: true});
    if (gl === null) {
      throw new Error('unable to create webgl context');
    }

    const w = SCREEN_WIDTH / 256;
    const h = SCREEN_HEIGHT / 256;
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
      -1, -1,  0, h,
      +1, -1,  w, h,
      -1, +1,  0, 0,
      +1, +1,  w, 0,
    ]), gl.STATIC_DRAW);

    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(
        gl.TEXTURE_2D, 0, gl.RGBA, 256, 256, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);

    function compileShader(type, source) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        throw new Error(`compileShader failed: ${gl.getShaderInfoLog(shader)}`);
      }
      return shader;
    }

    const vertexShader = compileShader(gl.VERTEX_SHADER,
       `attribute vec2 aPos;
        attribute vec2 aTexCoord;
        varying highp vec2 vTexCoord;
        void main(void) {
          gl_Position = vec4(aPos, 0.0, 1.0);
          vTexCoord = aTexCoord;
        }`);
    const fragmentShader = compileShader(gl.FRAGMENT_SHADER,
       `varying highp vec2 vTexCoord;
        uniform sampler2D uSampler;
        void main(void) {
          gl_FragColor = texture2D(uSampler, vTexCoord);
        }`);

    const program = gl.createProgram();
    gl.attachShader(program, vertexShader);
    gl.attachShader(program, fragmentShader);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(`program link failed: ${gl.getProgramInfoLog(program)}`);
    }
    gl.useProgram(program);

    const aPos = gl.getAttribLocation(program, 'aPos');
    const aTexCoord = gl.getAttribLocation(program, 'aTexCoord');
    const uSampler = gl.getUniformLocation(program, 'uSampler');

    gl.enableVertexAttribArray(aPos);
    gl.enableVertexAttribArray(aTexCoord);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, gl.FALSE, 16, 0);
    gl.vertexAttribPointer(aTexCoord, 2, gl.FLOAT, gl.FALSE, 16, 8);
    gl.uniform1i(uSampler, 0);
  }

  renderTexture() {
    this.gl.clearColor(0.5, 0.5, 0.5, 1.0);
    this.gl.clear(this.gl.COLOR_BUFFER_BIT);
    this.gl.drawArrays(this.gl.TRIANGLE_STRIP, 0, 4);
  }

  uploadTexture(buffer) {
    this.gl.texSubImage2D(
        this.gl.TEXTURE_2D, 0, 0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, this.gl.RGBA,
        this.gl.UNSIGNED_BYTE, buffer);
  }
}

class Rewind {
  constructor(module, e) {
    this.module = module;
    this.e = e;
    this.joypadBufferPtr = this.module._joypad_new();
    this.statePtr = 0;
    this.bufferPtr = this.module._rewind_new_simple(
        e, REWIND_FRAMES_PER_BASE_STATE, REWIND_BUFFER_CAPACITY);
    this.module._emulator_set_default_joypad_callback(e, this.joypadBufferPtr);
  }

  destroy() {
    this.module._rewind_delete(this.bufferPtr);
    this.module._joypad_delete(this.joypadBufferPtr);
  }

  get oldestTicks() {
    return this.module._rewind_get_oldest_ticks_f64(this.bufferPtr);
  }

  get newestTicks() {
    return this.module._rewind_get_newest_ticks_f64(this.bufferPtr);
  }

  pushBuffer() {
    if (!this.isRewinding) {
      this.module._rewind_append(this.bufferPtr, this.e);
    }
  }

  get isRewinding() {
    return this.statePtr !== 0;
  }

  beginRewind() {
    if (this.isRewinding) return;
    this.statePtr =
        this.module._rewind_begin(this.e, this.bufferPtr, this.joypadBufferPtr);
  }

  rewindToTicks(ticks) {
    if (!this.isRewinding) return;
    return this.module._rewind_to_ticks_wrapper(this.statePtr, ticks) ===
        RESULT_OK;
  }

  endRewind() {
    if (!this.isRewinding) return;
    this.module._emulator_set_default_joypad_callback(
        this.e, this.joypadBufferPtr);
    this.module._rewind_end(this.statePtr);
    this.statePtr = 0;
  }
}
