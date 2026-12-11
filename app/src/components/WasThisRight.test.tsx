import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import * as client from '../api/client';
import type { Card } from '../api/types';
import { placeChoices, WasThisRight } from './WasThisRight';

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
    address: '',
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
  expect(screen.getByText('Was this right?')).toBeInTheDocument();
});

test('repeated place names get their street, and the address is sent', async () => {
  vi.spyOn(client, 'countEvent').mockResolvedValue();
  const sendReport = vi.spyOn(client, 'sendReport').mockResolvedValue(true);
  const bins = {
    ...CARD,
    places: [
      { name: 'Textile bin', address: '115 Harvard Ave, Allston, MA' },
      { name: 'Textile bin', address: '2-4 Fidelis Way, Brighton, MA' },
      { name: 'Textile bin', address: '115 Harvard Ave, Allston, MA' },
    ],
  } as unknown as Card;
  expect(placeChoices(bins).map((p) => p.label)).toEqual([
    'Textile bin, 115 Harvard Ave',
    'Textile bin, 2-4 Fidelis Way',
  ]);
  render(<WasThisRight card={bins} />);
  await userEvent.click(
    screen.getByRole('button', { name: 'No, winter coat was wrong' }),
  );
  await userEvent.click(
    screen.getByRole('button', { name: 'A place is closed or wrong' }),
  );
  await userEvent.click(
    screen.getByRole('button', { name: 'Textile bin, 2-4 Fidelis Way' }),
  );
  await userEvent.click(screen.getByRole('button', { name: 'Send report' }));
  expect(sendReport).toHaveBeenCalledWith(
    expect.objectContaining({
      place: 'Textile bin',
      address: '2-4 Fidelis Way, Brighton, MA',
    }),
  );
});

test('with one place, a place report is about that place', async () => {
  vi.spyOn(client, 'countEvent').mockResolvedValue();
  const sendReport = vi.spyOn(client, 'sendReport').mockResolvedValue(true);
  const one = {
    ...CARD,
    places: [{ name: 'Sister Thrift', address: '370 Pleasant St' }],
  } as unknown as Card;
  render(<WasThisRight card={one} />);
  await userEvent.click(
    screen.getByRole('button', { name: 'No, winter coat was wrong' }),
  );
  await userEvent.click(
    screen.getByRole('button', { name: 'A place is closed or wrong' }),
  );
  await userEvent.click(screen.getByRole('button', { name: 'Send report' }));
  expect(sendReport).toHaveBeenCalledWith(
    expect.objectContaining({ place: 'Sister Thrift', address: '370 Pleasant St' }),
  );
});
