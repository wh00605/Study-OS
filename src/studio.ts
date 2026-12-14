import sharp from "sharp";

export type Background = "white" | "warm" | "transparent";

export interface RawRgba {
  data: Buffer;
  width: number;
  height: number;
}

/**
 * Decode a photo to raw RGB with EXIF orientation applied. Rotation is a
 * lossless pixel reorder, so every source pixel survives unchanged.
 */
export async function decodeOriented(input: Buffer): Promise<{ rgb: Buffer; width: number; height: number }> {
  const { data, info } = await sharp(input)
    .rotate()
    .removeAlpha()
    .toColourspace("srgb")
    .raw()
    .toBuffer({ resolveWithObject: true });
  return { rgb: data, width: info.width, height: info.height };
}

/** Lossless PNG of the oriented source, used as the upload to the matting model. */
export async function encodeLosslessPng(rgb: Buffer, width: number, height: number): Promise<Buffer> {
  return sharp(rgb, { raw: { width, height, channels: 3 } }).png({ compressionLevel: 6 }).toBuffer();
}

/**
 * Read the segmentation result as a single-channel mask at the source size.
 * Accepts either a cutout with alpha (uses the alpha channel) or a greyscale
 * mask image (uses its brightness). The soft values are kept as they are:
 * no thresholding, so partial-coverage edge pixels stay partial.
 */
export async function extractMask(maskOrCutout: Buffer, width: number, height: number): Promise<Buffer> {
  const meta = await sharp(maskOrCutout).metadata();
  let pipeline = meta.hasAlpha
    ? sharp(maskOrCutout).ensureAlpha().extractChannel(3)
    : sharp(maskOrCutout).toColourspace("b-w").extractChannel(0);
  if (meta.width !== width || meta.height !== height) {
    pipeline = pipeline.resize(width, height, { fit: "fill", kernel: "lanczos3" });
  }
  const { data, info } = await pipeline.raw().toBuffer({ resolveWithObject: true });
  if (info.channels !== 1 || data.length !== width * height) {
    throw new Error(`Unexpected mask shape ${info.width}x${info.height}x${info.channels}`);
  }
  return data;
}

/**
 * Feather the mask with a tiny Gaussian (default 0.6px) so the edge is
 * anti-aliased rather than stair-stepped. Symmetric, so it doesn't shrink
 * or grow the garment outline.
 */
export async function featherMask(mask: Buffer, width: number, height: number, sigma = 0.6): Promise<Buffer> {
  const { data, info } = await sharp(mask, { raw: { width, height, channels: 1 } })
    .blur(sigma)
    .extractChannel(0)
    .raw()
    .toBuffer({ resolveWithObject: true });
  if (info.channels !== 1 || data.length !== width * height) {
    throw new Error(`Unexpected feathered mask shape ${info.width}x${info.height}x${info.channels}`);
  }
  return data;
}

export interface ContentBox {
  left: number;
  top: number;
  width: number;
  height: number;
}

/**
 * Find solid black or white letterbox bars (phone screenshots, padded exports)
 * and return the box inside them.
 *
 * A line (row or column) is bar if at least 85% of its pixels are near-black
 * (luma <= 16) or near-white (luma >= 245), which tolerates status-bar text and
 * buttons drawn on the bar. The photo is the longest run of non-bar lines.
 * A side is only trimmed if the photo meets the bar along a straight edge: a
 * line within 4px of the boundary must be at most 10% bar-coloured. That stops
 * a garment on a white seamless backdrop being "cropped" to its own outline.
 * Returns null when there is nothing to crop or the result would be
 * implausibly small.
 */
