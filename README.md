# SPAD-Based Kinetic Fluorescence Dashboard

Real-time dashboard for the CRISPR pathogen detector. It reads the raw photon-counting
histogram from the SPAD hardware over USB (Web Serial), runs it through the regression
model, and reports a POSITIVE/NEGATIVE call once the result is statistically confident.

## Prerequisites

- **Node.js** 18+ and npm
- **Google Chrome or Microsoft Edge** — the hardware connection uses the [Web Serial
  API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API), which Firefox and
  Safari do not support
- The SPAD board connected over USB (only needed to test live data; the UI itself runs
  without it)

## Running it locally

Clone the fork and install the exact dependency versions recorded in
`package-lock.json`:

```bash
git clone https://github.com/kyusuku/SPAD-Based-Kinetic-Fluorescence-Decision-System-for-CRISPR-Diagnostics.git
cd SPAD-Based-Kinetic-Fluorescence-Decision-System-for-CRISPR-Diagnostics
npm ci
npm run dev
```

This starts a local dev server (Vite will print the URL, usually `http://localhost:5173`).
Open it in Chrome or Edge. Click **RUN** to open the serial port picker and connect to the
board. The browser may ask for permission to use the USB serial device.

To expose the development server to another device on the same network, run:

```bash
npm run dev -- --host 0.0.0.0
```

Use the network URL printed by Vite. Live SPAD hardware access still requires a browser and
context that support Web Serial.

### Available commands

| Command | Purpose |
|---|---|
| `npm run dev` | Start the Vite development server |
| `npm test` | Run the JavaScript/React test suite once |
| `npm run test:watch` | Re-run JavaScript/React tests as files change |
| `npm run build` | Create an optimized production build in `dist/` |
| `npm exec vite -- preview` | Serve the completed production build locally for inspection |

If dependencies are missing or damaged, remove `node_modules/` and run `npm ci` again. The
dependency directory is generated locally and is intentionally excluded from Git.

## Saving reproducible run data

The header's **Save Data** button becomes available after the first complete histogram
frame is recorded. Clicking it while the run is live automatically pauses acquisition,
downloads `spad_run_YYYYMMDDTHHMMSSZ.zip`, and leaves the current plots and run in place.
You can click **Save Data** again to make another complete snapshot. If new frames have
arrived since the last save, **Reset** asks for confirmation before discarding them.

The recorder keeps only complete, checksum-valid histogram packets processed while the
active clock is running. Packets received while the UI is paused are decoded and discarded:
they do not appear in the raw file, timeline, plots, or active duration. Malformed and
non-histogram packets are also excluded. A complete histogram packet is retained even if
its payload produces an invalid or out-of-calibration-range estimate, so the original
measurement remains available for later analysis.

Each ZIP contains exactly these files:

| File | Contents |
|---|---|
| `raw_packets.txt` | Original complete packet bytes, including header and checksum, as one uppercase space-separated hexadecimal packet per line |
| `timeline.csv` | One row per raw packet with frame index, active time, UTC wall time, signal, prediction, status, block index, and packet length |
| `events.csv` | Run start, pause/resume, completed-block, confidence-interval, positive-latch, and save-request events |
| `metadata.json` | Run timing/counts, final decision state, acquisition configuration, the full saved calibration bundle, and SHA-256 hashes for the three data files |

The raw TXT convention remains compatible with the existing packet parser: a packet is a
six-byte header, the declared payload, and one checksum byte. To reconstruct a histogram,
extract the ZIP and pass `raw_packets.txt` to the existing analysis script, for example:

```bash
python3 path/to/plot_spad_histogram.py raw_packets.txt reconstructed.svg
```

To reproduce the dashboard's **30 s Block-Mean Average** directly from the saved ZIP,
run the following command from the repository root. Replace the example ZIP name with the
actual downloaded filename; the ZIP can be anywhere on your computer and does not need to
be extracted.

```bash
python3 scripts/analyze_saved_run.py "spad_run_20260803T143234Z.zip" --out run_01_results
```

