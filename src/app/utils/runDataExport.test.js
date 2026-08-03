import { strFromU8, unzipSync } from 'fflate';
import { describe, expect, it, vi } from 'vitest';
import { framePacket, HISTOGRAM_OPCODE } from './serialPacketDecoder';
import {
  buildRunArchive,
  downloadRunArchive,
  serializeEventsCsv,
  serializeRawPackets,
  serializeTimelineCsv,
} from './runDataExport';

function snapshot(savedAtUtc = '2026-08-03T10:01:00.000Z') {
  const firstPacket = framePacket(HISTOGRAM_OPCODE, new Uint8Array([1, 2]));
  const secondPacket = framePacket(HISTOGRAM_OPCODE, new Uint8Array([3, 4]));
  return {
    runId: 'run-001',
    startedAtUtc: '2026-08-03T10:00:00.000Z',
    savedAtUtc,
    sourceType: 'serial',
    configuration: { blockDurationMs: 2_000, decisionThresholdUgMl: 30 },
    calibration: { model: { type: 'linear', slope: 0.5, intercept: -2 } },
    frames: [
      {
        frameIndex: 0,
        packet: firstPacket,
        packetByteLength: firstPacket.length,
        activeTimeMs: 2_000,
        wallTimeUtc: '2026-08-03T10:00:02.000Z',
        signalCounts: 101.25,
        predictedConcentrationUgMl: 48.625,
        status: 'in_range',
        blockIndex: 0,
      },
      {
        frameIndex: 1,
        packet: secondPacket,
        packetByteLength: secondPacket.length,
        activeTimeMs: 4_000,
        wallTimeUtc: '2026-08-03T10:00:20.000Z',
        signalCounts: 110,
        predictedConcentrationUgMl: Number.NaN,
        status: 'out_of_range',
        blockIndex: 1,
      },
    ],
    events: [
      {
        eventIndex: 0,
        type: 'run_started',
        activeTimeMs: 0,
        wallTimeUtc: '2026-08-03T10:00:00.000Z',
        data: { transport: 'serial' },
      },
      {
        eventIndex: 1,
        type: 'paused',
        activeTimeMs: 2_000,
        wallTimeUtc: '2026-08-03T10:00:02.000Z',
      },
      {
        eventIndex: 2,
        type: 'resumed',
        activeTimeMs: 2_000,
        wallTimeUtc: '2026-08-03T10:00:18.000Z',
      },
      {
        eventIndex: 3,
        type: 'block_completed',
        activeTimeMs: 4_000,
        wallTimeUtc: '2026-08-03T10:00:20.000Z',
        data: { blockIndex: 1, mean: 48.625 },
      },
      {
        eventIndex: 4,
        type: 'positive_latched',
        activeTimeMs: 4_000,
        wallTimeUtc: '2026-08-03T10:00:20.000Z',
        data: { thresholdUgMl: 30 },
      },
      {
        eventIndex: 5,
        type: 'save_requested',
        activeTimeMs: 4_000,
        wallTimeUtc: savedAtUtc,
      },
    ],
    finalState: { decision: 'positive', lowerBoundUgMl: 31.5 },
  };
}