export function findLetterbox(rgb: Buffer, width: number, height: number): ContentBox | null {
  const luma = (i: number) => 0.2126 * rgb[i]! + 0.7152 * rgb[i + 1]! + 0.0722 * rgb[i + 2]!;
  const barFraction = (count: number, at: (k: number) => number) => {
    let dark = 0, light = 0;
    for (let k = 0; k < count; k++) {
      const l = luma(at(k));
      if (l <= 16) dark++;
      else if (l >= 245) light++;
    }
    return Math.max(dark, light) / count;
  };
  const longestRun = (fr: number[]): [number, number] => {
    let best: [number, number] = [0, -1], start = -1;
    fr.forEach((f, i) => {
      const bar = f >= 0.85;
      if (!bar && start < 0) start = i;
      if ((bar || i === fr.length - 1) && start >= 0) {
        const endIdx = bar ? i - 1 : i;
        if (endIdx - start > best[1] - best[0]) best = [start, endIdx];
        start = -1;
      }
    });
    return best;
  };
  /** Trim to [lo, hi] only on sides where a clean photo line sits next to the boundary. */
  const cleanEdges = (fr: number[], lo: number, hi: number): [number, number] => {
    const clean = (from: number, step: number) =>
      [0, 1, 2, 3].some((k) => {
        const i = from + k * step;
        return i >= lo && i <= hi && fr[i]! <= 0.1;
      });
    const a = lo > 0 && clean(lo, 1) ? lo + 2 : 0; // +2: skip anti-aliased boundary
    const b = hi < fr.length - 1 && clean(hi, -1) ? hi - 2 : fr.length - 1;
    return [a, b];
  };

  const rowFr = Array.from({ length: height }, (_, y) => barFraction(width, (x) => (y * width + x) * 3));
  const [rTop, rBottom] = longestRun(rowFr);
  if (rBottom < rTop) return null;
  const [top, bottom] = cleanEdges(rowFr, rTop, rBottom);
  const colFr = Array.from({ length: width }, (_, x) => barFraction(bottom - top + 1, (k) => ((top + k) * width + x) * 3));
  const [cLeft, cRight] = longestRun(colFr);
  if (cRight < cLeft) return null;
  const [left, right] = cleanEdges(colFr, cLeft, cRight);

  const box = { left, top, width: right - left + 1, height: bottom - top + 1 };
  const trimmed = box.width < width - 8 || box.height < height - 8;
  const plausible = box.width * box.height >= width * height * 0.25;
  return trimmed && plausible ? box : null;
}

/** Lossless crop of a raw RGB buffer. */
export function cropRgb(rgb: Buffer, width: number, box: ContentBox): Buffer {
  const out = Buffer.alloc(box.width * box.height * 3);
  for (let y = 0; y < box.height; y++) {
    const from = ((box.top + y) * width + box.left) * 3;
    rgb.copy(out, y * box.width * 3, from, from + box.width * 3);
  }
  return out;
}

/**
 * Side-by-side check image: each photo's cropped original on the left and its
 * studio result on the right, one row per photo, every panel 1000px tall.
 */
export async function debugCompare(rows: { original: Buffer; studio: Buffer }[]): Promise<Buffer> {
  const H = 1000, GAP = 16;
  const panels = await Promise.all(
    rows.map(async (r) =>
      Promise.all(
        [r.original, r.studio].map(async (img) => {
          const { data, info } = await sharp(img).resize({ height: H }).flatten({ background: "#888888" }).png().toBuffer({ resolveWithObject: true });
          return { data, width: info.width };
        }),
      ),
    ),
  );
  const width = Math.max(...panels.map(([a, b]) => a!.width + b!.width + GAP * 3));
  const height = panels.length * (H + GAP) + GAP;
  const composites = panels.flatMap(([a, b], i) => [
    { input: a!.data, left: GAP, top: GAP + i * (H + GAP) },
    { input: b!.data, left: GAP * 2 + a!.width, top: GAP + i * (H + GAP) },
  ]);
  return sharp({ create: { width, height, channels: 3, background: "#2b2b2b" } }).composite(composites).png().toBuffer();
}

/**
 * Pixel lock: RGB comes from the original photo byte for byte. The model
 * contributes the alpha channel and nothing else.
 */
export function buildCutout(rgb: Buffer, mask: Buffer, width: number, height: number): RawRgba {
  const data = Buffer.alloc(width * height * 4);
  for (let i = 0, j = 0, k = 0; k < width * height; k++, i += 3, j += 4) {
    data[j] = rgb[i]!;
    data[j + 1] = rgb[i + 1]!;
    data[j + 2] = rgb[i + 2]!;
    data[j + 3] = mask[k]!;
  }
  return { data, width, height };
}

interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}

function alphaBoundingBox(cutout: RawRgba, threshold = 8): Box | null {
  const { data, width, height } = cutout;
  let minX = width, minY = height, maxX = -1, maxY = -1;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (data[(y * width + x) * 4 + 3]! > threshold) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
  }
  if (maxX < 0) return null;
  return { left: minX, top: minY, width: maxX - minX + 1, height: maxY - minY + 1 };
}

function cropRgba(src: RawRgba, box: Box): RawRgba {
  const out = Buffer.alloc(box.width * box.height * 4);
  for (let y = 0; y < box.height; y++) {
    const from = ((box.top + y) * src.width + box.left) * 4;
    src.data.copy(out, y * box.width * 4, from, from + box.width * 4);
  }
  return { data: out, width: box.width, height: box.height };
}

/** Output canvas: 4:5 portrait, the shape Vinted and Depop show in their feeds. */
export const CANVAS_W = 1200;
export const CANVAS_H = 1500;
/** Uniform padding on every side, as a share of canvas width (144px). */
const PADDING = Math.round(CANVAS_W * 0.12);

interface Backdrop {
  center: [number, number, number];
  corner: [number, number, number];
}

