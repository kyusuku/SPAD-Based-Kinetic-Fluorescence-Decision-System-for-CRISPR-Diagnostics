export const HISTOGRAM_OPCODE = 0x4005;

const HEADER_FIRST_BYTE = 0x7e;
const HEADER_SECOND_BYTE = 0xe7;
const MAX_PAYLOAD_BYTES = 32 * 1024;

function joinBytes(left, right) {
  const joined = new Uint8Array(left.length + right.length);
  joined.set(left);
  joined.set(right, left.length);
  return joined;
}

function checksumFor(bytes) {
  return bytes.reduce((sum, value) => (sum + value) & 0xff, 0);
}

export function framePacket(opcode, payload) {
  const payloadBytes = new Uint8Array(payload);
  if (payloadBytes.length > MAX_PAYLOAD_BYTES) {
    throw new RangeError(`SPAD payload exceeds ${MAX_PAYLOAD_BYTES} bytes`);
  }

  const packet = new Uint8Array(7 + payloadBytes.length);
  packet.set([
    HEADER_FIRST_BYTE,
    HEADER_SECOND_BYTE,
    opcode & 0xff,
    (opcode >>> 8) & 0xff,
    payloadBytes.length & 0xff,
    (payloadBytes.length >>> 8) & 0xff,
  ]);
  packet.set(payloadBytes, 6);
  packet[packet.length - 1] = checksumFor(packet.subarray(0, -1));
  return packet;
}

export function consumeSerialBytes(previousBuffer, chunk) {
  let buffer = joinBytes(previousBuffer, chunk);
  const histogramFrames = [];
  let malformedPacketCount = 0;

  while (buffer.length >= 2) {
    if (buffer[0] !== HEADER_FIRST_BYTE || buffer[1] !== HEADER_SECOND_BYTE) {
      buffer = buffer.slice(1);
      continue;
    }
    if (buffer.length < 6) break;

    const opcode = buffer[2] | (buffer[3] << 8);
    const payloadLength = buffer[4] | (buffer[5] << 8);
    if (payloadLength > MAX_PAYLOAD_BYTES) {
      malformedPacketCount += 1;
      buffer = buffer.slice(1);
      continue;
    }

    const packetLength = 7 + payloadLength;
    if (buffer.length < packetLength) break;

    const packet = buffer.slice(0, packetLength);
    buffer = buffer.slice(packetLength);
    const expectedChecksum = checksumFor(packet.subarray(0, -1));
    if (packet[packet.length - 1] !== expectedChecksum) {
      malformedPacketCount += 1;
      continue;
    }

    if (opcode === HISTOGRAM_OPCODE) {
      histogramFrames.push({
        packet,
        payload: packet.slice(6, 6 + payloadLength),
      });
    }
  }

  return {
    buffer,
    histogramFrames,
    histogramPayloads: histogramFrames.map(({ payload }) => payload),
    malformedPacketCount,
    malformedPackets: malformedPacketCount,
  };
}
