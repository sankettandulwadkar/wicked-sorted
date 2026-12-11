import * as client from './client';
import {
  ApiError,
  identifyPhoto,
  reportMissing,
  sendMatchFeedback,
  sortPhoto,
  sortTyped,
  writeListing,
} from './client';

const ok = { town_covered: true, cards: [] };

function mockFetch(impl: () => Promise<Response>) {
  const fn = vi.fn(impl);
  vi.stubGlobal('fetch', fn);
  return fn;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

test('typed items are posted as JSON', async () => {
  const fetch = mockFetch(async () => new Response(JSON.stringify(ok)));
  await expect(sortTyped('Somerville', ['cardboard'])).resolves.toEqual(ok);
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/sort');
  expect(JSON.parse(init.body as string)).toEqual({
    town: 'Somerville',
    items: [{ name: 'cardboard' }],
    typed: true,
    lang: 'en',
  });
});

test('sorts ask for the chosen language', async () => {
  localStorage.setItem('wicked-sorted.language', 'es');
  const fetch = mockFetch(async () => new Response(JSON.stringify(ok)));
  await sortTyped('Boston', ['abrigo']);
  const [, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(JSON.parse(init.body as string)).toMatchObject({ lang: 'es' });
  mockFetch(async () => {
    throw new Error('offline');
  });
  await expect(sortTyped('Boston', ['abrigo'])).rejects.toThrow('No tienes conexión');
  localStorage.removeItem('wicked-sorted.language');
});

test('every request carries the same random install ID', async () => {
  localStorage.clear();
  const fetch = mockFetch(async () => new Response(JSON.stringify(ok)));
  await sortTyped('Somerville', ['cardboard']);
  await sortTyped('Somerville', ['paper']);
  const ids = fetch.mock.calls.map((call) =>
    new Headers((call as unknown as [string, RequestInit])[1].headers).get(
      'X-Install-Id',
    ),
  );
  expect(ids[0]).toMatch(/^[0-9a-f-]{36}$/);
  expect(ids[1]).toBe(ids[0]);
});

test('a daily limit shows the server message', async () => {
  mockFetch(
    async () =>
      new Response(
        JSON.stringify({ detail: "You've used today's 30 searches. More tomorrow." }),
        {
          status: 429,
        },
      ),
  );
  await expect(sortTyped('Somerville', ['paper'])).rejects.toThrow('30 searches');
});

test('photo is posted as a form', async () => {
  const fetch = mockFetch(async () => new Response(JSON.stringify(ok)));
  await sortPhoto('Somerville', new Blob(['x'], { type: 'image/jpeg' }));
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/sort/photo');
  expect((init.body as FormData).get('town')).toBe('Somerville');
});

test('identify posts only the photo', async () => {
  const fetch = mockFetch(async () => new Response(JSON.stringify({ items: [] })));
  expect(await identifyPhoto(new Blob(['x'], { type: 'image/jpeg' }))).toEqual({
    items: [],
  });
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/identify');
  expect((init.body as FormData).get('town')).toBeNull();
});

test('server error message is shown', async () => {
  mockFetch(
    async () =>
      new Response(JSON.stringify({ detail: 'Please retake it.' }), { status: 502 }),
  );
  await expect(sortTyped('Somerville', ['x'])).rejects.toThrow('Please retake it.');
});

test('unreadable error body falls back', async () => {
  mockFetch(async () => new Response('oops', { status: 500 }));
  await expect(sortTyped('Somerville', ['x'])).rejects.toThrow('Something went wrong');
});

test('network failure says offline', async () => {
  mockFetch(async () => {
    throw new TypeError('network');
  });
  const promise = sortTyped('Somerville', ['x']);
  await expect(promise).rejects.toBeInstanceOf(ApiError);
  await expect(promise).rejects.toThrow("You're offline");
});

test('match feedback is posted and never throws', async () => {
  const fetch = mockFetch(async () => new Response(null, { status: 204 }));
  await sendMatchFeedback('hoodie', 'clothes', true);
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/match/feedback');
  expect(JSON.parse(init.body as string)).toEqual({
    text: 'hoodie',
    name: 'clothes',
    correct: true,
  });
  mockFetch(async () => {
    throw new TypeError('offline');
  });
  await expect(sendMatchFeedback('x', 'y', false)).resolves.toBeUndefined();
});

test('a missing item is reported with the install ID and never throws', async () => {
  const fetch = mockFetch(async () => new Response(null, { status: 204 }));
  await reportMissing('coaster');
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/match/missing');
  expect(JSON.parse(init.body as string)).toEqual({ text: 'coaster' });
  expect(new Headers(init.headers).get('X-Install-Id')).toBeTruthy();
  mockFetch(async () => Promise.reject(new Error('offline')));
  await expect(reportMissing('coaster')).resolves.toBeUndefined();
});

describe('pickup calendar', () => {
  test('pickupInfo asks for the town and day', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ curbside: false }), { status: 200 }),
      );
    vi.stubGlobal('fetch', fetchMock);
    expect(await client.pickupInfo('Milton', 'fri')).toEqual({ curbside: false });
    expect(fetchMock).toHaveBeenCalledWith('/v1/pickup?town=Milton&day=fri');
  });

  test('pickupInfo is null on errors and with no signal', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 500 })));
    expect(await client.pickupInfo('Milton')).toBeNull();
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')));
    expect(await client.pickupInfo('Milton')).toBeNull();
  });

  test('pickupCalendarUrl', () => {
    expect(client.pickupCalendarUrl('Cambridge', 'mon')).toBe(
      '/v1/pickup.ics?town=Cambridge&day=mon',
    );
  });
});

test('pilot events are posted and never throw', async () => {
  const fetch = mockFetch(async () => new Response(null, { status: 204 }));
  await client.countEvent('thumbs_up#recycle');
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/event');
  expect(JSON.parse(init.body as string)).toEqual({ name: 'thumbs_up#recycle' });
  mockFetch(async () => {
    throw new Error('offline');
  });
  await expect(client.countEvent('action#call')).resolves.toBeUndefined();
});

test('a report says whether it was saved', async () => {
  const report = {
    town: 'Boston',
    item: 'mug',
    verdict: 'trash',
    rule_ids: [],
    reason: 'other' as const,
  };
  mockFetch(async () => new Response(null, { status: 204 }));
  await expect(client.sendReport(report)).resolves.toBe(true);
  mockFetch(async () => new Response(null, { status: 429 }));
  await expect(client.sendReport(report)).resolves.toBe(false);
  mockFetch(async () => {
    throw new Error('offline');
  });
  await expect(client.sendReport(report)).resolves.toBe(false);
});

test('a listing is asked for with the item, condition and language', async () => {
  const listing = { title: 'Lamp', description: 'A lamp.' };
  const fetch = mockFetch(async () => new Response(JSON.stringify(listing)));
  await expect(writeListing('lamp', 'works', 'pt')).resolves.toEqual(listing);
  const [path, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(path).toBe('/v1/listing');
  expect(JSON.parse(init.body as string)).toEqual({
    item: 'lamp',
    condition: 'works',
    lang: 'pt',
  });
});
