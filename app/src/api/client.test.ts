import {
  ApiError,
  identifyPhoto,
  sendMatchFeedback,
  sortPhoto,
  sortTyped,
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
  });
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
