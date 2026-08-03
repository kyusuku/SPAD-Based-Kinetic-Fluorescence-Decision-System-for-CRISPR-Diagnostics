import { zipSync } from 'fflate';

const encoder = new TextEncoder();

function csvCell(value) {
  if (
    value === null
    || value === undefined
    || (typeof value === 'number' && !Number.isFinite(value))
  ) {
    return '';
  }
  const text = String(value);
  if (!/[",\r\n]/.test(text)) return text;
  return `"${text.replaceAll('"', '""')}"`;
}

function sanitizeForJson(value) {
  if (typeof value === 'number' && !Number.isFinite(value)) return null;
  if (Array.isArray(value)) return value.map(sanitizeForJson);
  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value)
        .filter(([, child]) => child !== undefined)
        .map(([key, child]) => [key, sanitizeForJson(child)]),
    );
  }
  return value;
}

function textBytes(text) {
  return new Uint8Array(encoder.encode(text));
}

async function sha256(bytes) {
  if (!globalThis.crypto?.subtle) {
    throw new Error('SHA-256 is unavailable in this browser');
  }
  const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

function archiveTimestamp(isoTimestamp) {
  return new Date(isoTimestamp)
    .toISOString()
    .replaceAll('-', '')
    .replaceAll(':', '')
    .replace(/\.\d{3}Z$/, 'Z');
}

export function serializeRawPackets(frames) {
  if (frames.length === 0) return '';
  return `${frames
    .map(({ packet }) => Array.from(
      packet,
      (byte) => byte.toString(16).padStart(2, '0').toUpperCase(),
    ).join(' '))
    .join('\n')}\n`;
}

export function serializeTimelineCsv(frames) {
  const header = [
    'frame_index',
    'active_time_ms',
    'wall_time_utc',
    'signal_counts',
    'predicted_concentration_ug_ml',
    'status',
    'block_index',
    'packet_byte_length',
  ];
  const rows = frames.map((frame) => [
    frame.frameIndex,
    frame.activeTimeMs,
    frame.wallTimeUtc,
    frame.signalCounts,
    frame.predictedConcentrationUgMl,
    frame.status,
    frame.blockIndex,
    frame.packetByteLength,
  ].map(csvCell).join(','));
  return `${[header.join(','), ...rows].join('\n')}\n`;
}

export function serializeEventsCsv(events) {
  const header = 'event_index,type,active_time_ms,wall_time_utc,data_json';
  const rows = events.map((event) => [
    event.eventIndex,
    event.type,
    event.activeTimeMs,
    event.wallTimeUtc,
    event.data === undefined ? '' : JSON.stringify(sanitizeForJson(event.data)),
  ].map(csvCell).join(','));
  return `${[header, ...rows].join('\n')}\n`;
}

export async function buildRunArchive(snapshot) {
  if (snapshot.frames.length === 0) {
    throw new Error('No raw SPAD frames are available to save');
  }

  const rawPackets = textBytes(serializeRawPackets(snapshot.frames));
  const timeline = textBytes(serializeTimelineCsv(snapshot.frames));
  const events = textBytes(serializeEventsCsv(snapshot.events));
  const fileEntries = {
    'raw_packets.txt': rawPackets,
    'timeline.csv': timeline,
    'events.csv': events,
  };
  const hashes = await Promise.all(
    Object.values(fileEntries).map((bytes) => sha256(bytes)),
  );
  const files = Object.fromEntries(
    Object.entries(fileEntries).map(([name, bytes], index) => [name, {
      byteLength: bytes.length,
      sha256: hashes[index],
    }]),
  );
  const lastFrame = snapshot.frames.at(-1);
  const metadata = sanitizeForJson({
    schemaVersion: 1,
    runId: snapshot.runId,
    sourceType: snapshot.sourceType,
    startedAtUtc: snapshot.startedAtUtc,
    savedAtUtc: snapshot.savedAtUtc,
    durations: {
      activeMs: lastFrame?.activeTimeMs ?? 0,
      wallMs: Math.max(
        0,
        new Date(snapshot.savedAtUtc).getTime() - new Date(snapshot.startedAtUtc).getTime(),
      ),
    },
    counts: {
      frames: snapshot.frames.length,
      events: snapshot.events.length,
    },
    finalState: snapshot.finalState,
    configuration: snapshot.configuration,
    calibration: snapshot.calibration,
    files,
  });
  const metadataBytes = textBytes(`${JSON.stringify(metadata, null, 2)}\n`);
  const bytes = zipSync({
    ...fileEntries,
    'metadata.json': metadataBytes,
  }, { level: 6 });

  return {
    filename: `spad_run_${archiveTimestamp(snapshot.savedAtUtc)}.zip`,
    bytes,
    metadata,
  };
}

export function downloadRunArchive(archive) {
  const blob = new Blob([archive.bytes], { type: 'application/zip' });
  const objectUrl = URL.createObjectURL(blob);
  try {
    const anchor = document.createElement('a');
    anchor.href = objectUrl;
    anchor.download = archive.filename;
    anchor.click();
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}