const BACKDROPS: Record<Exclude<Background, "transparent">, Backdrop> = {
  white: { center: [0xfc, 0xfc, 0xfc], corner: [0xf0, 0xf0, 0xf0] },
  warm: { center: [0xf6, 0xf4, 0xf0], corner: [0xea, 0xe6, 0xdf] },
};

/** Flat-lay contact shadows, in canvas pixels. */
const SHADOWS = [
  { dx: 3, dy: 8, sigma: 10, opacity: 0.18 }, // directional key-light shadow
  { dx: 0, dy: 2, sigma: 3, opacity: 0.25 }, // tight ambient occlusion along edges
];

export interface StudioOptions {
  bg: Background;
  /** Global shadow-lift tone curve on the garment. Off = colours exactly as photographed. */
  lift: boolean;
}

/**
 * Radial studio sweep: lighter centre falling off to the corners, with a
 * small random dither so an 8-bit PNG doesn't show gradient bands.
 */
function renderBackdrop(b: Backdrop): Buffer {
  const out = Buffer.alloc(CANVAS_W * CANVAS_H * 3);
  const cx = CANVAS_W / 2, cy = CANVAS_H * 0.46;
  const maxD = Math.hypot(Math.max(cx, CANVAS_W - cx), Math.max(cy, CANVAS_H - cy));
  let seed = 0x9e3779b9;
  const rand = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 0x100000000) - 0.5;
  for (let y = 0; y < CANVAS_H; y++) {
    for (let x = 0; x < CANVAS_W; x++) {
      const t = Math.hypot(x - cx, y - cy) / maxD;
      const s = t * t * (3 - 2 * t); // smoothstep: flat centre, soft fall-off
      const i = (y * CANVAS_W + x) * 3;
      for (let c = 0; c < 3; c++) {
        out[i + c] = Math.max(0, Math.min(255, Math.round(b.center[c]! + (b.corner[c]! - b.center[c]!) * s + rand())));
      }
    }
  }
  return out;
}

/**
 * Trim to the mask's bounding box and scale uniformly to fit inside the
 * padded area. Sharp premultiplies alpha while resampling, so no dark fringe.
 */
async function fitGarment(cutout: RawRgba): Promise<{ garment: RawRgba; left: number; top: number; scale: number }> {
  const box = alphaBoundingBox(cutout);
  if (!box) throw new Error("Background removal returned an empty mask: no garment found.");
  const cropped = cropRgba(cutout, box);
  const scale = Math.min((CANVAS_W - 2 * PADDING) / box.width, (CANVAS_H - 2 * PADDING) / box.height);
  const w = Math.max(1, Math.round(box.width * scale));
  const h = Math.max(1, Math.round(box.height * scale));
  const data = await sharp(cropped.data, { raw: { width: box.width, height: box.height, channels: 4 } })
    .resize(w, h, { fit: "fill", kernel: "lanczos3" })
    .raw()
    .toBuffer();
  return {
    garment: { data, width: w, height: h },
    left: Math.round((CANVAS_W - w) / 2),
    top: Math.round((CANVAS_H - h) / 2),
    scale,
  };
}

/**
 * Gentle shadow lift. One global, monotonic curve on luma, applied as a
 * per-pixel gain to R, G and B together so hue and saturation ratios stay put.
 * Monotonic means a darker spot (stain, wrinkle) stays darker than its
 * surroundings; highlights are left almost untouched.
 * Gain is capped at 1.10, because saturated dark colours (navy, royal blue)
 * have low luma and would otherwise brighten far more than greys.
 */
export function applyShadowLift(img: RawRgba): void {
  const STRENGTH = 0.35, GAMMA = 0.8, MAX_GAIN = 1.1;
  const lut = new Float32Array(256);
  for (let v = 0; v < 256; v++) {
    const y = v / 255;
    const lifted = y + STRENGTH * (Math.pow(y, GAMMA) - y);
    lut[v] = v === 0 ? 1 : Math.min(MAX_GAIN, lifted / y);
  }
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] === 0) continue;
    const luma = Math.round(0.2126 * d[i]! + 0.7152 * d[i + 1]! + 0.0722 * d[i + 2]!);
    let gain = lut[luma]!;
    // Never push any channel past 255: that would shift the hue.
    const peak = Math.max(d[i]!, d[i + 1]!, d[i + 2]!);
    if (peak * gain > 255) gain = 255 / peak;
    d[i] = Math.round(d[i]! * gain);
    d[i + 1] = Math.round(d[i + 1]! * gain);
    d[i + 2] = Math.round(d[i + 2]! * gain);
  }
}

