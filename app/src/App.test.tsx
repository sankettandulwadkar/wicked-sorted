import { render, screen, within } from '@testing-library/react';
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
      question: 'Does the jacket still work?',
      sell: false,
      places: [
        {
          name: 'Second Chances',
          note: 'Bins, open 24/7.',
          website: 'https://x.org',
          address: '1 Main St, Somerville, MA',
          hours: 'Open 24/7',
          directions_url: 'https://www.google.com/maps/dir/?api=1&destination=1+Main+St',
          open_status: 'Open now · closes 3 p.m.',
          reported_closed: true,
          phone: '(617) 555-0100',
          lat: 42.39,
          lng: -71.1,
        },
        {
          name: 'Bin Without Address',
          note: '',
          website: 'https://y.org',
          address: '',
          hours: '',
          directions_url: '',
          action_label: 'Find a bin',
          action_url: 'https://y.org/bins',
          open_status: '',
          phone: '',
        },
      ],
      last_updated: '2026-12-01',
      link: 'https://town.example',
      suggestions: [],
      matched_as: '',
      match_confidence: 0,
      match_learned: false,
    },
  ],
  rules_town: 'Somerville',
  rules_link: 'https://town.example',
  rules_checked: '2026-12-01',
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
  // Screen readers land on the new screen's title.
  expect(screen.getByRole('heading', { level: 1, name: 'Your result' })).toHaveFocus();
  expect(screen.getByRole('link', { name: 'Second Chances' })).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Directions to Second Chances' }),
  ).toHaveAttribute(
    'href',
    'https://www.google.com/maps/dir/?api=1&destination=1+Main+St',
  );
  expect(screen.getByText('Open 24/7')).toBeInTheDocument();
  expect(screen.getByText('Open now · closes 3 p.m.')).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Call Second Chances, (617) 555-0100' }),
  ).toHaveAttribute('href', 'tel:6175550100');
  expect(
    screen.queryByRole('link', { name: 'Directions to Bin Without Address' }),
  ).toBeNull();
  expect(screen.getAllByText(/Reported closed or wrong by 2 people/)).toHaveLength(1);
  expect(
    screen.getByRole('link', { name: 'Find a bin: Bin Without Address' }),
  ).toHaveAttribute('href', 'https://y.org/bins');
  expect(screen.getByText('Safety: Keep it dry.')).toBeInTheDocument();
  // Taps on a place's links add to the anonymous pilot totals.
  const countEvent = vi.spyOn(client, 'countEvent').mockResolvedValue();
  const stay = (event: Event) => {
    if ((event.target as Element).closest('a')) event.preventDefault();
  };
  document.addEventListener('click', stay);
  await userEvent.click(
    screen.getByRole('link', { name: 'Directions to Second Chances' }),
  );
  await userEvent.click(
    screen.getByRole('link', { name: 'Call Second Chances, (617) 555-0100' }),
  );
  await userEvent.click(screen.getByRole('link', { name: 'Second Chances' }));
  await userEvent.click(
    screen.getByRole('link', { name: 'Find a bin: Bin Without Address' }),
  );
  expect(countEvent.mock.calls.map(([name]) => name)).toEqual([
    'action#directions',
    'action#call',
    'action#website',
    'action#find_bin',
  ]);
  document.removeEventListener('click', stay);
  await userEvent.click(screen.getByRole('button', { name: '← Scan again' }));
  expect(screen.getByText('What needs a new home?')).toBeInTheDocument();
  expect(localStorage.getItem('wicked-sorted.town')).toBe('Somerville');
});

