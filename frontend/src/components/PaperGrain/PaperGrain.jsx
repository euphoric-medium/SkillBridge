/*
 * Adapted from React Bits "Noise" (JS-CSS variant), https://reactbits.dev, MIT + Commons Clause.
 * Kept: the seeded grain tile. Removed: the animation loop, dust, scratches, scanlines and flicker,
 * so the grain is drawn once and never moves (design doc section 8: no animated backgrounds).
 */
import { useEffect, useRef } from "react";

import styles from "./PaperGrain.module.css";

const TILE = 256;

// The same small seeded generator as the original, so the texture is identical on every load.
const generator = (seed) => {
  let state = seed >>> 0 || 1;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

function paintTile(contrast) {
  const canvas = document.createElement("canvas");
  canvas.width = TILE;
  canvas.height = TILE;
  const ctx = canvas.getContext?.("2d");
  if (!ctx) return null;
  const image = ctx.createImageData(TILE, TILE);
  const random = generator(1013904223);
  const range = 0.5 + contrast * 1.1;
  for (let i = 0; i < image.data.length; i += 4) {
    const value = Math.min(1, Math.max(0, 0.5 + (random() + random() - 1) * range)) * 255;
    image.data[i] = image.data[i + 1] = image.data[i + 2] = value;
    image.data[i + 3] = 255;
  }
  ctx.putImageData(image, 0, 0);
  return canvas;
}

/**
 * S1, paper: a faint, static grain on the page background. It sits behind all content, so
 * panels, inputs and rows stay plain white, and it's hidden in high-contrast mode and in print.
 * Purely decorative: aria-hidden and never focusable.
 */
export function PaperGrain() {
  const ref = useRef(null);

  useEffect(() => {
    const layer = ref.current;
    const canvas = layer && paintTile(0.6);
    if (!canvas?.toBlob) return undefined;
    let url = "";
    let alive = true;
    canvas.toBlob((blob) => {
      if (!alive || !blob) return;
      url = URL.createObjectURL(blob);
      layer.style.backgroundImage = `url("${url}")`;
    });
    return () => {
      alive = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, []);

  return <div ref={ref} className={styles.grain} aria-hidden="true" />;
}