The output directory contains `30s_block_means.csv`, a thesis-ready
`30s_block_mean_plot.svg` and `30s_block_mean_plot.png`, plus the valid frame-level
concentration data and plot. The calculation matches the UI: each plotted point is the
equal-weight mean of completed 2 s block means inside a complete, non-overlapping 30 s
active-time window. An incomplete final 30 s window is intentionally omitted, and paused
time contributes no frames or elapsed active time.

Keep the ZIP itself with the thesis evidence. The CSV and metadata files provide the timing
and calibration provenance needed to interpret the raw packets; the dashboard's plotted
values alone are not a substitute for the raw export.

## Manual stepped-concentration emulation

You can use the prepared fixed-concentration samples to exercise the real-time acquisition
and decision pipeline without adding automation:

1. Prepare separate whole samples at each fixed concentration.
2. Press **RUN** with the 0 ug/mL sample installed and measure for 20 active seconds.
3. Press **Pause**, replace the whole sample, and allow positioning/optics to settle while
   paused.
4. Press **Resume** and measure the new sample for the active duration below.
5. Repeat the pause/change/settle/resume cycle, then press **Save Data** at the end.

| Concentration | Active measurement time |
|---|---:|
| 0 ug/mL | 20 s |
| 10-100 ug/mL | 6 s each |
| 110-200 ug/mL | 10 s each |
| 210-250 ug/mL | 20 s each |
| 260 ug/mL | 30 s |
| 270 ug/mL | 40 s |
| 280 ug/mL | 60 s |
| 290 ug/mL | 60 s or the remaining run time |

Pause intervals appear as events, but no concentration label is fabricated in the export.
Use the documented schedule and pause/resume boundaries to map each active-time segment to
the installed sample.

This procedure is a **stepped-concentration emulation** for validating the SPAD acquisition,
calibration, plotting, and decision software. It is not a biochemical Cas12/Cas13 kinetic
reaction and must not be presented as evidence that the prepared samples reproduce Cas
activation or reporter-cleavage kinetics. Use the same distinction in the thesis methods,
figures, and captions.

## Detection rule

The current project-defined positive threshold is **30 ug/mL**. It is an
operational comparator for this prototype, not a universal qPCR limit of detection.
Live frame predictions are averaged into non-overlapping 2 s active-time blocks.
Beginning at 10 valid blocks, the dashboard uses a one-sided alpha-spending t bound
and only publishes strict record-high lower bounds. POSITIVE latches at the first
valid lower bound above 30 ug/mL; time to positive freezes, while detection and
higher-bound updates continue.

The lower bound includes live measurement variability conditional on the saved
linear calibration. It does not include uncertainty in the fitted calibration
coefficients.

## Replay verification

Run `npm run dev`, then open `http://localhost:5173/?replay=positive`. RUN uses a
deterministic positive payload sequence instead of opening Web Serial. The replay
must latch POSITIVE and continue increasing the lower-bound number afterward.

## Making changes

- `src/app/App.tsx` — layout, header, and the two result/average panels
- `src/app/components/SpadHistogram.jsx` — serial/replay transport and raw histogram plot
- `src/app/components/ConcentrationTimeChart.jsx` — published lower-bound plot
- `src/app/utils/concentrationPredictor.js` — the regression model (don't touch unless the
  calibration itself is changing)
- `src/app/utils/config.js` — threshold, block duration, minimum blocks, and run alpha
- `src/app/utils/predictionConfidence.js` — alpha-spent sequential confidence calculation

Before pushing, run the tests and check that the production build succeeds:

```bash
npm test
npm run build
```

Then commit and push as usual:

```bash
git add <files>
git commit -m "describe your change"
git push origin main
```

## Updating the live website

The fork includes a GitHub Pages workflow. Pushing `main` to
`kyusuku/SPAD-Based-Kinetic-Fluorescence-Decision-System-for-CRISPR-Diagnostics` installs
dependencies with `npm ci`, runs `npm run build`, and publishes `dist/` automatically. Check
the repository's **Actions** and **Deployments** pages for the result.

## Notes

- Web Serial requires a secure context (`localhost` is fine for dev; the deployed site is
  HTTPS, so that's fine too) — it will not work over plain HTTP.
- `node_modules/` is generated by `npm ci`, ignored by Git, and must not be committed.
- `dist/` is generated by `npm run build`; do not hand-edit its files.