test('confirms photo items before sorting', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  const small = new Blob(['s']);
  vi.spyOn(photo, 'shrinkPhoto').mockResolvedValue(small);
  const identify = vi.spyOn(client, 'identifyPhoto').mockResolvedValue({
    items: [
      { name: 'cardbord box', condition: null, food_packaging: true },
      { name: 'lamp', condition: 'works', food_packaging: false },
      { name: 'shadow', condition: null, food_packaging: false },
    ],
  });
  const sortItems = vi
    .spyOn(client, 'sortItems')
    .mockResolvedValue({ town_covered: false, cards: [] });
  render(<App />);
  const file = new File(['img'], 'pile.jpg', { type: 'image/jpeg' });
  await userEvent.upload(screen.getByLabelText('Take a photo'), file);
  expect(identify).toHaveBeenCalledWith(small);

  const name = screen.getByLabelText('Item 1 name');
  await userEvent.clear(name);
  await userEvent.type(name, 'cardboard box');
  const cardboardClean = screen.getByRole('group', { name: 'Is cardboard box clean?' });
  await userEvent.click(within(cardboardClean).getByRole('button', { name: 'Greasy' }));
  expect(within(cardboardClean).getByRole('button', { name: 'Greasy' })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  await userEvent.click(within(cardboardClean).getByRole('button', { name: 'Clean' }));
  await userEvent.click(within(cardboardClean).getByRole('button', { name: 'Clean' }));
  await userEvent.click(within(cardboardClean).getByRole('button', { name: 'Greasy' }));
  expect(screen.queryByRole('group', { name: 'Is lamp clean?' })).toBeNull();

  // One line per item: no condition chips here; the card asks when it matters.
  expect(screen.queryByRole('group', { name: 'Condition of lamp' })).toBeNull();
  await userEvent.click(screen.getByRole('button', { name: 'Remove shadow' }));
  await userEvent.type(screen.getByLabelText('Add a missed item'), 'pizza box');
  await userEvent.click(screen.getByRole('button', { name: 'Add' }));
  await userEvent.click(screen.getByRole('button', { name: 'Add' }));

  await userEvent.click(screen.getByRole('button', { name: 'Sort 3 items' }));
  expect(sortItems).toHaveBeenCalledWith('Somerville', [
    { name: 'cardboard box', condition: undefined, clean: false },
    { name: 'lamp', condition: 'works', clean: undefined },
    { name: 'pizza box', condition: undefined, clean: undefined },
  ]);
  expect(screen.getByText(/aren't covered yet/)).toBeInTheDocument();
  expect(screen.getByText(/didn't find any items/)).toBeInTheDocument();
});

test('empty photo can be filled in by hand or retaken', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(photo, 'shrinkPhoto').mockResolvedValue(new Blob(['s']));
  vi.spyOn(client, 'identifyPhoto').mockResolvedValue({ items: [] });
  vi.spyOn(client, 'sortItems').mockRejectedValue(new client.ApiError('Try again.'));
  render(<App />);
  const file = new File(['img'], 'pile.jpg', { type: 'image/jpeg' });
  await userEvent.upload(screen.getByLabelText('Take a photo'), file);
  expect(screen.getByText(/Add one below/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Sort 0 items' })).toBeDisabled();
  await userEvent.type(screen.getByLabelText('Add a missed item'), 'lamp');
  await userEvent.click(screen.getByRole('button', { name: 'Add' }));
  await userEvent.click(screen.getByRole('button', { name: 'Sort 1 item' }));
  expect(screen.getByRole('alert')).toHaveTextContent('Try again.');
  await userEvent.click(screen.getByRole('button', { name: '← Retake photo' }));
  expect(screen.getByText('What needs a new home?')).toBeInTheDocument();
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
  await userEvent.upload(screen.getByLabelText('Take a photo'), file);
  expect(screen.getByRole('alert')).toHaveTextContent("We couldn't read that photo.");
});

test('changes to a typed town', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  render(<App />);
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  await userEvent.type(screen.getByLabelText('Another Massachusetts town'), 'Worcester');
  await userEvent.click(screen.getByRole('button', { name: 'Use' }));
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

test('tapping a suggestion re-sorts that name', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  const vague = {
    ...RESULT.cards[0],
    item: 'glass',
    verdict: 'not_sure' as const,
    question: '',
    places: [],
    suggestions: ['glass jar', 'window glass'],
  };
  vi.spyOn(client, 'sortTyped').mockResolvedValue({ town_covered: true, cards: [vague] });
  const jar = {
    ...vague,
    item: 'glass jar',
    verdict: 'recycle' as const,
    suggestions: [],
  };
  const sortItems = vi
    .spyOn(client, 'sortItems')
    .mockResolvedValue({ town_covered: true, cards: [jar] });
  const feedback = vi.spyOn(client, 'sendMatchFeedback').mockResolvedValue();
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'glass');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  await userEvent.click(screen.getByRole('button', { name: 'glass jar' }));
  expect(feedback).toHaveBeenCalledWith('glass', 'glass jar', true);
  expect(sortItems).toHaveBeenCalledWith('Somerville', [{ name: 'glass jar' }]);
  expect(screen.getByRole('article', { name: 'glass jar: Recycle' })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Scan something else' }));
  expect(screen.getByText('What needs a new home?')).toBeInTheDocument();
});

function matchedCard(overrides = {}) {
  return {
    ...RESULT.cards[0],
    item: 'hoodie',
    verdict: 'special_dropoff' as const,
    question: '',
    places: [],
    matched_as: 'clothes',
    match_confidence: 0.85,
    match_learned: false,
    suggestions: ['shirt'],
    ...overrides,
  };
}

async function typeAndCheck(card: ReturnType<typeof matchedCard>) {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(client, 'sortTyped').mockResolvedValue({ town_covered: true, cards: [card] });
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), card.item);
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
}

test('confirming a match teaches the matcher', async () => {
  const feedback = vi.spyOn(client, 'sendMatchFeedback').mockResolvedValue();
  await typeAndCheck(matchedCard({ match_learned: true }));
  expect(screen.queryByText(/% sure/)).not.toBeInTheDocument();
  expect(
    screen.getByText(/as people like you taught us\. Is that right\?/),
  ).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Yes' }));
  expect(feedback).toHaveBeenCalledWith('hoodie', 'clothes', true);
  expect(screen.getByText(/helps the app learn/)).toBeInTheDocument();
});

test('rejecting a match offers other names', async () => {
  const feedback = vi.spyOn(client, 'sendMatchFeedback').mockResolvedValue();
  await typeAndCheck(matchedCard());
  await userEvent.click(screen.getByRole('button', { name: 'No' }));
  expect(feedback).toHaveBeenCalledWith('hoodie', 'clothes', false);
  expect(screen.getByText('Which of these is it?')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'shirt' })).toBeInTheDocument();
});

test('saying none of the names fit flags the missing rule', async () => {
  vi.spyOn(client, 'sendMatchFeedback').mockResolvedValue();
  const missing = vi.spyOn(client, 'reportMissing').mockResolvedValue();
  await typeAndCheck(matchedCard());
  await userEvent.click(screen.getByRole('button', { name: 'No' }));
  await userEvent.click(screen.getByRole('button', { name: 'hoodie' }));
  expect(missing).toHaveBeenCalledWith('hoodie');
  expect(screen.getByText(/added it to our list/)).toBeInTheDocument();
});

test('rejecting a match with no other names asks to retype', async () => {
  vi.spyOn(client, 'sendMatchFeedback').mockResolvedValue();
  await typeAndCheck(matchedCard({ suggestions: [] }));
  await userEvent.click(screen.getByRole('button', { name: 'No' }));
  expect(screen.getByText('Try typing it a different way.')).toBeInTheDocument();
});

test('shows the rules date and town link once, under the cards', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  vi.spyOn(client, 'sortTyped').mockResolvedValue({
    ...RESULT,
    cards: [RESULT.cards[0], { ...RESULT.cards[0], item: 'coat' }],
  });
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'jacket');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(screen.getAllByText(/Rules checked Dec 1, 2026/)).toHaveLength(1);
  expect(screen.getAllByRole('link', { name: 'Somerville’s rules' })).toHaveLength(1);
  expect(screen.queryByRole('link', { name: 'Find a drop-off site' })).toBeNull();
});

