// One source of truth for "which homepage scene is on screen".
// The scene is the [data-scene] section under the middle of the viewport.
// Everything that follows the scenes (phone, colour field, dots, reveals) subscribes here,
// so they can never disagree while scrolling.

type Listener = (el: HTMLElement, index: number) => void;
const listeners = new Set<Listener>();
let scenes: HTMLElement[] = [];
let current: HTMLElement | null = null;
let ticking = false;

function pick(): HTMLElement | null {
  const mid = innerHeight / 2;
  for (const s of scenes) {
    const r = s.getBoundingClientRect();
    if (r.top <= mid && r.bottom > mid) return s;
  }
  // Past the last scene (footer) or above the first: keep the nearest one.
  if (!scenes.length) return null;
  return scenes[0].getBoundingClientRect().top > mid ? scenes[0] : scenes[scenes.length - 1];
}

function update() {
  ticking = false;
  const el = pick();
  if (!el || el === current) return;
  current = el;
  document.documentElement.dataset.currentScene = el.id;
  const i = scenes.indexOf(el);
  for (const l of listeners) l(el, i);
}

function schedule() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }

function init() {
  if (scenes.length) return;
  scenes = [...document.querySelectorAll<HTMLElement>('section[data-scene]')];
  addEventListener('scroll', schedule, { passive: true });
  addEventListener('resize', schedule);
  addEventListener('hashchange', schedule);
  addEventListener('load', schedule);
  update();
}

/** Call `fn` now with the current scene, and again every time it changes. */
export function onScene(fn: Listener) {
  init();
  listeners.add(fn);
  if (current) fn(current, scenes.indexOf(current));
  return () => listeners.delete(fn);
}

/** Re-read the current scene's data-* attributes (they may have changed). */
export const currentScene = () => current;
