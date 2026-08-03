import { describe, expect, it } from 'vitest';
import { frameForConcentration, payloadForConcentration } from './spadPayloadEncoder';

describe('frameForConcentration', () => {
  it('wraps the deterministic replay payload in a valid histogram packet', () => {
    const expectedPayload = payloadForConcentration(50);
    const frame = frameForConcentration(50);
    const declaredLength = frame.packet[4] | (frame.packet[5] << 8);
    const expectedChecksum = frame.packet
      .subarray(0, -1)
      .reduce((sum, value) => (sum + value) & 0xff, 0);

    expect(frame.payload).toEqual(expectedPayload);
    expect(Array.from(frame.packet.subarray(0, 4))).toEqual([0x7e, 0xe7, 0x05, 0x40]);
    expect(declaredLength).toBe(expectedPayload.length);
    expect(frame.packet.length).toBe(expectedPayload.length + 7);
    expect(frame.packet.slice(6, -1)).toEqual(expectedPayload);
    expect(frame.packet.at(-1)).toBe(expectedChecksum);
  });
});
