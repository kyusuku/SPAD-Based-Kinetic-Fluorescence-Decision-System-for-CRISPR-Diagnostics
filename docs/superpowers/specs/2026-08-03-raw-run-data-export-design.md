# Raw Run-Data Export Design

## Goal

Add one `Save Data` control to the real-time SPAD dashboard so a complete
acquisition can be archived and reproduced for thesis analysis. Recording
begins when the user starts a run, excludes every frame received while the run
is paused, resumes into the same recording after `Resume`, and ends when the
user selects `Save Data`.

The export preserves the original histogram packets as the primary raw data
while also retaining the timing, calibration, and decision metadata needed to
reconstruct the dashboard output.

## Intended Manual Workflow

The export supports the manually stepped fluorescence-equivalent simulation:

| Concentration | Active measurement time |
| --- | ---: |
| 0 ug/mL | 20 s |
| 10-100 ug/mL | 6 s at each 10 ug/mL level |
| 110-200 ug/mL | 10 s at each 10 ug/mL level |
| 210-250 ug/mL | 20 s at each 10 ug/mL level |
| 260 ug/mL | 30 s |
| 270 ug/mL | 40 s |
| 280 ug/mL | 60 s |
| 290 ug/mL | 60 s or the remaining acquisition time |

For every transition, the operator pauses at the intended active-time
checkpoint, replaces the complete prepared sample, allows the optical signal
to settle while paused, and resumes acquisition. Paused wall-clock time does
not advance the active timer and paused frames do not enter the saved raw data
or the dashboard calculations.

This experiment is reported as a manually stepped fluorescence-equivalent
system simulation, not as biochemical validation of Cas12 or Cas13 kinetics.

## User Interface Contract

- Add one `Save Data` button to the header beside `Reset` and the existing
  run/pause control.
- The button is disabled before a run and when the current run contains no
  active histogram frames.
- Selecting `Save Data` while live first pauses the run, freezes a consistent
  snapshot, and then starts the download.
- Selecting `Save Data` while already paused exports the same accumulated run
  without resuming it.
- A successful save leaves the run paused and preserves the in-memory data and
  charts until `Reset`.
- A second save before new active frames arrive is allowed and produces the
  same raw packets and timeline with a new export timestamp and save event.
- `Reset` clears the recording together with the existing assay state. If
  active frames have not been saved, `Reset` requires confirmation before
  discarding them.
- Starting a new run after reset creates a new recording and cannot append to
  the preceding run.

## Export Artifact

One browser download is created with a UTC timestamped name:

```text
spad_run_YYYYMMDDTHHMMSSZ.zip
```

The ZIP contains the following files.

### `raw_packets.txt`

This is the authoritative raw measurement artifact. Each line contains one
complete, checksum-bearing SPAD histogram packet encoded as uppercase,
space-separated hexadecimal bytes. It preserves the established format used
by the project's `data_v2` and `data_v3` recordings:

```text
7E E7 05 40 08 20 ... CHECKSUM
```

- Packets remain in acquisition order.
- Only complete histogram packets received during active acquisition are
  included.
- Packets received while paused are intentionally omitted because they were
  not processed by the dashboard.
- Non-histogram control packets and malformed/incomplete packets are omitted.
- Malformed-packet counts remain available in metadata.
- The saved packet bytes are the original received bytes, not regenerated from
  decoded histogram values.

This format remains consumable by the existing hex-dump decoding and
calibration tooling.

### `timeline.csv`

This table gives every saved packet an explicit time and processed result. It
contains one row per line in `raw_packets.txt`, joined by `frame_index`:

1. `frame_index` - zero-based active-frame index;
2. `active_time_ms` - pause-excluding acquisition time at receipt;
3. `wall_time_utc` - ISO 8601 receipt timestamp;
4. `signal_counts` - background-corrected integrated signal, if calculable;
5. `predicted_concentration_ug_ml` - linear-model estimate, if calculable;
6. `prediction_status` - `valid`, `below_range`, `above_range`, or `invalid`;
7. `block_index` - two-second block index used by the dashboard; and
8. `packet_byte_length` - complete packet size for integrity checks.

Invalid or unavailable numeric values are written as empty CSV fields rather
than zero, `NaN`, or infinity.

### `events.csv`

This table records the run state and decision history:

- `run_started`;
- `paused`;
- `resumed`;
- completed two-second block means;
- published lower/midpoint/upper interval updates;
- `positive_latched` with time to positive;
- `save_requested`.

Each event includes wall-clock time and active time. Pause and resume events
therefore preserve the manual sample-change history without placing paused
frames into the raw measurement file.

### `metadata.json`

The metadata snapshot contains:

- export schema version;
- run start, save request, and export timestamps in UTC;
- active duration, paused duration, and wall-clock duration;
- saved active-frame count;
- transport-level and frame-level malformed counts;
- below-range and above-range frame counts;
- final transport and detection states;
- final published interval and time to positive;
- the configured detection threshold and block/statistical settings;
- the complete calibration bundle used during the run, including signal
  processing settings, coefficients, units, and valid range;
- filenames and row/packet counts for every artifact; and
- a SHA-256 checksum for `raw_packets.txt`, `timeline.csv`, and `events.csv`
  when the browser cryptography API is available.

## Data Ownership and Flow

`SpadHistogram` remains the owner of Web Serial framing because it sees the
original complete packet bytes. A dedicated run recorder receives each complete
histogram packet before the payload is decoded. The recorder:

1. checks whether a run is active and not paused;
2. copies the original packet bytes so later serial-buffer reuse cannot mutate
   saved data;
3. captures active and wall-clock receipt times;
4. receives the prediction result after the normal pipeline processes the
   payload; and
5. appends one immutable frame record.

The existing decode, calibration, block aggregation, confidence evaluation,
and display paths remain the scientific source of truth and are not duplicated
inside the recorder.

`App` continues to own the visible assay state. It forwards completed block and
decision events to the recorder and owns the `Save Data` button state. Export
assembly is implemented in a separate utility so packet serialization, CSV
escaping, metadata validation, checksum generation, and download behavior can
be unit tested without React or Web Serial.

## Memory and File-Size Boundaries

The recorder stores original packet bytes in memory only for the current run.
At approximately two frames per second, an eight-minute run contains about 960
packets and roughly 8 MB of binary packet data before text serialization. The
hexadecimal TXT representation is larger, but remains practical for the
expected capstone run length.

The recorder does not silently drop oldest frames or impose a hidden duration
cutoff, because either behavior would make the saved run appear complete when
it is not. If the browser cannot allocate or serialize the full run, export
fails visibly and the in-memory recording remains available for retry.

## Failure Handling

- If ZIP creation fails, the run remains paused and the in-memory recording is
  preserved so the user can retry.
- If the browser blocks the download, the UI shows an actionable error and does
  not mark the run as saved.
- If checksum generation is unavailable, export continues and metadata records
  that checksums were not generated.
- Malformed or partial serial input increments diagnostic counters but is not
  represented as a valid raw histogram packet.
- A frame whose packet is complete but whose prediction is invalid remains in
  `raw_packets.txt` and `timeline.csv`; its status explains why it did not enter
  the statistical evidence.
- Export serialization must reject non-finite JSON numbers and use empty CSV
  values for unavailable numeric fields.

## Verification

### Unit tests

- The recorder begins empty and records the first active complete packet.
- Paused packets are excluded while pause/resume events are retained.
- Resume appends to the existing run with a monotonic active-frame index and
  active timestamp.
- A complete out-of-range frame is saved with its prediction status.
- Reset clears saved packets and events after confirmation logic allows it.
- Raw TXT serialization preserves every byte, packet order, uppercase hex
  formatting, line count, and trailing checksum.
- Timeline rows align one-to-one with raw packet lines.
- CSV escaping and empty unavailable values are stable.
- Metadata embeds the exact calibration and decision configuration.
- Saving while live pauses before the export snapshot is taken.
- An export failure preserves the recording for retry.
- Recording and export never silently truncate data.

### Compatibility test

A generated `raw_packets.txt` fixture is parsed by the established SPAD
hex-dump decoder and yields the same histogram bins as the browser decoder for
every saved frame.

### Component tests

- `Save Data` is disabled before any active frame and enabled afterward.
- Pause, resume, save, repeated save, and unsaved-reset confirmation follow the
  UI contract.
- Export errors are announced accessibly without clearing charts or assay
  state.

### End-to-end manual check

Run a short sequence with one active segment, one paused sample change, and one
resumed segment. Save the run and verify:

1. the packet count equals the active frames shown by the run record;
2. no packets from the paused interval appear in `raw_packets.txt`;
3. pause and resume events appear in `events.csv`;
4. the exported calibration matches `model_equations.json`;
5. decoding `raw_packets.txt` reproduces the saved per-frame signals; and
6. recalculating the two-second blocks and decision events reproduces the UI
   result and time to positive.

## Acceptance Criteria

1. One `Save Data` action downloads one timestamped ZIP.
2. Every complete active histogram packet from `Run` through the save snapshot
   is preserved byte-for-byte and in order.
3. No frame received during a paused interval appears in the raw TXT or
   timeline.
4. Pause/resume events and durations remain reconstructable from metadata and
   events.
5. Raw TXT output remains compatible with the established SPAD hex decoder.
6. The export contains enough configuration and timing information to
   reproduce frame predictions, blocks, intervals, plots, and the positive
   decision.
7. Save/export failures never destroy an unsaved run.
8. Existing serial acquisition, pause/resume behavior, calibration, detection,
   plotting, and replay behavior remain unchanged outside data recording and
   export.
