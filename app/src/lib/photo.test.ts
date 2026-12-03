import { MAX_SIDE, scaledSize, shrinkPhoto } from './photo';

test('large photos are scaled to the max side', () => {
  expect(scaledSize(4032, 3024)).toEqual([MAX_SIDE, 1176]);
});

test('small photos keep their size', () => {
  expect(scaledSize(800, 600)).toEqual([800, 600]);
});

describe('shrinkPhoto', () => {
  const drawImage = vi.fn();
  let blobOut: Blob | null;
  let context: object | null;

  beforeEach(() => {
    blobOut = new Blob(['jpg'], { type: 'image/jpeg' });
    context = { drawImage };
    vi.stubGlobal(
      'createImageBitmap',
      vi.fn(async () => ({ width: 3136, height: 1000, close: vi.fn() })),
    );
    vi.spyOn(document, 'createElement').mockImplementation(
      () =>
        ({
          getContext: () => context,
          toBlob: (cb: (b: Blob | null) => void) => cb(blobOut),
        }) as unknown as HTMLCanvasElement,
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  test('re-encodes the photo at a smaller size', async () => {
    await expect(shrinkPhoto(new Blob(['x']))).resolves.toBe(blobOut);
    expect(drawImage).toHaveBeenCalledWith(expect.anything(), 0, 0, 1568, 500);
  });

  test('fails when the canvas returns nothing', async () => {
    blobOut = null;
    await expect(shrinkPhoto(new Blob(['x']))).rejects.toThrow('Could not read photo.');
  });

  test('fails without a canvas context', async () => {
    context = null;
    await expect(shrinkPhoto(new Blob(['x']))).rejects.toThrow(
      'Canvas is not available.',
    );
  });
});
