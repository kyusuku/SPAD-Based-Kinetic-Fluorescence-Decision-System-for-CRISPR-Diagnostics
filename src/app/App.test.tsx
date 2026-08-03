import React from 'react';
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import App, { getBlockMeanYAxis } from './App';

const histogram = vi.hoisted(() => ({
  props: null as any,
  startConnection: vi.fn(),
  togglePause: vi.fn(),
  saveData: vi.fn(),
  hasUnsavedData: vi.fn(() => false),
  getRecordedFrameCount: vi.fn(() => 0),
  resetData: vi.fn().mockResolvedValue(undefined),
}));
const concentrationChart = vi.hoisted(() => ({ props: null as any }));

vi.mock('./components/SpadHistogram', async () => {
  const ReactModule = await import('react');
  return {
    default: ReactModule.forwardRef((props: any, ref) => {
      histogram.props = props;
      ReactModule.useImperativeHandle(ref, () => ({
        startConnection: histogram.startConnection,
        togglePause: histogram.togglePause,
        saveData: histogram.saveData,
        hasUnsavedData: histogram.hasUnsavedData,
        getRecordedFrameCount: histogram.getRecordedFrameCount,
        resetData: histogram.resetData,
      }));
      return <div data-testid="histogram" />;
    }),
  };
});

vi.mock('./components/ConcentrationTimeChart', () => ({
  default: (props: any) => {
    concentrationChart.props = props;
    return <div data-testid="concentration-chart" />;
  },
}));

vi.mock('recharts', async () => {
  const ReactModule = await import('react');
  const Container = ({ children }: { children?: React.ReactNode }) => (
    <div>{children}</div>
  );
  const Empty = () => null;
  return {
    CartesianGrid: Empty,
    Line: Empty,
    LineChart: Container,
    ResponsiveContainer: Container,
    Tooltip: Empty,
    XAxis: Empty,
    YAxis: Empty,
  };
});

beforeEach(() => {
  vi.clearAllMocks();
  histogram.resetData.mockResolvedValue(undefined);
  histogram.saveData.mockResolvedValue({ filename: 'spad_run_20260803T100100Z.zip' });
  histogram.hasUnsavedData.mockReturnValue(false);
  histogram.getRecordedFrameCount.mockReturnValue(0);
  Object.defineProperty(navigator, 'serial', {
    configurable: true,
    value: {},
  });
});

it('expands the 30 s average axis only when an average exceeds 100', () => {
  expect(getBlockMeanYAxis([])).toEqual({
    domain: [0, 100],
    ticks: [0, 25, 50, 75, 100],
  });
  expect(getBlockMeanYAxis([{ time: 30, concentration: 100 }])).toEqual({
    domain: [0, 100],
    ticks: [0, 25, 50, 75, 100],
  });
  expect(getBlockMeanYAxis([{ time: 30, concentration: 100.01 }])).toEqual({
    domain: [0, 300],
    ticks: [0, 50, 100, 150, 200, 250, 300],
  });
});

it('starts negative and preserves TTP while later records update', async () => {
  const user = userEvent.setup();
  render(<App />);
  expect(screen.getByText('—')).toBeInTheDocument();
  await user.click(screen.getByRole('button', { name: 'RUN' }));
  expect(screen.getByText('NEGATIVE')).toBeInTheDocument();
  expect(histogram.startConnection).toHaveBeenCalledOnce();

  act(() => histogram.props.onDetectionUpdate({
    block: { timeMs: 20_000, concentration: 50, frameCount: 8 },
    blockCount: 10,
    lowerBoundUpdate: { time: 20, concentration: 31 },
    intervalUpdate: { time: 20, lowerBound: 31, midpoint: 32, upperBound: 33 },
    positiveJustLatched: true,
    isPositive: true,
    timeToPositiveMs: 20_000,
  }));
  expect(screen.getByText('POSITIVE')).toBeInTheDocument();
  expect(screen.getByText('Time to positive: 00:20')).toBeInTheDocument();

  act(() => histogram.props.onDetectionUpdate({
    block: { timeMs: 30_000, concentration: 60, frameCount: 8 },
    blockCount: 15,
    lowerBoundUpdate: { time: 30, concentration: 35 },
    intervalUpdate: { time: 30, lowerBound: 35, midpoint: 36, upperBound: 37 },
    positiveJustLatched: false,
    isPositive: true,
    timeToPositiveMs: 20_000,
  }));
  expect(screen.getByText('35.00')).toBeInTheDocument();
  expect(screen.getByText('36.00')).toBeInTheDocument();
  expect(screen.getByText('37.00')).toBeInTheDocument();
  expect(screen.getByText('Time to positive: 00:20')).toBeInTheDocument();

  act(() => histogram.props.onConcentrationPoint({ time: 1.5, concentration: 42.25 }));
  expect(concentrationChart.props.concentrationData).toEqual([
    { time: 1.5, concentration: 42.25 },
  ]);
});