describe('run data serialization', () => {
  it('writes one complete uppercase hex packet per raw-data line', () => {
    const run = snapshot();
    const text = serializeRawPackets(run.frames);

    expect(text).toBe(
      `${Array.from(run.frames[0].packet, (byte) => byte.toString(16).padStart(2, '0').toUpperCase()).join(' ')}\n`
      + `${Array.from(run.frames[1].packet, (byte) => byte.toString(16).padStart(2, '0').toUpperCase()).join(' ')}\n`,
    );
  });

  it('keeps one timeline row per packet and renders non-finite estimates as empty cells', () => {
    const csv = serializeTimelineCsv(snapshot().frames);
    const rows = csv.trimEnd().split('\n');

    expect(rows[0]).toBe(
      'frame_index,active_time_ms,wall_time_utc,signal_counts,predicted_concentration_ug_ml,status,block_index,packet_byte_length',
    );
    expect(rows).toHaveLength(3);
    expect(rows[1]).toBe('0,2000,2026-08-03T10:00:02.000Z,101.25,48.625,in_range,0,9');
    expect(rows[2]).toBe('1,4000,2026-08-03T10:00:20.000Z,110,,out_of_range,1,9');
  });

  it('serializes pause and decision events without creating paused frame rows', () => {
    const csv = serializeEventsCsv(snapshot().events);

    expect(csv).toContain('event_index,type,active_time_ms,wall_time_utc,data_json\n');
    expect(csv).toContain('1,paused,2000,2026-08-03T10:00:02.000Z,');
    expect(csv).toContain('2,resumed,2000,2026-08-03T10:00:18.000Z,');
    expect(csv).toContain('3,block_completed');
    expect(csv).toContain('4,positive_latched');
    expect(csv).toContain('5,save_requested');
  });
});

describe('buildRunArchive', () => {
  it('packages exactly four aligned, hashed files with run provenance', async () => {
    const archive = await buildRunArchive(snapshot());
    const files = unzipSync(archive.bytes);

    expect(archive.filename).toBe('spad_run_20260803T100100Z.zip');
    expect(Object.keys(files).sort()).toEqual([
      'events.csv',
      'metadata.json',
      'raw_packets.txt',
      'timeline.csv',
    ]);

    const rawText = strFromU8(files['raw_packets.txt']);
    const timelineText = strFromU8(files['timeline.csv']);
    const metadata = JSON.parse(strFromU8(files['metadata.json']));
    expect(rawText.trimEnd().split('\n')).toHaveLength(2);
    expect(timelineText.trimEnd().split('\n')).toHaveLength(3);
    expect(metadata).toMatchObject({
      schemaVersion: 1,
      runId: 'run-001',
      sourceType: 'serial',
      startedAtUtc: '2026-08-03T10:00:00.000Z',
      savedAtUtc: '2026-08-03T10:01:00.000Z',
      durations: { activeMs: 4_000, wallMs: 60_000 },
      counts: { frames: 2, events: 6 },
      configuration: { blockDurationMs: 2_000, decisionThresholdUgMl: 30 },
      calibration: { model: { type: 'linear', slope: 0.5, intercept: -2 } },
      finalState: { decision: 'positive', lowerBoundUgMl: 31.5 },
    });
    expect(Object.keys(metadata.files).sort()).toEqual([
      'events.csv',
      'raw_packets.txt',
      'timeline.csv',
    ]);
    Object.values(metadata.files).forEach((file) => {
      expect(file.sha256).toMatch(/^[0-9a-f]{64}$/);
      expect(file.byteLength).toBeGreaterThan(0);
    });
  });

  it('keeps raw and timeline evidence identical across repeated saves', async () => {
    const first = unzipSync((await buildRunArchive(snapshot())).bytes);
    const second = unzipSync((await buildRunArchive(
      snapshot('2026-08-03T10:02:00.000Z'),
    )).bytes);

    expect(first['raw_packets.txt']).toEqual(second['raw_packets.txt']);
    expect(first['timeline.csv']).toEqual(second['timeline.csv']);
    expect(strFromU8(first['metadata.json'])).not.toBe(strFromU8(second['metadata.json']));
  });

  it('downloads the archive and always revokes its object URL', () => {
    const createObjectURL = vi.fn(() => 'blob:spad-run');
    const revokeObjectURL = vi.fn();
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    vi.stubGlobal('URL', { createObjectURL, revokeObjectURL });

    downloadRunArchive({
      filename: 'spad_run_20260803T100100Z.zip',
      bytes: new Uint8Array([1, 2, 3]),
    });

    expect(createObjectURL).toHaveBeenCalledOnce();
    expect(click).toHaveBeenCalledOnce();
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:spad-run');
    vi.unstubAllGlobals();
    click.mockRestore();
  });
});
