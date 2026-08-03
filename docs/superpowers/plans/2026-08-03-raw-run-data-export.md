# Raw Run-Data Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one-click export of every complete raw SPAD histogram packet received during active acquisition, together with aligned predictions, run events, calibration metadata, and checksums in a reproducible ZIP archive.

**Architecture:** The serial decoder becomes the single packet-framing boundary and returns the original checksum-bearing packet beside its payload. `SpadHistogram` owns an append-only in-memory run recorder, so paused input never enters the recording. A pure export module snapshots the recorder, serializes the four required files, hashes them, and packages them with `fflate`; `App` only owns button state, user messages, and reset confirmation.

**Tech Stack:** React 18, TypeScript/JavaScript, Vite, Vitest, Testing Library, Web Serial API, Web Crypto API, `fflate` 0.8.2, Python compatibility parser.

---

## File map

| Path | Responsibility |
|---|---|
| `src/app/utils/serialPacketDecoder.js` | Frame and validate complete serial packets without reconstructing their bytes |
| `src/app/utils/serialPacketDecoder.test.js` | Packet framing, checksum, chunk-boundary, and opcode tests |
| `src/app/utils/runRecorder.js` | Append-only active-run state and immutable snapshots |
| `src/app/utils/runRecorder.test.js` | Recorder lifecycle, copies, events, and saved-state tests |
| `src/app/utils/runDataExport.js` | TXT/CSV/JSON serializers, hashes, ZIP construction, browser download |
| `src/app/utils/runDataExport.test.js` | Archive schema, row alignment, metadata, and repeated-export tests |
| `src/app/utils/spadPayloadEncoder.js` | Create complete synthetic replay packets for the existing replay source |
| `src/app/utils/spadPayloadEncoder.test.js` | Synthetic packet framing and checksum tests |
| `src/app/components/SpadHistogram.jsx` | Record active frames/events and expose save through the existing imperative handle |
| `src/app/components/SpadHistogram.test.jsx` | Active-only capture, auto-pause, repeated save, and reset behavior |
| `src/app/App.tsx` | Save button, status/error feedback, and unsaved-reset confirmation |
| `src/app/App.test.tsx` | Save-button state and confirmation behavior |
| `package.json`, `package-lock.json` | Add deterministic ZIP dependency |
| `README.md` | Explain exported files, reproduction, and the manual concentration schedule |

## Task 1: Preserve complete validated serial packets

**Files:**

- Modify: `src/app/utils/serialPacketDecoder.js`
- Modify: `src/app/utils/serialPacketDecoder.test.js`

- [ ] **Step 1: Replace decoder expectations with protocol-level tests**

Add a local packet fixture builder that emits:

```js
function packet(opcode, payload) {
  const bytes = new Uint8Array(7 + payload.length);
  bytes.set([0x7e, 0xe7, opcode & 0xff, opcode >> 8, payload.length & 0xff, payload.length >> 8]);
  bytes.set(payload, 6);
  bytes[bytes.length - 1] = bytes.subarray(0, -1).reduce((sum, value) => (sum + value) & 0xff, 0);
  return bytes;
}
```

Cover these cases:

- a histogram packet returns exactly one `{ packet, payload }` frame;
- `packet` includes the header, length, payload, and trailing checksum unchanged;
- packets split across arbitrary serial chunks are reconstructed once;
- two packets in one chunk are both returned;
- bytes before a header are discarded;
- checksum failures increment `malformedPackets` and are not emitted;
- non-histogram opcodes are consumed but not emitted;
- an unreasonable payload length is rejected without unbounded buffering.

- [ ] **Step 2: Run the decoder test and observe the expected failure**

Run:

```bash
npm test -- --run src/app/utils/serialPacketDecoder.test.js
```

Expected: FAIL because the current decoder consumes only `6 + payloadLength` bytes and returns payloads without their original packet/checksum.

- [ ] **Step 3: Implement validated packet framing**

Export the shared protocol constants and helper:

```js
export const HISTOGRAM_OPCODE = 0x4005;
const HEADER = [0x7e, 0xe7];
const MAX_PAYLOAD_BYTES = 32 * 1024;

export function framePacket(opcode, payload) {
  // Build header + payload + checksum for synthetic/test input only.
}
```

Change `pushChunk()` to return:

```js
{
  histogramFrames: [{ packet: Uint8Array, payload: Uint8Array }],
  malformedPackets: number,
}
```