it('disables RUN when Web Serial is unavailable', () => {
  Object.defineProperty(navigator, 'serial', {
    configurable: true,
    value: undefined,
  });
  render(<App />);
  expect(screen.getByRole('button', { name: 'RUN' })).toBeDisabled();
  expect(screen.getByText(/Web Serial requires Chrome or Edge/i)).toBeInTheDocument();
});

it('enables Save Data after the first frame and reports the downloaded archive', async () => {
  const user = userEvent.setup();
  render(<App />);
  const saveButton = screen.getByRole('button', { name: 'Save Data' });
  expect(saveButton).toBeDisabled();

  await user.click(screen.getByRole('button', { name: 'RUN' }));
  act(() => histogram.props.onRecordingChange({
    frameCount: 2,
    hasUnsavedData: true,
  }));
  expect(saveButton).toBeEnabled();

  await user.click(saveButton);

  expect(histogram.saveData).toHaveBeenCalledOnce();
  expect(screen.getByText(
    'Saved 2 raw frames to spad_run_20260803T100100Z.zip. Acquisition paused.',
  )).toBeInTheDocument();
});

it('disables run controls while a Save Data request is being packaged', async () => {
  let resolveSave: (value: { filename: string }) => void = () => {};
  histogram.saveData.mockReturnValue(new Promise((resolve) => {
    resolveSave = resolve;
  }));
  const user = userEvent.setup();
  render(<App />);
  await user.click(screen.getByRole('button', { name: 'RUN' }));
  act(() => histogram.props.onTransportChange('live'));
  act(() => histogram.props.onRecordingChange({ frameCount: 1, hasUnsavedData: true }));

  await user.click(screen.getByRole('button', { name: 'Save Data' }));

  expect(screen.getByRole('button', { name: 'Save Data' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Pause' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Reset' })).toBeDisabled();

  await act(async () => resolveSave({ filename: 'spad_run_20260803T100100Z.zip' }));
  expect(screen.getByText(/Saved 1 raw frame/)).toBeInTheDocument();
});

it('reports save failures without clearing the unsaved run', async () => {
  histogram.saveData.mockRejectedValue(new Error('archive failed'));
  const user = userEvent.setup();
  render(<App />);
  await user.click(screen.getByRole('button', { name: 'RUN' }));
  act(() => histogram.props.onRecordingChange({ frameCount: 1, hasUnsavedData: true }));

  await user.click(screen.getByRole('button', { name: 'Save Data' }));

  expect(screen.getByRole('alert')).toHaveTextContent('Could not save data: archive failed');
  expect(screen.getByRole('button', { name: 'Save Data' })).toBeEnabled();
});

it('requires confirmation before Reset discards unsaved raw frames', async () => {
  histogram.hasUnsavedData.mockReturnValue(true);
  const confirm = vi.spyOn(window, 'confirm');
  confirm.mockReturnValueOnce(false).mockReturnValueOnce(true);
  const user = userEvent.setup();
  render(<App />);
  await user.click(screen.getByRole('button', { name: 'RUN' }));
  act(() => histogram.props.onRecordingChange({ frameCount: 1, hasUnsavedData: true }));

  await user.click(screen.getByRole('button', { name: 'Reset' }));
  expect(histogram.resetData).not.toHaveBeenCalled();
  expect(screen.getByRole('button', { name: 'Save Data' })).toBeEnabled();

  await user.click(screen.getByRole('button', { name: 'Reset' }));
  expect(confirm).toHaveBeenCalledTimes(2);
  expect(histogram.resetData).toHaveBeenCalledOnce();
  expect(screen.getByRole('button', { name: 'Save Data' })).toBeDisabled();
});
