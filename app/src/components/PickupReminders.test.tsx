import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import * as client from '../api/client';
import type { PickupInfo } from '../api/client';
import { PickupReminders } from './PickupReminders';

const SOMERVILLE: PickupInfo = {
  curbside: true,
  calendar: true,
  official_calendar: 'https://example.org/wizard',
  official_name: "Somerville's Waste Wizard",
  note: '',
  upcoming: [],
};

beforeEach(() => {
  localStorage.clear();
  vi.restoreAllMocks();
});

test('picking a day shows the next pickups and the calendar link', async () => {
  const info = vi
    .spyOn(client, 'pickupInfo')
    .mockResolvedValueOnce(SOMERVILLE)
    .mockResolvedValueOnce({
      ...SOMERVILLE,
      upcoming: [
        { date: '2026-12-24', moved_for: '' },
        { date: '2027-01-01', moved_for: 'Christmas' },
      ],
    });
  render(<PickupReminders town="Somerville" />);
  await userEvent.click(await screen.findByRole('button', { name: 'Thu' }));
  expect(info).toHaveBeenLastCalledWith('Somerville', 'thu');
  expect(localStorage.getItem('wicked-sorted.pickup-day')).toBe('thu');
  expect(await screen.findByText('Thu, Dec 24')).toBeInTheDocument();
  expect(screen.getByText(/a day late for Christmas/)).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Add pickups to my calendar' }),
  ).toHaveAttribute('href', '/v1/pickup.ics?town=Somerville&day=thu');
  const countEvent = vi.spyOn(client, 'countEvent').mockResolvedValue();
  const calendar = screen.getByRole('link', { name: 'Add pickups to my calendar' });
  calendar.addEventListener('click', (event) => event.preventDefault());
  await userEvent.click(calendar);
  expect(countEvent).toHaveBeenCalledWith('action#add_to_calendar');
  expect(screen.getByRole('button', { name: 'Thu' })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
});

test('a saved day is remembered', async () => {
  localStorage.setItem('wicked-sorted.pickup-day', 'mon');
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(SOMERVILLE);
  render(<PickupReminders town="Somerville" />);
  expect(
    await screen.findByRole('link', { name: 'Add pickups to my calendar' }),
  ).toHaveAttribute('href', '/v1/pickup.ics?town=Somerville&day=mon');
});

test('Boston points to the city calendar', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue({
    ...SOMERVILLE,
    calendar: false,
    official_name: "Boston's Trash Day schedule",
    note: 'Pickup days differ by neighborhood.',
  });
  render(<PickupReminders town="Boston" />);
  expect(
    await screen.findByRole('link', { name: "Open Boston's Trash Day schedule" }),
  ).toBeInTheDocument();
});

test('an address finds the pickup days and the live schedule', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(SOMERVILLE);
  const lookup = vi.spyOn(client, 'lookupPickupDays').mockResolvedValue({
    found: true,
    place: '93 Highland Ave, Somerville',
    days: ['thu'],
    upcoming: [{ date: '2026-12-10', what: 'Trash and recycling' }],
    live_calendar: 'webcal://example.org/home.ics',
  });
  render(<PickupReminders town="Somerville" />);
  await userEvent.type(await screen.findByLabelText('Street address'), '93 Highland Ave');
  await userEvent.click(screen.getByRole('button', { name: 'Find my pickup days' }));
  expect(lookup).toHaveBeenCalledWith('Somerville', '93 Highland Ave');
  expect(await screen.findByText('Thursday')).toBeInTheDocument();
  // Our calendar lists the dates below, so they aren't shown twice.
  expect(screen.queryByText(/Trash and recycling$/)).not.toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Follow Somerville’s live schedule' }),
  ).toHaveAttribute('href', 'webcal://example.org/home.ics');
  // Only the day is kept; the address box is cleared and nothing else is saved.
  expect(localStorage.getItem('wicked-sorted.pickup-day')).toBe('thu');
  expect(JSON.stringify(localStorage)).not.toContain('Highland');
  expect(screen.getByLabelText('Street address')).toHaveValue('');
  expect(screen.getByRole('button', { name: 'Thu' })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  expect(
    screen.getByRole('link', { name: 'Add pickups to my calendar' }),
  ).toHaveAttribute('href', '/v1/pickup.ics?town=Somerville&day=thu');
});

