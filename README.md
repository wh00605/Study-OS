# Study OS

A one-page study dashboard for University of Surrey modules. It lists deadlines and readings, and plans each day's work around them.

Live site: https://wh00605.github.io/Study-OS/

## How it works

- `data.js` holds the deadlines imported from the SurreyLearn calendar feed. Edit it, or re-import, to add new modules.
- `index.html` is the whole app. There is no build step.
- Ticks, hour changes, deleted items and items added in the page are saved in the browser's local storage. Use **Study hours → Export progress / Import progress** to move them between devices.

## Planner

Work is placed earliest deadline first. Each task can start a fixed number of days before it is due (a week for problem sets and readings, six weeks for an assessment) and goes on the earliest days that still have free study hours. Anything that will not fit is flagged.

## Notes on the data

ECO1014's weekly checklist (lectures, readings, quizzes, midterm) is dated 2027 in SurreyLearn. Those items were moved back 52 weeks to the same week of the 2026/27 term and are tagged "date estimated". Lecture and seminar times come from the checklist, not the timetable.

## Garment listing CLI

A separate Node.js tool in this repo (`src/`) that turns raw photos of one secondhand garment into studio cutouts and a listing JSON for Vinted, Depop or eBay.

```bash
npm install
cp .env.example .env   # add FAL_KEY and GEMINI_API_KEY
# put 1-4 photos in ./input (front, back, label, flaw close-up)
npm run process -- --platform=vinted --bg=white
```

Options: `--platform=vinted|depop|ebay`, `--bg=white|warm|transparent`.

Output:

- `output/studio_<name>.png`: the garment on a square `#FFFFFF` or `#F7F5F0` canvas with a soft two-layer drop shadow, or a transparent cutout.
- `output/listing.json`: brand, size, materials, condition, flaws, seller checks, title, description, prices and hashtags.

Pixel lock: the fal.ai Bria model only supplies the alpha mask. The garment's RGB values are copied byte for byte from the original photo (after EXIF rotation), and each output is decoded again and checked. Any changed opaque pixel aborts that image.

Listing honesty: Gemini (`gemini-2.5-flash`) gets a strict system instruction and a JSON schema. Brand, size and materials must come from a legible label or are `null`. After the model replies, code re-applies the rules: missing fields add seller checks, the eBay title is capped at 80 characters in Title Case without emojis, and Depop hashtags are normalised to 8.

Run `npm run typecheck` to type-check.
