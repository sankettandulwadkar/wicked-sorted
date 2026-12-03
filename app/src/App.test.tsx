import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import * as client from './api/client';
import type { SortResponse } from './api/types';
import { App } from './App';
import * as photo from './lib/photo';

const RESULT: SortResponse = {
  town_covered: true,
  cards: [
    {
      item: 'jacket',
      verdict: 'donate',
      reason: 'It still has use, and local groups accept it.',
      next_step: 'Donate it to Second Chances.',
      rule_ids: ['ma.dropoff.textiles'],
      safety_tip: 'Keep it dry.',
      question: 'Does it still work?',
      sell: false,
      places: [
        {
          name: 'Second Chances',
          note: 'Bins, open 24/7.',
          website: 'https://x.org',
          address: '1 Main St, Somerville, MA',
          hours: 'Open 24/7',
          directions_url: 'https://www.google.com/maps/dir/?api=1&destination=1+Main+St',
        },
        {
          name: 'Bin Without Address',
          note: '',
          website: 'https://y.org',
          address: '',
          hours: '',
          directions_url: '',
        },
      ],
      last_updated: '2026-12-01',
      link: 'https://town.example',
    },
  ],
};

beforeEach(() => {
  localStorage.clear();
});
afterEach(() => {
  vi.restoreAllMocks();
});

test('picks a town, types an item, and shows the card', async () => {
  const sortTyped = vi.spyOn(client, 'sortTyped').mockResolvedValue(RESULT);
  render(<App />);
  await userEvent.click(screen.getByRole('button', { name: 'Somerville' }));
  await userEvent.type(screen.getByLabelText('Or type an item'), 'jacket');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(sortTyped).toHaveBeenCalledWith('Somerville', ['jacket']);
  expect(screen.getByRole('article', { name: 'jacket: Donate' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Second Chances' })).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Directions to Second Chances' }),
  ).toHaveAttribute(
    'href',
    'https://www.google.com/maps/dir/?api=1&destination=1+Main+St',
  );
  expect(screen.getByText('Open 24/7')).toBeInTheDocument();
  expect(
    screen.queryByRole('link', { name: 'Directions to Bin Without Address' }),
  ).toBeNull();
  expect(screen.getByText('Safety: Keep it dry.')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: '← Scan again' }));
  expect(screen.getByText('What are you getting rid of?')).toBeInTheDocument();
  expect(localStorage.getItem('wicked-sorted.town')).toBe('Somerville');
});

test('sends a shrunken photo', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  const small = new Blob(['s']);
  vi.spyOn(photo, 'shrinkPhoto').mockResolvedValue(small);
  const sortPhoto = vi
    .spyOn(client, 'sortPhoto')
    .mockResolvedValue({ town_covered: false, cards: [] });
  render(<App />);
  const file = new File(['img'], 'pile.jpg', { type: 'image/jpeg' });
  await userEvent.upload(screen.getByLabelText('Take or choose a photo'), file);
  expect(sortPhoto).toHaveBeenCalledWith('Somerville', small);
  expect(screen.getByText(/aren't covered yet/)).toBeInTheDocument();
  expect(screen.getByText(/didn't find any items/)).toBeInTheDocument();
});

test('shows the server message on failure', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(client, 'sortTyped').mockRejectedValue(
    new client.ApiError('Please retake it.'),
  );
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'x');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(screen.getByRole('alert')).toHaveTextContent('Please retake it.');
});

test('shows a generic message when the photo cannot be read', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(photo, 'shrinkPhoto').mockRejectedValue(new Error('bad'));
  render(<App />);
  const file = new File(['img'], 'pile.jpg', { type: 'image/jpeg' });
  await userEvent.upload(screen.getByLabelText('Take or choose a photo'), file);
  expect(screen.getByRole('alert')).toHaveTextContent("We couldn't read that photo.");
});

test('changes to a typed town', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  render(<App />);
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  await userEvent.type(screen.getByLabelText('Another Massachusetts town'), 'Worcester');
  await userEvent.click(screen.getByRole('button', { name: 'Use this town' }));
  expect(screen.getByText('Worcester')).toBeInTheDocument();
});

test('answering the question updates the card', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(client, 'sortTyped').mockResolvedValue(RESULT);
  const updated = {
    ...RESULT.cards[0],
    verdict: 'special_dropoff' as const,
    question: '',
  };
  const sortItems = vi
    .spyOn(client, 'sortItems')
    .mockResolvedValueOnce({ town_covered: true, cards: [updated] })
    .mockRejectedValueOnce(new Error('offline'));
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'jacket');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  await userEvent.click(screen.getByRole('button', { name: 'No' }));
  expect(sortItems).toHaveBeenCalledWith('Somerville', [
    { name: 'jacket', condition: 'broken' },
  ]);
  expect(screen.getByRole('article', { name: 'jacket: Drop-off' })).toBeInTheDocument();
});

test('a failed answer keeps the card', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(client, 'sortTyped').mockResolvedValue(RESULT);
  vi.spyOn(client, 'sortItems').mockRejectedValue(new Error('offline'));
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'jacket');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  await userEvent.click(screen.getByRole('button', { name: 'Yes' }));
  expect(screen.getByRole('article', { name: 'jacket: Donate' })).toBeInTheDocument();
});