test('typing suggests addresses from the schedule, and tapping one looks it up', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(SOMERVILLE);
  const suggest = vi
    .spyOn(client, 'suggestAddresses')
    .mockResolvedValue(['93 Highland Rd, Somerville', '93 Highland Ave, Somerville']);
  const lookup = vi.spyOn(client, 'lookupPickupDays').mockResolvedValue({
    found: true,
    place: '93 Highland Ave, Somerville',
    days: ['thu'],
    upcoming: [],
    live_calendar: 'webcal://example.org/home.ics',
  });
  render(<PickupReminders town="Somerville" />);
  await userEvent.type(await screen.findByLabelText('Street address'), '93 High');
  await userEvent.click(
    await screen.findByRole('button', { name: '93 Highland Ave, Somerville' }),
  );
  expect(suggest).toHaveBeenLastCalledWith('Somerville', '93 High');
  expect(lookup).toHaveBeenCalledWith('Somerville', '93 Highland Ave, Somerville');
  expect(await screen.findByText('Thursday')).toBeInTheDocument();
  expect(
    screen.queryByRole('button', { name: /93 Highland Rd/ }),
  ).not.toBeInTheDocument();
});

test('an address the town does not know asks to check it', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(SOMERVILLE);
  vi.spyOn(client, 'lookupPickupDays').mockResolvedValue({
    found: false,
    place: '',
    days: [],
    upcoming: [],
    live_calendar: '',
  });
  render(<PickupReminders town="Somerville" />);
  await userEvent.type(await screen.findByLabelText('Street address'), '1 Nowhere Rd');
  await userEvent.click(screen.getByRole('button', { name: 'Find my pickup days' }));
  expect(await screen.findByRole('alert')).toHaveTextContent(
    "We couldn't find that address in Somerville's pickup schedule.",
  );
  expect(localStorage.getItem('wicked-sorted.pickup-day')).toBeNull();
});

test('Boston homes can have two pickup days', async () => {
  localStorage.setItem('wicked-sorted.pickup-day', 'mon,fri');
  vi.spyOn(client, 'pickupInfo').mockResolvedValue({ ...SOMERVILLE, calendar: false });
  render(<PickupReminders town="Boston" />);
  expect(
    await screen.findByText('Your pickup days: Monday and Friday.'),
  ).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Mon' })).not.toBeInTheDocument();
});

test('a Boston address shows its days from the city schedule', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue({ ...SOMERVILLE, calendar: false });
  vi.spyOn(client, 'lookupPickupDays').mockResolvedValue({
    found: true,
    place: '26 Court St, Boston',
    days: ['mon', 'fri'],
    upcoming: [{ date: '2026-12-07', what: 'Trash and recycling' }],
    live_calendar: 'webcal://example.org/home.ics',
  });
  render(<PickupReminders town="Boston" />);
  await userEvent.type(await screen.findByLabelText('Street address'), '26 Court St');
  await userEvent.click(screen.getByRole('button', { name: 'Find my pickup days' }));
  expect(await screen.findByText('Monday and Friday')).toBeInTheDocument();
  expect(screen.getByText(/Trash and recycling$/)).toBeInTheDocument();
  expect(localStorage.getItem('wicked-sorted.pickup-day')).toBe('mon,fri');
});

test('towns without curbside pickup say so', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue({ ...SOMERVILLE, curbside: false });
  render(<PickupReminders town="Weston" />);
  expect(await screen.findByText(/Weston has no curbside pickup/)).toBeInTheDocument();
});

test('offline it asks for a connection', async () => {
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(null);
  render(<PickupReminders town="Milton" />);
  expect(
    await screen.findByText('Pickup reminders need a connection.'),
  ).toBeInTheDocument();
});
