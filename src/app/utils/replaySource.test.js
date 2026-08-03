import { afterEach, expect, it, vi } from 'vitest';
import { replayEnabled, startPositiveReplay } from './replaySource';

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

it('is enabled only for the explicit positive replay query', () => {
  expect(replayEnabled('?replay=positive')).toBe(true);
  expect(replayEnabled('?replay=negative')).toBe(false);
  expect(replayEnabled('')).toBe(false);
});

it('emits the complete deterministic packet sequence and can be stopped', () => {
  vi.useFakeTimers();
  const onFrame = vi.fn();
  const onComplete = vi.fn();
  const stop = startPositiveReplay(onFrame, onComplete);
  vi.advanceTimersByTime(48_000);
  expect(onFrame).toHaveBeenCalledTimes(24);
  expect(onFrame.mock.calls[0][0]).toEqual({
    packet: expect.any(Uint8Array),
    payload: expect.any(Uint8Array),
  });
  expect(onFrame.mock.calls[0][0].packet.slice(6, -1))
    .toEqual(onFrame.mock.calls[0][0].payload);
  expect(onComplete).toHaveBeenCalledOnce();
  stop();
  vi.advanceTimersByTime(10_000);
  expect(onFrame).toHaveBeenCalledTimes(24);
});
