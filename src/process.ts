import "dotenv/config";
import { fal } from "@fal-ai/client";
import { readdir, readFile, writeFile, mkdir } from "node:fs/promises";
import path from "node:path";
import {
  buildCutout,
  composeStudio,
  decodeOriented,
  encodeLosslessPng,
  extractMask,
  featherMask,
  findLetterbox,
  cropRgb,
  debugCompare,
  type Background,
  type StudioOptions,
} from "./studio.js";
import { generateListing, type Listing, type Platform } from "./listing.js";

const INPUT_DIR = path.resolve("input");
const OUTPUT_DIR = path.resolve("output");
const IMAGE_EXT = new Set([".jpg", ".jpeg", ".png", ".webp"]);
const PLATFORMS: Platform[] = ["vinted", "depop", "ebay"];
const BACKGROUNDS: Background[] = ["white", "warm", "transparent"];
const BG_MODEL = "fal-ai/birefnet/v2";

function describe(err: unknown): string {
  const e = err as Error & { cause?: unknown };
  const cause = e.cause instanceof Error ? ` (${e.cause.message})` : "";
  return `${e.message ?? String(err)}${cause}`;
}

function parseArgs(argv: string[]): { platform: Platform; bg: Background; lift: boolean } {
  const opts: Record<string, string> = {};
  for (const arg of argv) {
    const m = /^--([a-z]+)=(.*)$/.exec(arg);
    if (!m) throw new Error(`Unrecognised argument "${arg}". Use --platform=vinted|depop|ebay --bg=white|warm|transparent --lift=on|off`);
    opts[m[1]!] = m[2]!.toLowerCase();
  }
  const platform = (opts.platform ?? "vinted") as Platform;
  const bg = (opts.bg ?? "white") as Background;
  if (!PLATFORMS.includes(platform)) throw new Error(`--platform must be one of ${PLATFORMS.join(", ")}`);
  if (!BACKGROUNDS.includes(bg)) throw new Error(`--bg must be one of ${BACKGROUNDS.join(", ")}`);
  const liftArg = opts.lift ?? "on";
  if (liftArg !== "on" && liftArg !== "off") throw new Error("--lift must be on or off");
  return { platform, bg, lift: liftArg === "on" };
}

function requireEnv(name: string): string {
  const v = process.env[name]?.trim();
  if (!v) throw new Error(`${name} is not set. Copy .env.example to .env and fill it in.`);
  return v;
}

async function loadPhotos(): Promise<{ name: string; data: Buffer }[]> {
  const entries = await readdir(INPUT_DIR).catch(() => {
    throw new Error(`Input folder not found: ${INPUT_DIR}`);
  });
  const names = entries.filter((n) => IMAGE_EXT.has(path.extname(n).toLowerCase())).sort();
  if (names.length === 0) throw new Error(`No .jpg, .jpeg, .png or .webp files in ${INPUT_DIR}`);
  if (names.length > 4) console.warn(`  ! ${names.length} photos found. The pipeline is tuned for 1-4 photos of one garment.`);
  return Promise.all(names.map(async (name) => ({ name, data: await readFile(path.join(INPUT_DIR, name)) })));
}

