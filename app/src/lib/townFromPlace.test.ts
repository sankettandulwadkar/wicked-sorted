import { expect, test } from 'vitest';

import { townAt } from './townFromPlace';

test.each([
  ['Davis Square', 42.3967, -71.1223, 'Somerville'],
  ['Harvard Square', 42.3736, -71.119, 'Cambridge'],
  ['Back Bay', 42.3503, -71.081, 'Boston'],
  ['Milton center', 42.2495, -71.0662, 'Milton'],
  ['Weston center', 42.3668, -71.3031, 'Weston'],
  ['Brookline', 42.3318, -71.1212, null],
])('%s is in %s', (_, lat, lng, town) => {
  expect(townAt({ lat, lng })).toBe(town);
});
