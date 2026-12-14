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

Options: `--platform=vinted|depop|ebay`, `--bg=white|warm|transparent`, `--lift=on|off` (default `on`).

Output:

- `output/studio_<name>.png`: a 1200x1500 (4:5) flat-lay shot. The garment is trimmed to its outline, scaled to fit inside 144px of padding and centred on a radial studio backdrop (`#FCFCFC` to `#F0F0F0` for `white`, `#F6F4F0` to `#EAE6DF` for `warm`), with a directional contact shadow and a tight edge shadow. `transparent` gives the same layout with no backdrop or shadow.
- `output/debug_compare.png`: each cropped original next to its studio result, one row per photo, for spotting mask errors.
- `output/listing.json`: brand, size, materials, condition, flaws, seller checks, title, description, prices and hashtags.

What happens to the garment pixels:

- Solid black or white letterbox bars (phone screenshots) are cropped off first, losslessly, so the model and Gemini get full resolution on the photo. A side is only cropped where the photo meets the bar along a straight line.
- fal.ai BiRefNet v2 (`General Use (Heavy)`, 2048x2048) only supplies the mask. Colour comes from the original photo (after EXIF rotation), never from the model.
- The mask's soft edge values are kept (no thresholding), then feathered with a 0.6px blur so edges are anti-aliased.
- The garment is scaled uniformly to fit the canvas. This resamples pixels but adds nothing.
- With `--lift=on`, one global brightness curve lifts dark tones slightly. It scales R, G and B together (hue unchanged), is monotonic (a stain stays darker than the fabric around it) and is capped at +10%. Use `--lift=off` to keep colours exactly as photographed.
- Nothing else touches the garment. Each saved PNG is decoded again and every opaque garment pixel is compared with the garment layer. A mismatch means a shadow or backdrop leaked onto the garment, and the image is not saved.

Listing honesty: Gemini (`gemini-2.5-flash`) gets a strict system instruction and a JSON schema. Brand, size and materials must come from a legible label or are `null`. After the model replies, code re-applies the rules: missing fields add seller checks, the eBay title is capped at 80 characters in Title Case without emojis, and Depop hashtags are normalised to 8.

Run `npm run typecheck` to type-check.
