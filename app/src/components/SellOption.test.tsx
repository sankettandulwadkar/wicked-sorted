import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import * as client from '../api/client';
import type { Card } from '../api/types';
import { SellOption, sellSearches } from './SellOption';

const CARD = {
  item: 'winter coat',
  verdict: 'donate',
  sell: true,
  condition: 'worn',
  places: [],
} as unknown as Card;

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

test('nothing shows when selling makes no sense', () => {
  const { container } = render(<SellOption card={{ ...CARD, sell: false }} />);
  expect(container).toBeEmptyDOMElement();
});

test('the search links look up the item without its count', () => {
  const [ebay, facebook, craigslist] = sellSearches('winter coat (x2)');
  expect(ebay.url).toContain('_nkw=winter%20coat&LH_Sold=1');
  expect(facebook.url).toContain('query=winter%20coat');
  expect(craigslist.url).toContain('boston.craigslist.org');
});

test('the quiet link opens search links and writes a listing to copy', async () => {
  const countEvent = vi.spyOn(client, 'countEvent').mockResolvedValue();
  const writeListing = vi
    .spyOn(client, 'writeListing')
    .mockResolvedValue({ title: 'Winter coat', description: 'Warm [brand] coat.' });
  render(<SellOption card={CARD} />);
  await userEvent.click(screen.getByRole('button', { name: 'Want to sell it instead?' }));
  expect(screen.getByText(/We don't suggest one/)).toBeInTheDocument();
  const ebay = screen.getByRole('link', { name: 'eBay sold prices' });
  ebay.addEventListener('click', (event) => event.preventDefault());
  await userEvent.click(ebay);
  expect(countEvent).toHaveBeenCalledWith('action#sell_ebay');
  await userEvent.click(screen.getByRole('button', { name: 'Write a listing for me' }));
  expect(writeListing).toHaveBeenCalledWith('winter coat', 'worn', 'en');
  expect(screen.getByLabelText('Your listing')).toHaveValue(
    'Winter coat\n\nWarm [brand] coat.',
  );
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, 'clipboard', {
    value: { writeText },
    configurable: true,
  });
  await userEvent.click(screen.getByRole('button', { name: 'Copy listing' }));
  expect(writeText).toHaveBeenCalledWith('Winter coat\n\nWarm [brand] coat.');
  expect(await screen.findByRole('button', { name: 'Copied!' })).toBeInTheDocument();
});

test('a failed listing says so and lets you try again', async () => {
  vi.spyOn(client, 'writeListing').mockRejectedValue(
    new client.ApiError("We couldn't write a listing right now. Try again."),
  );
  render(<SellOption card={{ ...CARD, condition: null }} />);
  await userEvent.click(screen.getByRole('button', { name: 'Want to sell it instead?' }));
  await userEvent.click(screen.getByRole('button', { name: 'Write a listing for me' }));
  expect(screen.getByRole('alert')).toHaveTextContent("couldn't write a listing");
  expect(screen.getByRole('button', { name: 'Write a listing for me' })).toBeEnabled();
});

test('a network failure shows the general message', async () => {
  vi.spyOn(client, 'writeListing').mockRejectedValue(new Error('offline'));
  render(<SellOption card={CARD} />);
  await userEvent.click(screen.getByRole('button', { name: 'Want to sell it instead?' }));
  await userEvent.click(screen.getByRole('button', { name: 'Write a listing for me' }));
  expect(screen.getByRole('alert')).toBeInTheDocument();
});
