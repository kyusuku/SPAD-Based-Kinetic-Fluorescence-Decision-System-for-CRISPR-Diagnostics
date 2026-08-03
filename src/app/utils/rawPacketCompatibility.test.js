import { describe, expect, it } from 'vitest';
import { serializeRawPackets } from './runDataExport';
import { framePacket, HISTOGRAM_OPCODE } from './serialPacketDecoder';

function bytesFromLegacyLine(line) {
  expect(line).toMatch(/^[0-9A-F]{2}(?: [0-9A-F]{2})*$/);
  return new Uint8Array(line.split(' ').map((token) => Number.parseInt(token, 16)));
}

describe('raw packet TXT compatibility', () => {
  it('round-trips complete checksum-bearing packets using the legacy line format', () => {
    const packets = [
      framePacket(HISTOGRAM_OPCODE, new Uint8Array([0x00, 0xab, 0xff])),
      framePacket(HISTOGRAM_OPCODE, new Uint8Array([0x12, 0x34])),
    ];
    const text = serializeRawPackets(packets.map((packet) => ({ packet })));
    const lines = text.trimEnd().split('\n');

    expect(lines).toHaveLength(packets.length);
    lines.forEach((line, index) => {
      const decoded = bytesFromLegacyLine(line);
      const declaredPayloadLength = decoded[4] | (decoded[5] << 8);
      const checksum = decoded
        .subarray(0, -1)
        .reduce((sum, value) => (sum + value) & 0xff, 0);

      expect(decoded).toEqual(packets[index]);
      expect(decoded.length).toBe(6 + declaredPayloadLength + 1);
      expect(decoded.at(-1)).toBe(checksum);
    });
  });
});
