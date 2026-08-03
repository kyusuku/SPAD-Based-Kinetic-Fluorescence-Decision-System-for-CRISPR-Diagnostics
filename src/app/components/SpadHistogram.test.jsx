import React, { createRef } from 'react';
import { act, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Plotly from 'plotly.js-dist-min';
import { payloadForConcentration } from '../../test/spadFixtures';
import SpadHistogram from './SpadHistogram';

vi.mock('plotly.js-dist-min', () => ({
  default: {
    newPlot: vi.fn().mockResolvedValue(undefined),
    relayout: vi.fn().mockResolvedValue(undefined),
    update: vi.fn().mockResolvedValue(undefined),
    purge: vi.fn(),
  },
}));

function framed(payload, opCode = 0x4005) {
  const frame = new Uint8Array(7 + payload.byteLength);
  frame[0] = 0x7e;
  frame[1] = 0xe7;
  frame[2] = opCode & 0xff;
  frame[3] = opCode >>> 8;
  frame[4] = payload.byteLength & 0xff;
  frame[5] = payload.byteLength >>> 8;
  frame.set(payload, 6);
  frame[frame.length - 1] = frame
    .subarray(0, frame.length - 1)
    .reduce((sum, value) => (sum + value) & 0xff, 0);
  return frame;
}

function fakePortForFrames(chunks, clock) {
  let readable = true;
  const reader = {
    read: vi.fn(async () => {
      if (chunks.length === 0) {
        readable = false;
        return { value: undefined, done: true };
      }
      clock.now += 2_000;
      return { value: chunks.shift(), done: false };
    }),
    releaseLock: vi.fn(),
    cancel: vi.fn().mockResolvedValue(undefined),
  };
  const port = {
    open: vi.fn().mockResolvedValue(undefined),
    close: vi.fn().mockResolvedValue(undefined),
  };
  Object.defineProperty(port, 'readable', {
    get: () => (readable ? { getReader: () => reader } : null),
  });
  return port;
}

function controlledPort() {
  let pendingRead = null;
  const reader = {
    read: vi.fn(() => new Promise((resolve) => {
      pendingRead = resolve;
    })),
    releaseLock: vi.fn(),
    cancel: vi.fn().mockResolvedValue(undefined),
  };
  const port = {
    open: vi.fn().mockResolvedValue(undefined),
    close: vi.fn().mockResolvedValue(undefined),
    readable: { getReader: () => reader },
  };
  return {
    port,
    async push(chunk) {
      await waitFor(() => expect(pendingRead).not.toBeNull());
      const resolve = pendingRead;
      pendingRead = null;
      resolve({ value: chunk, done: false });
    },
  };
}

describe('SpadHistogram run integration', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    Plotly.newPlot.mockResolvedValue(undefined);
    Plotly.relayout.mockResolvedValue(undefined);
    Plotly.update.mockResolvedValue(undefined);
  });

  it('stays live and emits higher records after positivity', async () => {
    const clock = { now: 0 };
    vi.spyOn(performance, 'now').mockImplementation(() => clock.now);
    const concentrations = [
      49, 50, 51, 50, 49, 51, 50, 49, 51, 50,
      ...Array(14).fill(70),
    ];
    const port = fakePortForFrames(
      concentrations.map((concentration) => framed(payloadForConcentration(concentration))),
      clock,
    );
    Object.defineProperty(navigator, 'serial', {
      configurable: true,
      value: { requestPort: vi.fn().mockResolvedValue(port) },
    });
    const onDetectionUpdate = vi.fn();
    const onConcentrationPoint = vi.fn();
    const onTransportChange = vi.fn();
    const ref = createRef();
    render(
      <SpadHistogram
        ref={ref}
        onDetectionUpdate={onDetectionUpdate}
        onConcentrationPoint={onConcentrationPoint}
        onTransportChange={onTransportChange}
        onActiveTimeChange={vi.fn()}
      />,
    );

    await act(async () => ref.current.startConnection());
    await waitFor(() => {
      expect(onDetectionUpdate.mock.calls.some(([event]) => event.positiveJustLatched)).toBe(true);
    });

    const positiveCall = onDetectionUpdate.mock.calls
      .map(([event]) => event)
      .find((event) => event.positiveJustLatched);
    const laterRecords = onDetectionUpdate.mock.calls
      .map(([event]) => event)
      .filter((event) => event.lowerBoundUpdate)
      .filter((event) => event.block.timeMs > positiveCall.block.timeMs);
    expect(onTransportChange).toHaveBeenNthCalledWith(1, 'connecting');
    expect(onTransportChange).toHaveBeenCalledWith('live');
    expect(onConcentrationPoint).toHaveBeenCalledTimes(concentrations.length);
    expect(onConcentrationPoint).toHaveBeenLastCalledWith(expect.objectContaining({
      time: expect.any(Number),
      concentration: expect.any(Number),
    }));
    expect(laterRecords.at(-1).lowerBoundUpdate.concentration)
      .toBeGreaterThan(positiveCall.lowerBoundUpdate.concentration);
    expect(laterRecords.at(-1).timeToPositiveMs).toBe(positiveCall.timeToPositiveMs);
  });

  it('separates malformed packets from out-of-range predictions', async () => {
    const clock = { now: 0 };
    vi.spyOn(performance, 'now').mockImplementation(() => clock.now);
    const malformed = framed(payloadForConcentration(50));
    malformed[malformed.length - 1] ^= 0xff;
    const controlPacket = framed(new Uint8Array([1, 2, 3]), 0x1001);
    const port = fakePortForFrames([
      malformed,
      controlPacket,
      framed(payloadForConcentration(295)),
    ], clock);
    Object.defineProperty(navigator, 'serial', {
      configurable: true,
      value: { requestPort: vi.fn().mockResolvedValue(port) },
    });
    const ref = createRef();
    render(
      <SpadHistogram
        ref={ref}
        onDetectionUpdate={vi.fn()}
        onTransportChange={vi.fn()}
        onActiveTimeChange={vi.fn()}
      />,
    );

    await act(async () => ref.current.startConnection());
    await waitFor(() => {
      expect(screen.getByText('Malformed packets: 1')).toBeInTheDocument();
      expect(screen.getByText('Out-of-range predictions: 1')).toBeInTheDocument();
    });
  });

  it('reports an error when the port request fails', async () => {
    Object.defineProperty(navigator, 'serial', {
      configurable: true,
      value: { requestPort: vi.fn().mockRejectedValue(new Error('denied')) },
    });
    const onTransportChange = vi.fn();
    const ref = createRef();
    render(
      <SpadHistogram
        ref={ref}
        onDetectionUpdate={vi.fn()}
        onTransportChange={onTransportChange}
        onActiveTimeChange={vi.fn()}
      />,
    );
    await act(async () => ref.current.startConnection());
    expect(onTransportChange).toHaveBeenLastCalledWith('error');
  });

  it('records exact packets only while active and exports repeatable snapshots', async () => {
    const clock = { now: 0 };
    vi.spyOn(performance, 'now').mockImplementation(() => clock.now);
    const source = controlledPort();
    Object.defineProperty(navigator, 'serial', {
      configurable: true,
      value: { requestPort: vi.fn().mockResolvedValue(source.port) },
    });
    const buildArchive = vi.fn(async () => ({
      filename: 'spad_run_20260803T100014Z.zip',
      bytes: new Uint8Array([1, 2, 3]),
    }));
    const downloadArchive = vi.fn();
    const onConcentrationPoint = vi.fn();
    const onRecordingChange = vi.fn();
    const onTransportChange = vi.fn();
    const onSaveCompleted = vi.fn();
    const ref = createRef();
    const first = framed(payloadForConcentration(20));
    const paused = framed(payloadForConcentration(30));
    const resumed = framed(payloadForConcentration(40));
    render(
      <SpadHistogram
        ref={ref}
        onDetectionUpdate={vi.fn()}
        onConcentrationPoint={onConcentrationPoint}
        onTransportChange={onTransportChange}
        onActiveTimeChange={vi.fn()}
        onRecordingChange={onRecordingChange}
        onSaveCompleted={onSaveCompleted}
        buildArchive={buildArchive}
        downloadArchive={downloadArchive}
        nowUtc={() => new Date(Date.UTC(2026, 7, 3, 10, 0, 0) + clock.now).toISOString()}
      />,
    );

    await act(async () => ref.current.startConnection());
    clock.now = 2_000;
    await act(async () => source.push(first));
    await waitFor(() => expect(ref.current.getRecordedFrameCount()).toBe(1));

    act(() => ref.current.togglePause(true));
    clock.now = 12_000;
    await act(async () => source.push(paused));
    expect(ref.current.getRecordedFrameCount()).toBe(1);

    act(() => ref.current.togglePause(false));
    clock.now = 14_000;
    await act(async () => source.push(resumed));
    await waitFor(() => expect(ref.current.getRecordedFrameCount()).toBe(2));

    await act(async () => ref.current.saveData());

    expect(onConcentrationPoint).toHaveBeenCalledTimes(2);
    expect(onTransportChange).toHaveBeenLastCalledWith('paused');
    expect(downloadArchive).toHaveBeenCalledOnce();
    expect(onSaveCompleted).toHaveBeenCalledWith(expect.objectContaining({
      filename: 'spad_run_20260803T100014Z.zip',
      frameCount: 2,
    }));
    expect(ref.current.hasUnsavedData()).toBe(false);
    const firstSnapshot = buildArchive.mock.calls[0][0];
    expect(firstSnapshot.frames.map(({ packet }) => packet)).toEqual([first, resumed]);
    expect(firstSnapshot.frames.map(({ activeTimeMs }) => activeTimeMs)).toEqual([2_000, 4_000]);
    expect(firstSnapshot.events.map(({ type }) => type)).toEqual(expect.arrayContaining([
      'run_started',
      'paused',
      'resumed',
      'save_requested',
    ]));

    await act(async () => ref.current.saveData());
    expect(buildArchive).toHaveBeenCalledTimes(2);
    expect(buildArchive.mock.calls[1][0].frames.map(({ packet }) => packet)).toEqual([first, resumed]);
    expect(ref.current.getRecordedFrameCount()).toBe(2);

    await act(async () => ref.current.resetData());
    expect(ref.current.getRecordedFrameCount()).toBe(0);
    expect(onRecordingChange).toHaveBeenLastCalledWith({ frameCount: 0, hasUnsavedData: false });
  });

  it('keeps raw evidence unsaved and paused when archive creation fails', async () => {
    const clock = { now: 0 };
    vi.spyOn(performance, 'now').mockImplementation(() => clock.now);
    const source = controlledPort();
    Object.defineProperty(navigator, 'serial', {
      configurable: true,
      value: { requestPort: vi.fn().mockResolvedValue(source.port) },
    });
    const exportError = new Error('archive failed');
    const onSaveError = vi.fn();
    const onTransportChange = vi.fn();
    const ref = createRef();
    render(
      <SpadHistogram
        ref={ref}
        onDetectionUpdate={vi.fn()}
        onTransportChange={onTransportChange}
        onActiveTimeChange={vi.fn()}
        buildArchive={vi.fn().mockRejectedValue(exportError)}
        downloadArchive={vi.fn()}
        onSaveError={onSaveError}
      />,
    );

    await act(async () => ref.current.startConnection());
    clock.now = 2_000;
    await act(async () => source.push(framed(payloadForConcentration(20))));
    await waitFor(() => expect(ref.current.getRecordedFrameCount()).toBe(1));

    await expect(act(async () => ref.current.saveData())).rejects.toThrow('archive failed');

    expect(onTransportChange).toHaveBeenLastCalledWith('paused');
    expect(onSaveError).toHaveBeenCalledWith(exportError);
    expect(ref.current.hasUnsavedData()).toBe(true);
    expect(ref.current.getRecordedFrameCount()).toBe(1);
  });
});