For live data, create both arrays using `slice()` from the framed incoming bytes. Validate the checksum over every byte except the last and require the trailing byte to equal the low eight bits of that sum. Consume valid control packets without counting them as histogram frames. Never regenerate a live packet from its payload.

- [ ] **Step 4: Re-run the focused tests**

Run:

```bash
npm test -- --run src/app/utils/serialPacketDecoder.test.js
```

Expected: PASS.

- [ ] **Step 5: Commit the decoder boundary**

```bash
git add src/app/utils/serialPacketDecoder.js src/app/utils/serialPacketDecoder.test.js
git commit -m "fix: preserve validated SPAD packets"
```

## Task 2: Build an append-only active-run recorder

**Files:**

- Create: `src/app/utils/runRecorder.js`
- Create: `src/app/utils/runRecorder.test.js`

- [ ] **Step 1: Write recorder lifecycle tests**

Test this public API:

```js
createRunRecording({ runId, startedAtUtc, configuration, calibration })
appendRunFrame(recording, frame)
appendRunEvent(recording, event)
hasUnsavedFrames(recording)
markRunSaved(recording, savedAtUtc)
snapshotRunRecording(recording, savedAtUtc)
```

Assert that:

- frame indices are zero-based and monotonic;
- `activeTimeMs` and `wallTimeUtc` are preserved separately;
- complete packet bytes are copied when appended;
- signal, prediction, status, block index, and packet length stay aligned;
- events have monotonic event indices;
- `snapshotRunRecording` deep-copies mutable arrays;
- `markRunSaved` records how many frames were included;
- appending a later frame makes the run unsaved again;
- a second snapshot without new frames remains valid for repeated Save Data.

- [ ] **Step 2: Run the new tests and observe the import failure**

Run:

```bash
npm test -- --run src/app/utils/runRecorder.test.js
```

Expected: FAIL because `runRecorder.js` does not exist.

- [ ] **Step 3: Implement the smallest recorder model**

Use a plain object suitable for a React ref:

```js
{
  runId,
  startedAtUtc,
  configuration,
  calibration,
  frames: [],
  events: [],
  savedFrameCount: 0,
  lastSavedAtUtc: null,
}
```

`appendRunFrame` must make `new Uint8Array(frame.packet)` so later serial-buffer mutation cannot change recorded evidence. Store only received active frames; do not add a paused flag or placeholder row. The caller is responsible for invoking the append function only while acquisition is active.

- [ ] **Step 4: Re-run the focused tests**

Run:

```bash
npm test -- --run src/app/utils/runRecorder.test.js
```

Expected: PASS.

- [ ] **Step 5: Commit the recorder**

```bash
git add src/app/utils/runRecorder.js src/app/utils/runRecorder.test.js
git commit -m "feat: record active SPAD run data"
```

## Task 3: Serialize and package a reproducible archive

**Files:**

- Modify: `package.json`
- Modify: `package-lock.json`
- Create: `src/app/utils/runDataExport.js`
- Create: `src/app/utils/runDataExport.test.js`

- [ ] **Step 1: Add the ZIP dependency**

Run:

```bash
npm install fflate@0.8.2
```

Expected: `package.json` and `package-lock.json` contain the pinned compatible dependency.

- [ ] **Step 2: Write export contract tests**

Build a two-frame snapshot with a pause/resume event and test:

- `raw_packets.txt` has one uppercase, space-separated hex packet per line;
- no frame/event is invented for paused wall-clock time;
- `timeline.csv` has exactly one data row per raw packet;
- CSV columns are exactly `frame_index,active_time_ms,wall_time_utc,signal_counts,predicted_concentration_ug_ml,status,block_index,packet_byte_length`;
- `events.csv` includes run start, pause, resume, block completion, positive latch, and save request where supplied;
- `metadata.json` contains run ID, start/save times, active/wall durations, counts, final decision, configuration, full calibration object, and SHA-256 for the three data files;
- the ZIP contains exactly `raw_packets.txt`, `timeline.csv`, `events.csv`, and `metadata.json`;
- the filename matches `spad_run_YYYYMMDDTHHMMSSZ.zip`;
- repeated export of the same snapshot preserves raw and timeline content while allowing the save timestamp/event metadata to differ.

- [ ] **Step 3: Run the export test and observe the expected failure**

Run:

```bash
npm test -- --run src/app/utils/runDataExport.test.js
```

Expected: FAIL because the exporter does not exist.

- [ ] **Step 4: Implement pure serializers**

