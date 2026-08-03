import { describe, expect, it } from 'vitest';
import { consumeSerialBytes } from './serialPacketDecoder';

function packet(opcode, payload) {
  const bytes = new Uint8Array(7 + payload.length);
  bytes.set([
    0x7e,
    0xe7,
    opcode & 0xff,
    opcode >> 8,
    payload.length & 0xff,
    payload.length >> 8,
  ]);
  bytes.set(payload, 6);
  bytes[bytes.length - 1] = bytes
    .subarray(0, -1)
    .reduce((sum, value) => (sum + value) & 0xff, 0);
  return bytes;
}

describe('consumeSerialBytes', () => {
  it('retains partial input and emits the complete original histogram packet', () => {
    const original = packet(0x4005, new Uint8Array([1, 2, 3]));
    const partial = consumeSerialBytes(new Uint8Array(), original.slice(0, 5));

    expect(partial.histogramFrames).toHaveLength(0);
    expect(partial.buffer).toEqual(original.slice(0, 5));

    const complete = consumeSerialBytes(partial.buffer, original.slice(5));

    expect(complete.histogramFrames).toHaveLength(1);
    expect(complete.histogramFrames[0].packet).toEqual(original);
    expect(complete.histogramFrames[0].payload).toEqual(new Uint8Array([1, 2, 3]));
    expect(complete.buffer).toHaveLength(0);
  });

  it('emits multiple complete packets after discarding leading noise', () => {
    const first = packet(0x4005, new Uint8Array([4]));
    const second = packet(0x4005, new Uint8Array([5, 6]));
    const input = new Uint8Array(2 + first.length + second.length);
    input.set([0x00, 0xff]);
    input.set(first, 2);
    input.set(second, 2 + first.length);

    const decoded = consumeSerialBytes(new Uint8Array(), input);

    expect(decoded.histogramFrames.map(({ packet: bytes }) => bytes)).toEqual([first, second]);
    expect(decoded.histogramFrames.map(({ payload }) => Array.from(payload))).toEqual([[4], [5, 6]]);
  });

  it('rejects checksum failures and continues with the next packet', () => {
    const malformed = packet(0x4005, new Uint8Array([7, 8]));
    malformed[malformed.length - 1] ^= 0xff;
    const valid = packet(0x4005, new Uint8Array([9]));
    const input = new Uint8Array(malformed.length + valid.length);
    input.set(malformed);
    input.set(valid, malformed.length);

    const decoded = consumeSerialBytes(new Uint8Array(), input);

    expect(decoded.malformedPacketCount).toBe(1);
    expect(decoded.histogramFrames).toHaveLength(1);
    expect(decoded.histogramFrames[0].packet).toEqual(valid);
  });

  it('consumes valid non-histogram packets without emitting them', () => {
    const control = packet(0x1001, new Uint8Array([4, 5]));
    const decoded = consumeSerialBytes(new Uint8Array(), control);

    expect(decoded.histogramFrames).toEqual([]);
    expect(decoded.malformedPacketCount).toBe(0);
    expect(decoded.buffer).toHaveLength(0);
  });

  it('rejects unreasonable payload lengths without retaining the declared frame', () => {
    const unreasonableHeader = new Uint8Array([0x7e, 0xe7, 0x05, 0x40, 0x01, 0x80]);
    const valid = packet(0x4005, new Uint8Array([10]));
    const input = new Uint8Array(unreasonableHeader.length + valid.length);
    input.set(unreasonableHeader);
    input.set(valid, unreasonableHeader.length);

    const decoded = consumeSerialBytes(new Uint8Array(), input);

    expect(decoded.malformedPacketCount).toBe(1);
    expect(decoded.histogramFrames).toHaveLength(1);
    expect(decoded.histogramFrames[0].packet).toEqual(valid);
    expect(decoded.buffer).toHaveLength(0);
  });
});