/** Blurred, offset, opacity-scaled copy of the garment mask on a canvas-sized plane. */
async function shadowLayer(
  garment: RawRgba,
  left: number,
  top: number,
  s: { dx: number; dy: number; sigma: number; opacity: number },
): Promise<Buffer> {
  const plane = Buffer.alloc(CANVAS_W * CANVAS_H);
  for (let y = 0; y < garment.height; y++) {
    const cy = y + top + s.dy;
    if (cy < 0 || cy >= CANVAS_H) continue;
    for (let x = 0; x < garment.width; x++) {
      const cx = x + left + s.dx;
      if (cx < 0 || cx >= CANVAS_W) continue;
      plane[cy * CANVAS_W + cx] = garment.data[(y * garment.width + x) * 4 + 3]!;
    }
  }
  const { data, info } = await sharp(plane, { raw: { width: CANVAS_W, height: CANVAS_H, channels: 1 } })
    .blur(s.sigma)
    .extractChannel(0)
    .raw()
    .toBuffer({ resolveWithObject: true });
  if (info.channels !== 1 || data.length !== CANVAS_W * CANVAS_H) {
    throw new Error(`Unexpected shadow layer shape ${info.width}x${info.height}x${info.channels}`);
  }
  for (let i = 0; i < data.length; i++) data[i] = Math.round(data[i]! * s.opacity);
  return data;
}

export interface StudioResult {
  png: Buffer;
  /**
   * Opaque garment pixels in the saved PNG that differ from the garment layer
   * (source pixels after only the uniform resize and, if on, the tone curve).
   * Must be 0: proves no backdrop, shadow or other edit landed on the garment.
   */
  lockedPixelMismatches: number;
  lockedPixelCount: number;
  scale: number;
}

export async function composeStudio(cutout: RawRgba, opts: StudioOptions): Promise<StudioResult> {
  const { garment, left, top, scale } = await fitGarment(cutout);
  if (opts.lift) applyShadowLift(garment);

  if (opts.bg === "transparent") {
    const canvas = Buffer.alloc(CANVAS_W * CANVAS_H * 4);
    for (let y = 0; y < garment.height; y++) {
      garment.data.copy(canvas, ((y + top) * CANVAS_W + left) * 4, y * garment.width * 4, (y + 1) * garment.width * 4);
    }
    const png = await sharp(canvas, { raw: { width: CANVAS_W, height: CANVAS_H, channels: 4 } }).png().toBuffer();
    return { png, scale, ...verifyGarment(garment, await decodeRgba(png), left, top) };
  }

  const canvas = renderBackdrop(BACKDROPS[opts.bg]);
  const layers = await Promise.all(SHADOWS.map((s) => shadowLayer(garment, left, top, s)));
  for (let p = 0, i = 0; p < CANVAS_W * CANVAS_H; p++, i += 3) {
    // Screen the layers together so overlaps deepen gradually.
    let keep = 1;
    for (const l of layers) keep *= 1 - l[p]! / 255;
    if (keep === 1) continue;
    // Shadow = the surface multiplied darker, so it keeps the backdrop's tint.
    const a = 1 - keep;
    for (let c = 0; c < 3; c++) canvas[i + c] = Math.round(canvas[i + c]! * (1 - a * 0.85));
  }

  for (let y = 0; y < garment.height; y++) {
    for (let x = 0; x < garment.width; x++) {
      const s = (y * garment.width + x) * 4;
      const a = garment.data[s + 3]!;
      if (a === 0) continue;
      const d = ((y + top) * CANVAS_W + (x + left)) * 3;
      const t = a / 255;
      for (let c = 0; c < 3; c++) {
        canvas[d + c] = a === 255 ? garment.data[s + c]! : Math.round(garment.data[s + c]! * t + canvas[d + c]! * (1 - t));
      }
    }
  }

  const png = await sharp(canvas, { raw: { width: CANVAS_W, height: CANVAS_H, channels: 3 } }).png().toBuffer();
  return { png, scale, ...verifyGarment(garment, await decodeRgba(png), left, top) };
}

async function decodeRgba(png: Buffer): Promise<Buffer> {
  return sharp(png).ensureAlpha().raw().toBuffer();
}

/** Re-read the encoded output and compare every opaque garment pixel to the garment layer. */
function verifyGarment(
  garment: RawRgba,
  output: Buffer,
  left: number,
  top: number,
): { lockedPixelMismatches: number; lockedPixelCount: number } {
  let mismatches = 0, count = 0;
  for (let y = 0; y < garment.height; y++) {
    for (let x = 0; x < garment.width; x++) {
      const s = (y * garment.width + x) * 4;
      if (garment.data[s + 3] !== 255) continue;
      count++;
      const d = ((y + top) * CANVAS_W + (x + left)) * 4;
      if (output[d] !== garment.data[s] || output[d + 1] !== garment.data[s + 1] || output[d + 2] !== garment.data[s + 2]) {
        mismatches++;
      }
    }
  }
  return { lockedPixelMismatches: mismatches, lockedPixelCount: count };
}
