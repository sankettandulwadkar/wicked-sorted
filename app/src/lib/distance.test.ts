import type { Place } from '../api/types';
import { byDistance, formatMiles, milesBetween } from './distance';

const place = (name: string, lat?: number, lng?: number): Place => ({
  name,
  note: '',
  website: '',
  address: '',
  hours: '',
  directions_url: '',
  open_status: '',
  phone: '',
  lat,
  lng,
});

test('measures miles between two points', () => {
  // Harvard Square to Davis Square is about 1.3 miles.
  const miles = milesBetween(
    { lat: 42.3736, lng: -71.119 },
    { lat: 42.3967, lng: -71.1225 },
  );
  expect(miles).toBeGreaterThan(1.4);
  expect(miles).toBeLessThan(1.7);
});

test('formats short and long distances', () => {
  expect(formatMiles(0.42)).toBe('0.4 mi');
  expect(formatMiles(12.6)).toBe('13 mi');
});

test('sorts closest first and keeps unknown places last', () => {
  const far = place('Far', 42.1, -71.2);
  const near = place('Near', 42.37, -71.1);
  const unknown = place('Bins');
  const rows = byDistance([unknown, far, near], { lat: 42.37, lng: -71.11 });
  expect(rows.map((r) => r.place.name)).toEqual(['Near', 'Far', 'Bins']);
  expect(rows[2].miles).toBeNull();
});

test('keeps the list order without a location', () => {
  const rows = byDistance([place('A', 42, -71), place('B', 41, -71)], null);
  expect(rows.map((r) => r.place.name)).toEqual(['A', 'B']);
  expect(rows[0].miles).toBeNull();
});
