import { GoogleGenAI, Type, type Schema } from "@google/genai";
import sharp from "sharp";

export type Platform = "vinted" | "depop" | "ebay";

export const CONDITION_GRADES = ["New with tags", "Like new", "Very good", "Good", "Fair"] as const;
export type ConditionGrade = (typeof CONDITION_GRADES)[number];

export interface Listing {
  detected_brand: string | null;
  garment_type: string;
  primary_colors: string[];
  tag_size: string | null;
  materials: string | null;
  condition_grade: ConditionGrade;
  detected_flaws: string[];
  seller_checks_required: string[];
  listing_title: string;
  listing_description: string;
  suggested_price_gbp: { quick_sale: number; market_value: number };
  hashtags: string[];
}

const MODEL = "gemini-2.5-flash";

const RESPONSE_SCHEMA: Schema = {
  type: Type.OBJECT,
  properties: {
    detected_brand: {
      type: Type.STRING,
      nullable: true,
      description: "Brand exactly as printed on a legible label or logo. null if not legible.",
    },
    garment_type: { type: Type.STRING, description: "Plain garment type, e.g. 'crew neck jumper'." },
    primary_colors: {
      type: Type.ARRAY,
      items: { type: Type.STRING },
      description: "Exact visible colours, most dominant first.",
    },
    tag_size: {
      type: Type.STRING,
      nullable: true,
      description: "Size exactly as printed on a legible size tag. null if not legible.",
    },
    materials: {
      type: Type.STRING,
      nullable: true,
      description: "Fabric composition exactly as printed on a legible care label. null if not legible.",
    },
    condition_grade: { type: Type.STRING, format: "enum", enum: [...CONDITION_GRADES] },
    detected_flaws: {
      type: Type.ARRAY,
      items: { type: Type.STRING },
      description: "Every visible flaw as '<flaw> at <exact location>'. Empty only if none are visible.",
    },
    seller_checks_required: {
      type: Type.ARRAY,
      items: { type: Type.STRING },
      description: "Things the seller must confirm by hand before listing.",
    },
    listing_title: { type: Type.STRING },
    listing_description: { type: Type.STRING },
    suggested_price_gbp: {
      type: Type.OBJECT,
      properties: {
        quick_sale: { type: Type.NUMBER },
        market_value: { type: Type.NUMBER },
      },
      required: ["quick_sale", "market_value"],
      propertyOrdering: ["quick_sale", "market_value"],
    },
    hashtags: { type: Type.ARRAY, items: { type: Type.STRING } },
  },
  required: [
    "detected_brand",
    "garment_type",
    "primary_colors",
    "tag_size",
    "materials",
    "condition_grade",
    "detected_flaws",
    "seller_checks_required",
    "listing_title",
    "listing_description",
    "suggested_price_gbp",
    "hashtags",
  ],
  propertyOrdering: [
    "detected_brand",
    "garment_type",
    "primary_colors",
    "tag_size",
    "materials",
    "condition_grade",
    "detected_flaws",
    "seller_checks_required",
    "listing_title",
    "listing_description",
    "suggested_price_gbp",
    "hashtags",
  ],
};

const SYSTEM_INSTRUCTION = `You write secondhand clothing listings from photos. You report only what the photos show.

ZERO GUESSING
- Never invent brand authenticity, fabric composition, size, or era if not explicitly legible on a label.
- detected_brand, tag_size and materials must be copied from a legible label. If a label is missing, cropped, blurry or unreadable, return null for that field and add a warning to seller_checks_required, e.g. "Size tag not legible: confirm size before listing."
- Do not infer a brand from style, cut or logo shape alone. Do not call an item authentic, genuine or vintage unless a label proves it.
- Printed design or collaboration text on the outside of an item is not the maker's label. If it is the only legible brand text, report it exactly as printed and add a seller check to confirm the full brand and model from the inside label.
- For footwear, the size is on the inside tongue or heel label. If that label is not legible, tag_size is null.
- Do not state measurements. Add "Add pit-to-pit and length measurements" to seller_checks_required.

HONEST DEFECT REPORTING
- Inspect collars, cuffs, hems, seams, buttons, zips and prints for fading, cracking, pilling, stains, pulls and holes.
- For footwear, inspect the toe box (creasing), suede and leather panels (scuffs, dirt, marks), sole edges (wear, yellowing, separation), heel (drag), laces (discolouring) and insoles (wear).
- List every visible flaw in detected_flaws as "<flaw> at <exact location>", e.g. "Pilling across lower front hem".
- Repeat every flaw plainly in listing_description. Never downplay a defect with marketing language ("barely noticeable", "adds character", "minor" when it is not).
- If a region is not shown in any photo (e.g. no back view), say so in seller_checks_required.
- condition_grade must match the flaws. "New with tags" requires a visible retail tag attached. Any stain, hole or cracked print rules out "Like new" and "Very good".

COLOUR AND LIGHTING HONESTY
- State the exact visible colours in primary_colors.
- If the lighting looks warm, dim, mixed or colour-cast, say so in listing_description and add "Check colour in daylight" to seller_checks_required.

PRICING
- suggested_price_gbp is a rough estimate from visible evidence only. Unknown brand or size lowers confidence: price conservatively. quick_sale must be lower than market_value.

PLATFORM RULES
- vinted: friendly, concise, honest condition notes. Short title. hashtags: up to 5 relevant tags or an empty array.
- depop: streetwear and vintage cues where the photos support them, casual tone. hashtags: exactly 8 targeted tags, lowercase, no '#' prefix, no spaces.
- ebay: listing_title strictly 80 characters or fewer, Title Case, no emojis. listing_description as structured bullet points (one "- " bullet per line: Brand, Size, Colour, Material, Condition, Flaws). hashtags: empty array.

Use British English. Output JSON only, matching the schema.`;

