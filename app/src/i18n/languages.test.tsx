import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import * as client from '../api/client';
import type { Card } from '../api/types';
import { App } from '../App';
import * as photo from '../lib/photo';
import { STRINGS } from './strings';

const CARD: Card = {
  item: 'winter coat',
  verdict: 'donate',
  reason: 'Los abrigos siempre se necesitan.',
  next_step: 'Déjalo en un contenedor.',
  rule_ids: ['ma.dropoff.textiles'],
  safety_tip: '',
  question: '',
  sell: false,
  places: [
    {
      name: 'Second Chances',
      note: '',
      website: 'https://x.org',
      address: '',
      hours: '',
      directions_url: '',
      action_label: 'Find a bin',
      action_url: 'https://x.org/bins',
      open_status: '',
      phone: '',
    },
  ],
  last_updated: '2026-12-01',
  link: '',
  suggestions: [],
  matched_as: 'coat',
  match_confidence: 0.9,
  match_learned: false,
  names: { 'winter coat': 'abrigo de invierno', coat: 'abrigo' },
};

beforeEach(() => {
  localStorage.clear();
  localStorage.setItem('wicked-sorted.town', 'Boston');
});
afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

function collectStrings(value: unknown): unknown[] {
  if (typeof value === 'string') return [value];
  if (typeof value === 'function') return [value(2, 'X')];
  if (value && typeof value === 'object')
    return Object.values(value).flatMap(collectStrings);
  return [];
}

test('every label has a Spanish and Portuguese version', () => {
  for (const language of ['es', 'pt'] as const) {
    const all = collectStrings(STRINGS[language]);
    expect(all.length).toBe(collectStrings(STRINGS.en).length);
    for (const value of all) expect(String(value).trim()).not.toBe('');
  }
});

test('the app follows the phone, and Settings can pick another language', async () => {
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['pt-BR', 'en-US']);
  vi.spyOn(client, 'pickupInfo').mockResolvedValue(null);
  render(<App />);
  expect(
    screen.getByRole('heading', { name: 'O que precisa de um novo lar?' }),
  ).toBeInTheDocument();
  expect(document.documentElement.lang).toBe('pt');

  await userEvent.click(screen.getByRole('button', { name: 'Configurações' }));
  const choice = screen.getByRole('group', { name: 'Idioma' });
  expect(
    within(choice).getByRole('button', { name: 'O do meu celular (Português)' }),
  ).toHaveAttribute('aria-pressed', 'true');
  await userEvent.click(within(choice).getByRole('button', { name: 'Español' }));
  expect(screen.getByRole('heading', { name: 'Ajustes' })).toBeInTheDocument();
  expect(localStorage.getItem('wicked-sorted.language')).toBe('es');

  // Back to following the phone.
  await userEvent.click(
    within(screen.getByRole('group', { name: 'Idioma' })).getByRole('button', {
      name: 'El de mi teléfono (Português)',
    }),
  );
  expect(screen.getByRole('heading', { name: 'Configurações' })).toBeInTheDocument();
  expect(localStorage.getItem('wicked-sorted.language')).toBeNull();
});

test('cards show translated names and buttons, but send the English name', async () => {
  localStorage.setItem('wicked-sorted.language', 'es');
  vi.spyOn(client, 'sortTyped').mockResolvedValue({ town_covered: true, cards: [CARD] });
  const feedback = vi.spyOn(client, 'sendMatchFeedback').mockResolvedValue();
  render(<App />);
  await userEvent.type(screen.getByLabelText('O escribe un artículo'), 'abrigo');
  await userEvent.click(screen.getByRole('button', { name: 'Buscar' }));

  const card = await screen.findByRole('article', { name: 'abrigo de invierno: Donar' });
  expect(within(card).getByText(/Clasificamos/)).toHaveTextContent(
    'Clasificamos abrigo de invierno como abrigo. ¿Es correcto?',
  );
  expect(
    within(card).getByRole('link', { name: 'Buscar un contenedor: Second Chances' }),
  ).toHaveTextContent('Buscar un contenedor');
  await userEvent.click(within(card).getByRole('button', { name: 'Sí' }));
  expect(feedback).toHaveBeenCalledWith('winter coat', 'coat', true);
});

test('photo names show translated, and an untouched name goes back in English', async () => {
  localStorage.setItem('wicked-sorted.language', 'pt');
  vi.spyOn(photo, 'shrinkPhoto').mockResolvedValue(new Blob(['s']));
  vi.spyOn(client, 'identifyPhoto').mockResolvedValue({
    items: [
      {
        name: 'pizza box',
        label: 'caixa de pizza',
        condition: null,
        food_packaging: false,
      },
      { name: 'lamp', label: 'luminária', condition: null, food_packaging: false },
    ],
  });
  const sortItems = vi
    .spyOn(client, 'sortItems')
    .mockResolvedValue({ town_covered: true, cards: [] });
  render(<App />);
  const file = new File(['img'], 'pile.jpg', { type: 'image/jpeg' });
  await userEvent.upload(screen.getByLabelText('Tirar uma foto'), file);
  expect(screen.getByLabelText('Nome do item 1')).toHaveValue('caixa de pizza');
  const second = screen.getByLabelText('Nome do item 2');
  await userEvent.clear(second);
  await userEvent.type(second, 'abajur');
  await userEvent.click(screen.getByRole('button', { name: 'Separar 2 itens' }));
  expect(sortItems).toHaveBeenCalledWith('Boston', [
    { name: 'pizza box', condition: undefined, clean: undefined },
    { name: 'abajur', condition: undefined, clean: undefined },
  ]);
});
