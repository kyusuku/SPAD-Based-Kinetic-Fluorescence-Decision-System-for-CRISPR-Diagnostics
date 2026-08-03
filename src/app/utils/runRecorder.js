function cloneJson(value) {
  if (value === undefined) return undefined;
  return JSON.parse(JSON.stringify(value));
}

export function createRunRecording({
  runId,
  startedAtUtc,
  configuration,
  calibration,
  sourceType,
}) {
  return {
    runId,
    startedAtUtc,
    sourceType,
    configuration: cloneJson(configuration),
    calibration: cloneJson(calibration),
    frames: [],
    events: [],
    savedFrameCount: 0,
    lastSavedAtUtc: null,
    finalState: null,
  };
}

export function appendRunFrame(recording, frame) {
  const recordedFrame = {
    ...frame,
    frameIndex: recording.frames.length,
    packet: new Uint8Array(frame.packet),
    packetByteLength: frame.packet.length,
  };
  recording.frames.push(recordedFrame);
  return recordedFrame;
}

export function appendRunEvent(recording, event) {
  const recordedEvent = {
    ...event,
    eventIndex: recording.events.length,
    data: cloneJson(event.data),
  };
  recording.events.push(recordedEvent);
  return recordedEvent;
}

export function hasUnsavedFrames(recording) {
  return recording.frames.length > recording.savedFrameCount;
}

export function markRunSaved(recording, savedAtUtc) {
  recording.savedFrameCount = recording.frames.length;
  recording.lastSavedAtUtc = savedAtUtc;
}

export function snapshotRunRecording(recording, savedAtUtc) {
  return {
    runId: recording.runId,
    startedAtUtc: recording.startedAtUtc,
    savedAtUtc,
    sourceType: recording.sourceType,
    configuration: cloneJson(recording.configuration),
    calibration: cloneJson(recording.calibration),
    frames: recording.frames.map((frame) => ({
      ...frame,
      packet: new Uint8Array(frame.packet),
    })),
    events: recording.events.map((event) => ({
      ...event,
      data: cloneJson(event.data),
    })),
    savedFrameCount: recording.savedFrameCount,
    lastSavedAtUtc: recording.lastSavedAtUtc,
    finalState: cloneJson(recording.finalState),
  };
}