/** Downscale only for the vision request. Output images are never touched by this. */
async function toAnalysisJpeg(buf: Buffer): Promise<string> {
  const out = await sharp(buf)
    .rotate()
    .resize({ width: 3072, height: 3072, fit: "inside", withoutEnlargement: true })
    .jpeg({ quality: 92 })
    .toBuffer();
  return out.toString("base64");
}

export async function generateListing(
  apiKey: string,
  photos: { name: string; data: Buffer }[],
  platform: Platform,
): Promise<Listing> {
  const ai = new GoogleGenAI({ apiKey });

  const parts: ({ text: string } | { inlineData: { mimeType: string; data: string } })[] = [
    {
      text: `Platform: ${platform}. ${photos.length} photo(s) of ONE garment follow, in order: ${photos
        .map((p) => p.name)
        .join(", ")}. Write the listing JSON.`,
    },
  ];
  for (const p of photos) {
    parts.push({ text: `Photo: ${p.name}` });
    parts.push({ inlineData: { mimeType: "image/jpeg", data: await toAnalysisJpeg(p.data) } });
  }

  const response = await ai.models.generateContent({
    model: MODEL,
    contents: [{ role: "user", parts }],
    config: {
      systemInstruction: SYSTEM_INSTRUCTION,
      responseMimeType: "application/json",
      responseSchema: RESPONSE_SCHEMA,
      temperature: 0.2,
    },
  });

  const text = response.text;
  if (!text) throw new Error("Gemini returned an empty response.");
  let parsed: Listing;
  try {
    parsed = JSON.parse(text) as Listing;
  } catch {
    throw new Error(`Gemini returned invalid JSON:\n${text}`);
  }
  return enforceRules(parsed, platform);
}

/** Add a seller check unless the model already wrote one on the same topic. */
function addCheck(listing: Listing, check: string, topic: RegExp): void {
  if (!listing.seller_checks_required.some((c) => topic.test(c))) {
    listing.seller_checks_required.push(check);
  }
}

function toTitleCase(s: string): string {
  return s.replace(/\S+/g, (w) => (/[A-Z].*[A-Z]|\d/.test(w) ? w : w.charAt(0).toUpperCase() + w.slice(1)));
}

const EMOJI = /[\p{Extended_Pictographic}\u{FE0F}\u{200D}]/gu;

/** Deterministic guards applied after the model, so the rules hold even if the model slips. */
export function enforceRules(input: Listing, platform: Platform): Listing {
  const listing: Listing = {
    ...input,
    primary_colors: input.primary_colors ?? [],
    detected_flaws: input.detected_flaws ?? [],
    seller_checks_required: [...(input.seller_checks_required ?? [])],
    hashtags: input.hashtags ?? [],
  };

  for (const field of ["detected_brand", "tag_size", "materials"] as const) {
    const v = listing[field];
    if (typeof v === "string" && (v.trim() === "" || /^(unknown|n\/a|none|not visible|unbranded\?)$/i.test(v.trim()))) {
      listing[field] = null;
    }
  }
  if (listing.detected_brand === null) addCheck(listing, "Brand label not legible: confirm brand before listing.", /brand/i);
  if (listing.tag_size === null) addCheck(listing, "Size tag not legible: confirm size before listing.", /\bsize\b/i);
  if (listing.materials === null) addCheck(listing, "Fabric composition not legible: check the care label.", /fabric|material|composition/i);

  if (!CONDITION_GRADES.includes(listing.condition_grade)) {
    addCheck(listing, `Model returned an invalid condition grade ("${String(listing.condition_grade)}"): set it by hand.`, /condition grade/i);
    listing.condition_grade = "Good";
  }

  const p = listing.suggested_price_gbp;
  if (p && p.quick_sale > p.market_value) {
    listing.suggested_price_gbp = { quick_sale: p.market_value, market_value: p.quick_sale };
  }
  addCheck(listing, "Prices are estimates from the photos only: compare recent sold listings.", /pric/i);

  if (platform === "ebay") {
    let title = toTitleCase(listing.listing_title.replace(EMOJI, "").replace(/\s+/g, " ").trim());
    if (title.length > 80) {
      title = title.slice(0, 81).replace(/\s+\S*$/, "").trim();
      if (title.length > 80) title = title.slice(0, 80).trim();
      addCheck(listing, "eBay title was over 80 characters and was shortened: review it.", /title/i);
    }
    listing.listing_title = title;
    listing.listing_description = listing.listing_description.replace(EMOJI, "");
    listing.hashtags = [];
  }

  if (platform === "depop") {
    listing.hashtags = [
      ...new Set(listing.hashtags.map((h) => h.replace(/^#/, "").replace(/\s+/g, "").toLowerCase()).filter(Boolean)),
    ];
    if (listing.hashtags.length > 8) listing.hashtags = listing.hashtags.slice(0, 8);
    if (listing.hashtags.length < 8) {
      addCheck(listing, `Depop expects 8 hashtags; only ${listing.hashtags.length} were generated.`, /hashtag/i);
    }
  }

  return listing;
}