test('sorts places closest first after the person shares location', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  const far = { ...RESULT.cards[0].places[0], name: 'Far Thrift', lat: 42.1, lng: -71.3 };
  const card = { ...RESULT.cards[0], places: [far, RESULT.cards[0].places[0]] };
  vi.spyOn(client, 'sortTyped').mockResolvedValue({ ...RESULT, cards: [card] });
  const getCurrentPosition = vi.fn((ok: PositionCallback) =>
    ok({ coords: { latitude: 42.39, longitude: -71.1 } } as GeolocationPosition),
  );
  Object.defineProperty(navigator, 'geolocation', {
    value: { getCurrentPosition },
    configurable: true,
  });
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'jacket');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  const names = () =>
    screen
      .getAllByRole('link', { name: /^(Far Thrift|Second Chances)$/ })
      .map((a) => a.textContent);
  expect(names()).toEqual(['Far Thrift', 'Second Chances']);
  await userEvent.click(screen.getByRole('button', { name: 'Use location' }));
  expect(names()).toEqual(['Second Chances', 'Far Thrift']);
  expect(screen.getByText('· 0.0 mi')).toBeInTheDocument();
  expect(screen.getByText('Closest first')).toBeInTheDocument();
});

test('shows only the first three of many bins, with a count', async () => {
  localStorage.setItem('wicked-sorted.town', 'Boston');
  const bins = [1, 2, 3, 4, 5].map((n) => ({
    ...RESULT.cards[0].places[0],
    name: 'Textile drop-off bin',
    address: `${n} Main St`,
    lat: 42.3 + n / 100,
    lng: -71.1,
  }));
  const card = { ...RESULT.cards[0], places: bins };
  vi.spyOn(client, 'sortTyped').mockResolvedValue({ ...RESULT, cards: [card] });
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'towel');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(screen.getAllByRole('link', { name: 'Textile drop-off bin' })).toHaveLength(3);
  expect(screen.getByText(/5 places take this/)).toBeInTheDocument();
});

