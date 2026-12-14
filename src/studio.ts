import sharp from "sharp";

export type Background = "white" | "warm" | "transparent";

const BACKGROUND_RGB: Record<Exclude<Background, "transparent">, [number, number, number]> = {
  white: [0xff, 0xff, 0xff],
  warm: [0xf7, 0xf5, 0xf0],
};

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
 * Pull only the alpha channel out of the model's cutout, resized to the
 * source dimensions if the model returned a different size.
 */
export async function extractMask(cutoutPng: Buffer, width: number, height: number): Promise<Buffer> {
  const meta = await sharp(cutoutPng).metadata();
  let pipeline = sharp(cutoutPng).ensureAlpha().extractChannel(3);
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

/**
 * Build a single-channel shadow layer on a canvas of the given size: the
 * garment mask, shifted down, blurred, and scaled to a given opacity.
 */
async function shadowLayer(
  garment: RawRgba,
  canvasW: number,
  canvasH: number,
  offsetX: number,
  offsetY: number,
  sigma: number,
  opacity: number,
): Promise<Buffer> {
  const plane = Buffer.alloc(canvasW * canvasH);
  for (let y = 0; y < garment.height; y++) {
    const cy = y + offsetY;
    if (cy < 0 || cy >= canvasH) continue;
    for (let x = 0; x < garment.width; x++) {
      const cx = x + offsetX;
      if (cx < 0 || cx >= canvasW) continue;
      plane[cy * canvasW + cx] = garment.data[(y * garment.width + x) * 4 + 3]!;
    }
  }
  const { data: blurred, info } = await sharp(plane, { raw: { width: canvasW, height: canvasH, channels: 1 } })
    .blur(Math.max(0.3, sigma))
    .extractChannel(0)
    .raw()
    .toBuffer({ resolveWithObject: true });
  if (info.channels !== 1 || blurred.length !== canvasW * canvasH) {
    throw new Error(`Unexpected shadow layer shape ${info.width}x${info.height}x${info.channels}`);
  }
  for (let i = 0; i < blurred.length; i++) blurred[i] = Math.round(blurred[i]! * opacity);
  return blurred;
}

export interface StudioResult {
  png: Buffer;
  /** Fully opaque garment pixels whose output RGB differs from the source. Must be 0. */
  lockedPixelMismatches: number;
  lockedPixelCount: number;
}

/**
 * Compose the cutout onto a square studio canvas with a two-layer shadow:
 * a tight contact shadow and a wide, faint ambient one.
 */
export async function composeStudio(cutout: RawRgba, bg: Background): Promise<StudioResult> {
  if (bg === "transparent") {
    const png = await sharp(cutout.data, { raw: { width: cutout.width, height: cutout.height, channels: 4 } })
      .png()
      .toBuffer();
    const check = verifyPixelLock(cutout, { data: await decodeRgba(png), width: cutout.width, height: cutout.height }, 0, 0);
    return { png, ...check };
  }

  const box = alphaBoundingBox(cutout);
  if (!box) throw new Error("Background removal returned an empty mask: no garment found.");
  const garment = cropRgba(cutout, box);

  const longest = Math.max(garment.width, garment.height);
  const side = Math.round(longest * 1.18);
  const left = Math.round((side - garment.width) / 2);
  // Sit the garment slightly above centre to leave room for the shadow.
  const top = Math.round((side - garment.height) / 2 - longest * 0.02);

  const contact = await shadowLayer(garment, side, side, left, top + Math.round(longest * 0.006), longest * 0.006, 0.22);
  const ambient = await shadowLayer(garment, side, side, left, top + Math.round(longest * 0.02), longest * 0.025, 0.14);

  const [r, g, b] = BACKGROUND_RGB[bg];
  // Shadow tint: background darkened, so warm backdrops get a warm shadow.
  const sr = Math.round(r * 0.25), sg = Math.round(g * 0.23), sb = Math.round(b * 0.21);
  const canvas = Buffer.alloc(side * side * 3);
  for (let i = 0, p = 0; p < side * side; p++, i += 3) {
    // Screen the two shadow alphas together so overlaps don't over-darken.
    const a = 1 - (1 - contact[p]! / 255) * (1 - ambient[p]! / 255);
    canvas[i] = Math.round(r + (sr - r) * a);
    canvas[i + 1] = Math.round(g + (sg - g) * a);
    canvas[i + 2] = Math.round(b + (sb - b) * a);
  }

  // Alpha-composite the garment by hand so opaque pixels are copied, not resampled.
  for (let y = 0; y < garment.height; y++) {
    const cy = y + top;
    if (cy < 0 || cy >= side) continue;
    for (let x = 0; x < garment.width; x++) {
      const cx = x + left;
      if (cx < 0 || cx >= side) continue;
      const s = (y * garment.width + x) * 4;
      const d = (cy * side + cx) * 3;
      const a = garment.data[s + 3]!;
      if (a === 0) continue;
      if (a === 255) {
        canvas[d] = garment.data[s]!;
        canvas[d + 1] = garment.data[s + 1]!;
        canvas[d + 2] = garment.data[s + 2]!;
      } else {
        const t = a / 255;
        canvas[d] = Math.round(garment.data[s]! * t + canvas[d]! * (1 - t));
        canvas[d + 1] = Math.round(garment.data[s + 1]! * t + canvas[d + 1]! * (1 - t));
        canvas[d + 2] = Math.round(garment.data[s + 2]! * t + canvas[d + 2]! * (1 - t));
      }
    }
  }

  const png = await sharp(canvas, { raw: { width: side, height: side, channels: 3 } }).png().toBuffer();
  const decoded = await sharp(png).ensureAlpha().raw().toBuffer();
  const check = verifyPixelLock(garment, { data: decoded, width: side, height: side }, left, top);
  return { png, ...check };
}

async function decodeRgba(png: Buffer): Promise<Buffer> {
  return sharp(png).ensureAlpha().raw().toBuffer();
}

/** Re-read the encoded output and confirm every opaque garment pixel is byte-identical to the source. */
function verifyPixelLock(
  garment: RawRgba,
  output: RawRgba,
  left: number,
  top: number,
): { lockedPixelMismatches: number; lockedPixelCount: number } {
  let mismatches = 0, count = 0;
  for (let y = 0; y < garment.height; y++) {
    for (let x = 0; x < garment.width; x++) {
      const s = (y * garment.width + x) * 4;
      if (garment.data[s + 3] !== 255) continue;
      count++;
      const d = ((y + top) * output.width + (x + left)) * 4;
      if (
        output.data[d] !== garment.data[s] ||
        output.data[d + 1] !== garment.data[s + 1] ||
        output.data[d + 2] !== garment.data[s + 2]
      ) {
        mismatches++;
      }
    }
  }
  return { lockedPixelMismatches: mismatches, lockedPixelCount: count };
}
