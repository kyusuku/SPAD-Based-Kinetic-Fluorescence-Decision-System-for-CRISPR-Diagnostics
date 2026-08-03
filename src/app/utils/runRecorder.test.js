import { describe, expect, it } from 'vitest';
import {
  appendRunEvent,
  appendRunFrame,
  createRunRecording,
  hasUnsavedFrames,
  markRunSaved,
  snapshotRunRecording,
} from './runRecorder';

function newRecording() {
  return createRunRecording({
    runId: 'run-001',
    startedAtUtc: '2026-08-03T10:00:00.000Z',
    configuration: { blockDurationMs: 2_000 },
    calibration: { model: { slope: 0.5 } },
    sourceType: 'serial',
  });
}

describe('runRecorder', () => {
  it('copies complete packet bytes and assigns aligned frame indices', () => {
    const recording = newRecording();
    const firstPacket = new Uint8Array([0x7e, 0xe7, 1, 2, 3]);

    const first = appendRunFrame(recording, {
      packet: firstPacket,
      activeTimeMs: 2_000,
      wallTimeUtc: '2026-08-03T10:00:02.000Z',
      signalCounts: 123.5,
      predictedConcentrationUgMl: 40.25,
      status: 'in_range',
      blockIndex: 0,
    });
    const second = appendRunFrame(recording, {
      packet: new Uint8Array([0x7e, 0xe7, 4]),
      activeTimeMs: 4_000,
      wallTimeUtc: '2026-08-03T10:00:04.000Z',
      signalCounts: 130,
      predictedConcentrationUgMl: null,
      status: 'out_of_range',
      blockIndex: 1,
    });
    firstPacket[0] = 0;

    expect(first).toMatchObject({
      frameIndex: 0,
      activeTimeMs: 2_000,
      packetByteLength: 5,
      signalCounts: 123.5,
      predictedConcentrationUgMl: 40.25,
      status: 'in_range',
      blockIndex: 0,
    });
    expect(first.packet[0]).toBe(0x7e);
    expect(second).toMatchObject({
      frameIndex: 1,
      packetByteLength: 3,
      predictedConcentrationUgMl: null,
      status: 'out_of_range',
    });
    expect(recording.frames).toHaveLength(2);
    expect(hasUnsavedFrames(recording)).toBe(true);
  });

  it('assigns monotonic event indices without changing active timing', () => {
    const recording = newRecording();

    const paused = appendRunEvent(recording, {
      type: 'paused',
      activeTimeMs: 5_000,
      wallTimeUtc: '2026-08-03T10:00:05.000Z',
      data: { reason: 'sample_change' },
    });
    const resumed = appendRunEvent(recording, {
      type: 'resumed',
      activeTimeMs: 5_000,
      wallTimeUtc: '2026-08-03T10:00:20.000Z',
    });

    expect(paused).toMatchObject({ eventIndex: 0, type: 'paused', activeTimeMs: 5_000 });
    expect(resumed).toMatchObject({ eventIndex: 1, type: 'resumed', activeTimeMs: 5_000 });
    expect(recording.events).toHaveLength(2);
  });

  it('snapshots mutable evidence independently from the live recording', () => {
    const recording = newRecording();
    appendRunFrame(recording, {
      packet: new Uint8Array([1, 2, 3]),
      activeTimeMs: 1_000,
      wallTimeUtc: '2026-08-03T10:00:01.000Z',
      signalCounts: 10,
      predictedConcentrationUgMl: 20,
      status: 'in_range',
      blockIndex: 0,
    });
    appendRunEvent(recording, {
      type: 'run_started',
      activeTimeMs: 0,
      wallTimeUtc: recording.startedAtUtc,
      data: { transport: 'serial' },
    });

    const snapshot = snapshotRunRecording(recording, '2026-08-03T10:01:00.000Z');
    snapshot.frames[0].packet[0] = 99;
    snapshot.configuration.blockDurationMs = 9_999;
    snapshot.events[0].data.transport = 'changed';

    expect(snapshot.savedAtUtc).toBe('2026-08-03T10:01:00.000Z');
    expect(recording.frames[0].packet[0]).toBe(1);
    expect(recording.configuration.blockDurationMs).toBe(2_000);
    expect(recording.events[0].data.transport).toBe('serial');
  });

  it('tracks saved frames while allowing repeated snapshots and later appends', () => {
    const recording = newRecording();
    appendRunFrame(recording, {
      packet: new Uint8Array([1]),
      activeTimeMs: 1,
      wallTimeUtc: '2026-08-03T10:00:00.001Z',
    });

    markRunSaved(recording, '2026-08-03T10:00:10.000Z');

    expect(recording.savedFrameCount).toBe(1);
    expect(recording.lastSavedAtUtc).toBe('2026-08-03T10:00:10.000Z');
    expect(hasUnsavedFrames(recording)).toBe(false);
    expect(snapshotRunRecording(recording, '2026-08-03T10:00:11.000Z').frames).toHaveLength(1);

    appendRunFrame(recording, {
      packet: new Uint8Array([2]),
      activeTimeMs: 2,
      wallTimeUtc: '2026-08-03T10:00:00.002Z',
    });

    expect(hasUnsavedFrames(recording)).toBe(true);
  });
});