test('with no signal, a search shows the last saved results', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  const sort = vi.spyOn(client, 'sortTyped').mockResolvedValueOnce(RESULT);
  render(<App />);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'jacket');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  await userEvent.click(screen.getAllByRole('button', { name: /Scan again/ })[0]);
  const offline = new client.ApiError("You're offline.");
  offline.offline = true;
  sort.mockRejectedValueOnce(offline);
  await userEvent.type(screen.getByLabelText('Or type an item'), 'coat');
  await userEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(screen.getByText(/These are your last results/)).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'jacket' })).toBeInTheDocument();
});

test('settings can delete saved results and open About our data', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(null);
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  localStorage.setItem(
    'wicked-sorted.last-result',
    JSON.stringify({
      town: 'Somerville',
      result: RESULT,
      savedAt: new Date().toISOString(),
    }),
  );
  render(<App />);
  await userEvent.click(screen.getByRole('button', { name: 'Settings' }));
  expect(
    await screen.findByText('Pickup reminders need a connection.'),
  ).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Delete my saved results' }));
  expect(localStorage.getItem('wicked-sorted.last-result')).toBeNull();
  expect(screen.getByText('No saved results.')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'About our data' }));
  expect(screen.getByRole('heading', { name: 'About our data' })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: '← Back' }));
  await userEvent.click(screen.getByRole('button', { name: '← Back' }));
  expect(screen.getByText('What needs a new home?')).toBeInTheDocument();
});

test('offline, the scan screen offers the last results', async () => {
  localStorage.setItem('wicked-sorted.town', 'Somerville');
  localStorage.setItem(
    'wicked-sorted.last-result',
    JSON.stringify({
      town: 'Somerville',
      result: RESULT,
      savedAt: new Date().toISOString(),
    }),
  );
  vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false);
  render(<App />);
  expect(screen.getByText(/You're offline/)).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'See my last results' }));
  expect(screen.getByRole('heading', { name: 'jacket' })).toBeInTheDocument();
});

test('a photo can come from the camera or the photo library', async () => {
  render(<App />);
  await userEvent.click(await screen.findByRole('button', { name: 'Somerville' }));
  expect(screen.getByLabelText('Take a photo')).toHaveAttribute('capture', 'environment');
  expect(screen.getByLabelText('Choose from photos')).not.toHaveAttribute('capture');
});
