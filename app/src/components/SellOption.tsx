import { useId, useState } from 'react';

import { ApiError, countEvent, writeListing, type Listing } from '../api/client';
import { shownName, type Card } from '../api/types';
import { useLanguage, useText } from '../i18n/text';

/** Search pages where people can see what an item sold for, or list it. */
export function sellSearches(item: string): { key: string; url: string }[] {
  const query = encodeURIComponent(item.replace(/\s*\(x\d+\)$/, ''));
  return [
    {
      key: 'ebay',
      url: `https://www.ebay.com/sch/i.html?_nkw=${query}&LH_Sold=1&LH_Complete=1`,
    },
    {
      key: 'facebook',
      url: `https://www.facebook.com/marketplace/search/?query=${query}`,
    },
    { key: 'craigslist', url: `https://boston.craigslist.org/search/sss?query=${query}` },
  ];
}

function ListingText({ listing }: { listing: Listing }) {
  const t = useText();
  const id = useId();
  const [copied, setCopied] = useState(false);
  const text = `${listing.title}\n\n${listing.description}`;
  return (
    <div className="listing">
      <label htmlFor={id}>{t.sell.yourListing}</label>
      <textarea id={id} rows={6} readOnly value={text} />
      <p className="hint">{t.sell.fillIn}</p>
      <button
        type="button"
        className="button"
        onClick={() => {
          void navigator.clipboard?.writeText(text).then(() => setCopied(true));
        }}
      >
        {copied ? t.sell.copied : t.sell.copy}
      </button>
    </div>
  );
}

/**
 * "Want to sell it instead?": a quiet link under usable items. No price: links
 * to sold listings so people can judge for themselves, and a listing to copy.
 */
export function SellOption({ card }: { card: Card }) {
  const t = useText();
  const { language } = useLanguage();
  const [open, setOpen] = useState(false);
  const [listing, setListing] = useState<Listing | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  if (!card.sell) return null;

  async function write() {
    setBusy(true);
    setProblem('');
    try {
      setListing(
        await writeListing(
          card.item,
          card.condition === 'worn' ? 'worn' : 'works',
          language,
        ),
      );
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : t.somethingWrong);
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <p className="sell">
        <button type="button" className="link" onClick={() => setOpen(true)}>
          {t.sell.offer}
        </button>
      </p>
    );
  }
  return (
    <div className="sell">
      <p>{t.sell.intro(shownName(card, card.item))}</p>
      <p className="place-actions">
        {sellSearches(card.item).map(({ key, url }) => (
          <a
            key={key}
            href={url}
            target="_blank"
            rel="noreferrer"
            onClick={() => void countEvent(`action#sell_${key}`)}
          >
            {t.sell.sites[key]}
          </a>
        ))}
      </p>
      {listing ? (
        <ListingText listing={listing} />
      ) : (
        <button type="button" className="button" disabled={busy} onClick={write}>
          {busy ? t.sell.writing : t.sell.write}
        </button>
      )}
      {problem && <p role="alert">{problem}</p>}
    </div>
  );
}
