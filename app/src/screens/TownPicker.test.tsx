import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import * as distance from '../lib/distance';
import { TownPicker } from './TownPicker';

afterEach(() => {
  vi.restoreAllMocks();
});

test('Use my location picks the town the phone is in', async () => {
  vi.spyOn(distance, 'locate').mockResolvedValue({ lat: 42.3967, lng: -71.1223 });
  const onPick = vi.fn();
  render(<TownPicker onPick={onPick} />);
  await userEvent.click(screen.getByRole('button', { name: 'Use my location' }));
  expect(onPick).toHaveBeenCalledWith('Somerville');
});

test('outside the pilot towns, it asks for the town', async () => {
  vi.spyOn(distance, 'locate').mockResolvedValue({ lat: 42.3318, lng: -71.1212 });
  const onPick = vi.fn();
  render(<TownPicker onPick={onPick} />);
  await userEvent.click(screen.getByRole('button', { name: 'Use my location' }));
  expect(onPick).not.toHaveBeenCalled();
  expect(await screen.findByRole('alert')).toHaveTextContent('outside our pilot towns');
});