Export:

```js
serializeRawPackets(frames)
serializeTimelineCsv(frames)
serializeEventsCsv(events)
buildRunArchive(snapshot)
downloadRunArchive(archive)
```

Rules:

- end text files with one newline;
- quote CSV strings only when required and double embedded quotes;
- render unavailable numeric values as empty cells, never `NaN` or `Infinity`;
- encode all text with `TextEncoder`;
- compute hashes using `crypto.subtle.digest('SHA-256', bytes)`;
- add metadata only after the hashes for the other three files are known;
- use `zipSync` from `fflate` with deterministic entry names;
- create a Blob/object URL, click a temporary anchor, and always revoke the URL.

- [ ] **Step 5: Re-run focused tests**

Run:

```bash
npm test -- --run src/app/utils/runDataExport.test.js
```

Expected: PASS.

- [ ] **Step 6: Commit the archive module**

```bash
git add package.json package-lock.json src/app/utils/runDataExport.js src/app/utils/runDataExport.test.js
git commit -m "feat: package reproducible SPAD run exports"
```

## Task 4: Record only active frames in the live/replay acquisition component

**Files:**

- Modify: `src/app/utils/spadPayloadEncoder.js`
- Modify: `src/app/utils/spadPayloadEncoder.test.js`
- Modify: `src/app/components/SpadHistogram.jsx`
- Modify: `src/app/components/SpadHistogram.test.jsx`
- Modify: `src/app/types/spad.ts`

- [ ] **Step 1: Make replay data use the same complete-packet contract**

Add a `frameForConcentration(concentration, options)` helper to `spadPayloadEncoder.js`. It must use `framePacket(HISTOGRAM_OPCODE, payloadForConcentration(...))` and return both the complete packet and its decoded payload. Add tests for header, opcode, declared length, payload identity, and checksum.

- [ ] **Step 2: Add acquisition behavior tests before integration**

Extend `SpadHistogram.test.jsx` with a fake serial source that emits known complete packets. Assert:

- a frame received after Run is recorded;
- frames arriving while Pause is active are decoded/consumed but not recorded or plotted;
- the first frame after Resume is recorded with continuous active time, excluding the pause duration;
- malformed packets and non-histogram packets are excluded;
- complete but out-of-calibration-range frames remain in raw/timeline evidence;
- Save Data while running first pauses acquisition, adds `save_requested`, downloads once, and leaves the component paused;
- Save Data while already paused does not resume;
- repeated Save Data works and does not duplicate recorded frames;
- Reset clears the recorder after the parent confirmation gate allows it.

Expose archive creation as an injectable prop in tests so no browser download implementation must be faked at component level.

- [ ] **Step 3: Run the focused component and encoder tests**

Run:

```bash
npm test -- --run src/app/utils/spadPayloadEncoder.test.js src/app/components/SpadHistogram.test.jsx
```

Expected: FAIL because replay emits payloads only and the component handle has no recording/save API.

- [ ] **Step 4: Create and retain one run recorder**

In `SpadHistogram`, add refs for:

```js
const recordingRef = useRef(null);
const latestEvidenceRef = useRef(null);
const blockIndexRef = useRef(null);
```

Create the recording at the first transition into active acquisition, embedding a cloned calibration JSON object and current run configuration. Keep it until Reset; Pause/Resume must never replace it.

Extend the imperative handle/type with:

```ts
saveData(): Promise<void>;
hasUnsavedData(): boolean;
getRecordedFrameCount(): number;
```

Add `onRecordingChange`, `onSaveStarted`, `onSaveCompleted`, and `onSaveError` callbacks so the parent can render state without owning packet arrays.

- [ ] **Step 5: Record at the single frame-processing boundary**

Replace payload-only processing with:

```js
decoded.histogramFrames.forEach(({ packet, payload }) => {
  if (pausedRef.current) return;
  const evidence = updatePlotWithFrame(payload);
  appendRunFrame(recordingRef.current, {
    packet,
    activeTimeMs: getActiveElapsedMs(),
    wallTimeUtc: new Date().toISOString(),
    signalCounts: evidence.signal,
    predictedConcentrationUgMl: evidence.prediction,
    status: evidence.status,
    blockIndex: blockIndexRef.current,
  });
});
```

Refactor `updatePlotWithFrame` to return the exact evidence used for the UI. Do not derive export predictions later from rounded chart state. Preserve raw frames even if the prediction is invalid or outside the configured calibration range.