async function download(url: string): Promise<Buffer> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Download failed (${res.status}) for ${url}`);
  return Buffer.from(await res.arrayBuffer());
}

interface PreparedPhoto {
  name: string;
  rgb: Buffer;
  width: number;
  height: number;
  /** Lossless PNG of the oriented, letterbox-cropped photo. */
  png: Buffer;
  cropNote: string | null;
}

/** Decode, apply EXIF rotation and crop letterbox bars. All lossless. */
async function preparePhoto(photo: { name: string; data: Buffer }): Promise<PreparedPhoto> {
  const decoded = await decodeOriented(photo.data);
  let { rgb, width, height } = decoded;
  let cropNote: string | null = null;
  const box = findLetterbox(rgb, width, height);
  if (box) {
    rgb = cropRgb(rgb, width, box);
    cropNote = `cropped letterbox ${width}x${height} -> ${box.width}x${box.height}`;
    width = box.width;
    height = box.height;
  }
  return { name: photo.name, rgb, width, height, png: await encodeLosslessPng(rgb, width, height), cropNote };
}

async function segment(png: Buffer): Promise<Buffer> {
  const imageUrl = await fal.storage.upload(new Blob([new Uint8Array(png)], { type: "image/png" }));
  const result = await fal.subscribe(BG_MODEL, {
    input: {
      image_url: imageUrl,
      model: "General Use (Heavy)",
      operating_resolution: "2048x2048",
      output_mask: true,
      // Only the mask is used; colour always comes from the original photo.
      refine_foreground: false,
    },
  });
  const url = result.data?.mask_image?.url ?? result.data?.image?.url;
  if (!url) throw new Error(`${BG_MODEL} returned no mask (request ${result.requestId}).`);
  return download(url);
}

async function processPhoto(photo: PreparedPhoto, opts: StudioOptions): Promise<{ line: string; studio: Buffer }> {
  const { rgb, width, height } = photo;
  const rawMask = await extractMask(await segment(photo.png), width, height);
  const mask = await featherMask(rawMask, width, height, 0.6);
  const cutout = buildCutout(rgb, mask, width, height);
  const studio = await composeStudio(cutout, opts);

  if (studio.lockedPixelMismatches !== 0) {
    throw new Error(
      `Garment check failed: ${studio.lockedPixelMismatches} of ${studio.lockedPixelCount} garment pixels were altered by compositing. Output not saved.`,
    );
  }

  const outName = `studio_${path.parse(photo.name).name}.png`;
  await writeFile(path.join(OUTPUT_DIR, outName), studio.png);
  const steps = [`scaled ${studio.scale.toFixed(2)}x`, opts.lift ? "shadow lift on" : "colours as shot"];
  if (photo.cropNote) steps.unshift(photo.cropNote);
  if (studio.scale > 1.5) steps.push("upscaled: shoot closer for a sharper result");
  return {
    line: `${outName}  (${steps.join(", ")}; ${studio.lockedPixelCount.toLocaleString()} garment pixels verified free of compositing)`,
    studio: studio.png,
  };
}

function printSummary(listing: Listing, platform: Platform): void {
  const line = "─".repeat(60);
  const p = listing.suggested_price_gbp;
  console.log(`\n${line}\nLISTING (${platform})\n${line}`);
  console.log(`Title:      ${listing.listing_title}${platform === "ebay" ? `  [${listing.listing_title.length}/80]` : ""}`);
  console.log(`Brand:      ${listing.detected_brand ?? "— not legible"}`);
  console.log(`Type:       ${listing.garment_type}`);
  console.log(`Colours:    ${listing.primary_colors.join(", ") || "—"}`);
  console.log(`Size:       ${listing.tag_size ?? "— not legible"}`);
  console.log(`Materials:  ${listing.materials ?? "— not legible"}`);
  console.log(`Condition:  ${listing.condition_grade}`);
  console.log(`Price:      £${p.quick_sale} quick sale / £${p.market_value} market value`);
  if (listing.hashtags.length) console.log(`Hashtags:   ${listing.hashtags.map((h) => `#${h.replace(/^#/, "")}`).join(" ")}`);

  console.log(`\nFlaws (${listing.detected_flaws.length}):`);
  if (listing.detected_flaws.length === 0) console.log("  none visible in the photos");
  for (const f of listing.detected_flaws) console.log(`  • ${f}`);

  if (listing.seller_checks_required.length) {
    console.log(`\n⚠  SELLER CHECKS REQUIRED (${listing.seller_checks_required.length}):`);
    for (const c of listing.seller_checks_required) console.log(`  ⚠ ${c}`);
  }
  console.log(`\nDescription:\n${listing.listing_description}\n${line}`);
}

async function main(): Promise<void> {
  const { platform, bg, lift } = parseArgs(process.argv.slice(2));
  const falKey = requireEnv("FAL_KEY");
  const geminiKey = requireEnv("GEMINI_API_KEY");
  fal.config({ credentials: falKey });

  await mkdir(OUTPUT_DIR, { recursive: true });
  const photos = await loadPhotos();
  console.log(`Found ${photos.length} photo(s): ${photos.map((p) => p.name).join(", ")}`);
  console.log(`Platform: ${platform}   Background: ${bg}   Shadow lift: ${lift ? "on" : "off"}\n`);

  const prepared = await Promise.all(photos.map(preparePhoto));

  console.log(`Step 1: background removal (${BG_MODEL}) and studio composite`);
  let failures = 0;
  const debugRows: { original: Buffer; studio: Buffer }[] = [];
  for (const photo of prepared) {
    try {
      const r = await processPhoto(photo, { bg, lift });
      console.log(`  ✓ ${r.line}`);
      debugRows.push({ original: photo.png, studio: r.studio });
    } catch (err) {
      failures++;
      console.error(`  ✗ ${photo.name}: ${describe(err)}`);
    }
  }
  if (debugRows.length) {
    await writeFile(path.join(OUTPUT_DIR, "debug_compare.png"), await debugCompare(debugRows));
    console.log("  ✓ debug_compare.png  (cropped original | studio result)");
  }

  console.log("\nStep 2: evidence-only listing (gemini-2.5-flash)");
  let listing: Listing;
  try {
    listing = await generateListing(
      geminiKey,
      prepared.map((p) => ({ name: p.name, data: p.png })),
      platform,
    );
  } catch (err) {
    console.error(`  ✗ Listing failed: ${describe(err)}`);
    process.exitCode = 1;
    return;
  }
  const listingPath = path.join(OUTPUT_DIR, "listing.json");
  await writeFile(listingPath, JSON.stringify(listing, null, 2) + "\n");
  console.log(`  ✓ Saved ${path.relative(process.cwd(), listingPath)}`);
  printSummary(listing, platform);

  if (failures) {
    console.error(`\n${failures} photo(s) failed in step 1.`);
    process.exitCode = 1;
  }
}

main().catch((err: unknown) => {
  console.error(`Error: ${describe(err)}`);
  process.exitCode = 1;
});
