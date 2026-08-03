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

```bash
git clone git@github.com:xandrabai/SPAD-Based-Kinetic-Fluorescence-Decision-System-for-CRISPR-Diagnostics.git
cd SPAD-Based-Kinetic-Fluorescence-Decision-System-for-CRISPR-Diagnostics
npm install
npm run dev
```

This starts a local dev server (Vite will print the URL, usually `http://localhost:5173`).
Open it in Chrome or Edge. Click **RUN** to open the serial port picker and connect to the
board.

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

The project is deployed on **Vercel** (project: `crispr_diagnostics`). The easiest way to
deploy is manually from the command line:

```bash
npm install -g vercel   # one-time
vercel login            # one-time, use the account with access to the project
vercel --prod
```

Alternatively, if the GitHub repo is connected to Vercel, pushing to `main` also triggers a
production deployment automatically — no extra steps needed. You can check deployment status
at [vercel.com](https://vercel.com/dashboard).

## Notes

- Web Serial requires a secure context (`localhost` is fine for dev; the deployed site is
  HTTPS, so that's fine too) — it will not work over plain HTTP.
- `node_modules/` and `dist/` are currently committed to this repo. You don't need to do
  anything special about that, but don't hand-edit files inside them.
