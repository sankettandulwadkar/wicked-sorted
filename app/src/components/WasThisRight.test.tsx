import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import * as client from '../api/client';
import type { Card } from '../api/types';
import { WasThisRight } from './WasThisRight';

const CARD = {
  item: 'winter coat',
  verdict: 'donate',
  rule_ids: ['ma.dropoff.textiles'],
  places: [{ name: 'Second Chances' }, { name: 'Sister Thrift' }],
} as unknown as Card;

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

test('a thumbs up counts and says thanks', async () => {
  const countEvent = vi.spyOn(client, 'countEvent').mockResolvedValue();
  render(<WasThisRight card={CARD} />);
  await userEvent.click(
    screen.getByRole('button', { name: 'Yes, winter coat was right' }),
  );
  expect(countEvent).toHaveBeenCalledWith('thumbs_up#donate');
  expect(screen.getByText('Thanks for letting us know!')).toBeInTheDocument();
});

test('a thumbs down opens a short report about the place', async () => {
  localStorage.setItem('wicked-sorted.town', 'Boston');
  const countEvent = vi.spyOn(client, 'countEvent').mockResolvedValue();
  const sendReport = vi.spyOn(client, 'sendReport').mockResolvedValue(true);
  render(<WasThisRight card={CARD} />);
  await userEvent.click(
    screen.getByRole('button', { name: 'No, winter coat was wrong' }),
  );
  expect(countEvent).toHaveBeenCalledWith('thumbs_down#donate');
  const send = screen.getByRole('button', { name: 'Send report' });
  expect(send).toBeDisabled();
  await userEvent.click(
    screen.getByRole('button', { name: 'A place is closed or wrong' }),
  );
  await userEvent.click(screen.getByRole('button', { name: 'Second Chances' }));
  await userEvent.type(screen.getByLabelText('Tell us more (optional)'), 'Bin is gone');
  await userEvent.click(send);
  expect(sendReport).toHaveBeenCalledWith({
    town: 'Boston',
    item: 'winter coat',
    verdict: 'donate',
    rule_ids: ['ma.dropoff.textiles'],
    place: 'Second Chances',
    reason: 'place_wrong',
    note: 'Bin is gone',
  });
  expect(await screen.findByText(/We'll check it/)).toBeInTheDocument();
});

test('a failed report can be tried again, or cancelled', async () => {
  vi.spyOn(client, 'countEvent').mockResolvedValue();
  vi.spyOn(client, 'sendReport').mockResolvedValue(false);
  render(<WasThisRight card={CARD} />);
  await userEvent.click(
    screen.getByRole('button', { name: 'No, winter coat was wrong' }),
  );
  await userEvent.click(screen.getByRole('button', { name: 'Something else' }));
  await userEvent.click(screen.getByRole('button', { name: 'Send report' }));
  expect(await screen.findByRole('alert')).toHaveTextContent(/couldn't send/);
  await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
  expect(
    screen.getByRole('button', { name: 'Yes, winter coat was right' }),
  ).toBeVisible();
});