Both live serial and replay must enter through this same method. Replay may synthesize packet bytes because it has no hardware originals; mark source type in metadata.

- [ ] **Step 6: Record run events at their existing state transitions**

Append events using current active and wall time for:

- `run_started`;
- `paused` and `resumed`;
- `block_completed` with block index, frame count, mean, standard error, and bound values;
- `interval_updated` with lower/midpoint/upper predictions;
- `positive_latched` with threshold and time-to-positive;
- `save_requested` immediately after auto-pause and before snapshot.

Do not attempt to infer manual concentration labels. The operator's schedule belongs in the documented protocol, while the acquisition evidence records only what the instrument and estimator observed.

- [ ] **Step 7: Implement atomic Save Data behavior**

`saveData()` must:

1. reject clearly when no frames exist;
2. pause if currently active and append the pause event;
3. append `save_requested`;
4. snapshot the full run;
5. build and download the archive;
6. call `markRunSaved` only after the download action succeeds;
7. remain paused and retain all charts/recorded data;
8. surface failure without discarding or marking data saved.

- [ ] **Step 8: Re-run the focused tests**

Run:

```bash
npm test -- --run src/app/utils/spadPayloadEncoder.test.js src/app/components/SpadHistogram.test.jsx
```

Expected: PASS.

- [ ] **Step 9: Commit the acquisition integration**

```bash
git add src/app/utils/spadPayloadEncoder.js src/app/utils/spadPayloadEncoder.test.js src/app/components/SpadHistogram.jsx src/app/components/SpadHistogram.test.jsx src/app/types/spad.ts
git commit -m "feat: capture active SPAD run packets"
```

## Task 5: Add the Save Data UI and unsaved reset guard

**Files:**

- Modify: `src/app/App.tsx`
- Modify: `src/app/App.test.tsx`

- [ ] **Step 1: Write the parent UI tests**

Mock the `SpadHistogram` imperative handle and assert:

- Save Data is visible in the header and disabled before a frame exists;
- it becomes enabled after `onRecordingChange` reports at least one frame;
- clicking it calls `saveData()` once and disables controls while packaging;
- success reports the downloaded filename and that acquisition is paused;
- failure reports an actionable error and preserves unsaved state;
- Reset proceeds immediately when there are no unsaved frames;
- Reset calls `window.confirm` when unsaved frames exist;
- cancelling the confirmation leaves charts, transport state, and recorder intact;
- confirming reset clears UI recording state and calls the component reset.

- [ ] **Step 2: Run the App tests and observe the expected failures**

Run:

```bash
npm test -- --run src/app/App.test.tsx
```

Expected: FAIL because the header has no Save Data button or unsaved state.

- [ ] **Step 3: Add minimal recording/export UI state**

Track only:

```ts
const [recordedFrameCount, setRecordedFrameCount] = useState(0);
const [hasUnsavedData, setHasUnsavedData] = useState(false);
const [isSaving, setIsSaving] = useState(false);
const [saveMessage, setSaveMessage] = useState<string | null>(null);
const [saveError, setSaveError] = useState<string | null>(null);
```

Add a `Download` icon button labelled **Save Data** beside Reset and Run/Pause. Disable it when there are no recorded frames or while saving. Preserve existing layout and responsive behavior.

- [ ] **Step 4: Guard destructive reset**

Before invoking the existing reset flow:

```ts
if (spadRef.current?.hasUnsavedData()) {
  const confirmed = window.confirm(
    'This run contains unsaved raw photon-count data. Reset and discard it?'
  );
  if (!confirmed) return;
}
```

After a confirmed reset, clear all export status alongside the existing chart/decision state.

- [ ] **Step 5: Re-run the App and component tests**

Run:

```bash
npm test -- --run src/app/App.test.tsx src/app/components/SpadHistogram.test.jsx
```

Expected: PASS.

- [ ] **Step 6: Commit the UI**

```bash
git add src/app/App.tsx src/app/App.test.tsx
git commit -m "feat: add SPAD run data download"
```

## Task 6: Document and verify legacy TXT compatibility

**Files:**

- Modify: `README.md`
- Create: `src/app/utils/rawPacketCompatibility.test.js`

- [ ] **Step 1: Add a byte-for-byte compatibility test**

Read a representative fixture line from the existing raw-data format or embed one complete small framed packet. Serialize it with `serializeRawPackets`, parse the resulting tokens back to bytes, and assert exact byte equality including checksum. Also assert the line can be segmented by the legacy rule:

```text
packet_bytes = 6-byte header + declared payload length + 1 checksum byte
```

The test must fail if the checksum is omitted, hex case/spacing becomes ambiguous, or multiple packets appear on one line.

- [ ] **Step 2: Run the compatibility test**

Run:

```bash
npm test -- --run src/app/utils/rawPacketCompatibility.test.js
```

Expected: PASS after Tasks 1-3; if it fails, fix the serializer rather than weakening the fixture.

- [ ] **Step 3: Document the archive and manual protocol**

Add a README section covering:

- Save Data captures only complete histogram packets processed while active;
- Pause time and frames received while paused are deliberately absent;
- Save Data auto-pauses, keeps the UI/run intact, and can be clicked again;
- Reset warns when raw frames have not been saved;
- `raw_packets.txt`, `timeline.csv`, `events.csv`, and `metadata.json` contents;
- SHA-256 verification and calibration/config provenance;
- the manual whole-sample replacement protocol and settling during Pause;
- the concentration schedule:

| Concentration | Active measurement time |
|---|---:|
| 0 µg/mL | 20 s |
| 10-100 µg/mL | 6 s each |
| 110-200 µg/mL | 10 s each |
| 210-250 µg/mL | 20 s each |
| 260 µg/mL | 30 s |
| 270 µg/mL | 40 s |
| 280 µg/mL | 60 s |
| 290 µg/mL | 60 s or remaining time |

State the scientific limitation plainly: this produces a reproducible stepped-concentration replay/validation trace, not a biochemical Cas12/Cas13 kinetic reaction. Thesis wording must call it a simulated or emulated input trajectory.

- [ ] **Step 4: Commit documentation and compatibility coverage**

```bash
git add README.md src/app/utils/rawPacketCompatibility.test.js
git commit -m "docs: explain reproducible SPAD run exports"
```

## Task 7: Full verification and thesis-reproduction smoke test

**Files:**

- Verify all files changed in Tasks 1-6
- Use existing: `../code/plot_spad_histogram.py` (or resolve its current sibling path before running)

- [ ] **Step 1: Run the full automated test suite**

Run:

```bash
npm test -- --run
```

Expected: all tests pass; no existing packet/plot/calibration behavior regresses.

- [ ] **Step 2: Run a production build**

Run:

```bash
npm run build
```

Expected: Vite build exits successfully without type/import errors.

- [ ] **Step 3: Inspect code-quality and dependency changes**

Run:

```bash
git diff --check
npm ls fflate
git status --short
```

Expected: no whitespace errors, one resolved `fflate@0.8.2`, and only intended changes.

- [ ] **Step 4: Perform a browser-level manual check**

Using replay mode or a safe serial source:

1. start acquisition and wait for frames;
2. pause and confirm active time stops;
3. leave packets arriving during pause, then resume;
4. save while running and confirm the UI auto-pauses;
5. inspect the ZIP entry names and metadata;
6. confirm raw-line count equals timeline data-row count and metadata frame count;
7. click Save Data again and confirm a second valid archive;
8. resume, collect another frame, then verify Reset warns about unsaved data.

- [ ] **Step 5: Verify the exported raw TXT with the existing Python workflow**

Extract `raw_packets.txt` from the generated ZIP into a temporary directory. Resolve the current `plot_spad_histogram.py` path and run:

```bash
python3 ../code/plot_spad_histogram.py /tmp/spad-export-check/raw_packets.txt /tmp/spad-export-check/plot.svg
```

Expected: the parser reports the same number of packets as `metadata.json`, writes the SVG/summary CSV, and reports no checksum/truncation error. Adjust only the relative script path to match the checkout; do not alter the exported file for the check.

- [ ] **Step 6: Review the final diff against the approved design**

Confirm all of the following before declaring completion:

- exact original live packet bytes are exported;
- paused frames never appear in raw or timeline output;
- invalid/out-of-range complete histogram frames remain reproducible;
- Save Data auto-pauses and never clears the run;
- repeated saves work;
- reset protects unsaved data;
- calibration, configuration, events, timestamps, and hashes are present;
- no concentration-transition labels are fabricated from the manual protocol;
- documentation calls the procedure an emulation, not a real Cas reaction.

- [ ] **Step 7: Record verification evidence in the handoff**

Report the exact test count, build result, Python packet count, archive entries, and any browser-only limitation. Do not claim that downloading an archive scientifically validates Cas12/Cas13 kinetics.
