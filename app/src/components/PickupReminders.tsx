import { useEffect, useState, type FormEvent } from 'react';

import {
  ApiError,
  countEvent,
  lookupPickupDays,
  pickupCalendarUrl,
  pickupInfo,
  suggestAddresses,
  type AddressPickups,
  type PickupInfo,
} from '../api/client';
import {
  WEEKDAYS,
  dayNames,
  loadPickupDay,
  pickupLabel,
  savePickupDay,
} from '../lib/pickupDay';

function OfficialLink({ info, text }: { info: PickupInfo; text: string }) {
  return (
    <a href={info.official_calendar} target="_blank" rel="noreferrer">
      {text}
    </a>
  );
}

/** Waits this long after the last key before asking for suggestions. */
const SUGGEST_DELAY_MS = 300;
const SUGGEST_MIN_LETTERS = 4;

/** Addresses from the town's schedule for what's typed, shown as the person types. */
function useSuggestions(town: string, text: string): string[] {
  const [answer, setAnswer] = useState<{ query: string; addresses: string[] }>({
    query: '',
    addresses: [],
  });
  const query = text.trim();
  useEffect(() => {
    if (query.length < SUGGEST_MIN_LETTERS) return;
    let current = true;
    const timer = setTimeout(() => {
      void suggestAddresses(town, query).then(
        (addresses) => current && setAnswer({ query, addresses }),
      );
    }, SUGGEST_DELAY_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [town, query]);
  // Only show answers for exactly what's in the box now.
  return answer.query === query ? answer.addresses : [];
}

function AddressForm({
  town,
  canPick,
  onFound,
}: {
  town: string;
  canPick: boolean;
  onFound: (found: AddressPickups) => void;
}) {
  const [address, setAddress] = useState('');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');

  const suggestions = useSuggestions(town, address).filter(
    (name) => name.toLowerCase() !== address.trim().toLowerCase(),
  );

  async function find(text: string) {
    if (text.trim().length < 3) return;
    setBusy(true);
    setProblem('');
    try {
      const found = await lookupPickupDays(town, text.trim());
      if (found.found) {
        setAddress('');
        onFound(found);
      } else {
        setProblem(
          `We couldn't find that address in ${town}'s pickup schedule. Check the street number and name, or ${canPick ? 'pick your day below' : `use the city's own schedule below`}.`,
        );
      }
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : 'Something went wrong.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={(event: FormEvent) => {
        event.preventDefault();
        void find(address);
      }}
    >
      <p>
        Want a reminder the night before trash and recycling day? Enter your street
        address and we’ll find your pickup days.
      </p>
      <input
        aria-label="Street address"
        placeholder="Street address, like 12 Elm St"
        autoComplete="off"
        value={address}
        onChange={(event) => setAddress(event.target.value)}
      />
      {suggestions.length > 0 && !busy && (
        <ul className="address-suggestions" aria-label="Addresses in the schedule">
          {suggestions.map((name) => (
            <li key={name}>
              <button
                type="button"
                onClick={() => {
                  setAddress(name);
                  void find(name);
                }}
              >
                {name}
              </button>
            </li>
          ))}
        </ul>
      )}
      <button type="submit" className="button primary" disabled={busy}>
        {busy ? 'Finding…' : 'Find my pickup days'}
      </button>
      <p className="hint">
        Your address is only used to look up your days in {town}’s pickup schedule. We
        never save it, on this phone or on our servers. Only your pickup days are kept, on
        this phone.
      </p>
      {problem && <p role="alert">{problem}</p>}
    </form>
  );
}

function Found({
  found,
  town,
  showUpcoming,
}: {
  found: AddressPickups;
  town: string;
  showUpcoming: boolean;
}) {
  return (
    <div className="found-days">
      <p>
        <strong>{found.place}</strong>: trash and recycling on{' '}
        <strong>{dayNames(found.days.join(','))}</strong>.
      </p>
      {showUpcoming && (
        <ul className="pickups">
          {found.upcoming.map((pickup) => (
            <li key={pickup.date}>
              {pickupLabel(pickup.date)}
              <span className="hint"> · {pickup.what}</span>
            </li>
          ))}
        </ul>
      )}
      <a className="pill" href={found.live_calendar}>
        Follow {town}’s live schedule
      </a>
      <p className="hint">
        Adds {town}’s own schedule for your home to your calendar. It changes by itself
        for holiday and weather delays, but has no reminders.
      </p>
    </div>
  );
}

function Upcoming({ info }: { info: PickupInfo }) {
  return (
    <ul className="pickups">
      {info.upcoming.map((pickup) => (
        <li key={pickup.date}>
          {pickupLabel(pickup.date)}
          {pickup.moved_for && (
            <span className="hint"> · a day late for {pickup.moved_for}</span>
          )}
        </li>
      ))}
    </ul>
  );
}

function DayPicker({
  day,
  found,
  onPick,
}: {
  day: string;
  found: boolean;
  onPick: (day: string) => void;
}) {
  return (
    <>
      <p>
        {found
          ? 'Not the right day? Pick yours:'
          : 'Or pick the day your trash and recycling is picked up:'}
      </p>
      <div className="chips" role="group" aria-label="Pickup day">
        {WEEKDAYS.map(([value, label]) => (
          <button
            key={value}
            type="button"
            className="chip"
            aria-pressed={day === value}
            onClick={() => onPick(value)}
          >
            {label}
          </button>
        ))}
      </div>
    </>
  );
}

function PickupDetails({
  town,
  day,
  info,
}: {
  town: string;
  day: string;
  info: PickupInfo;
}) {
  const [details, setDetails] = useState<PickupInfo | null>(null);
  useEffect(() => {
    let current = true;
    void pickupInfo(town, day).then((next) => current && setDetails(next));
    return () => {
      current = false;
    };
  }, [town, day]);
  return (
    <>
      {details && details.upcoming.length > 0 && <Upcoming info={details} />}
      <a
        className="button primary"
        href={pickupCalendarUrl(town, day)}
        onClick={() => void countEvent('action#add_to_calendar')}
      >
        Add pickups to my calendar
      </a>
      <p className="hint">
        Adds the next 12 months, each with a reminder at 7 p.m. the night before, and
        moves pickups a day after holidays. For weather delays, use{' '}
        <OfficialLink info={info} text={info.official_name} />.
      </p>
    </>
  );
}

/**
 * Pickup reminders in Settings. The person types their address once to find
 * their days (or picks the day themselves), then adds them to their calendar.
 */
export function PickupReminders({ town }: { town: string }) {
  const [info, setInfo] = useState<PickupInfo | null | undefined>(undefined);
  const [day, setDay] = useState(loadPickupDay);
  const [found, setFound] = useState<AddressPickups | null>(null);
  useEffect(() => {
    let current = true;
    void pickupInfo(town).then((next) => current && setInfo(next));
    return () => {
      current = false;
    };
  }, [town]);

  if (info === undefined) return null;
  if (info === null) {
    return <p className="hint">Pickup reminders need a connection.</p>;
  }
  if (!info.curbside) {
    return <p>{town} has no curbside pickup, so there are no pickup days to add.</p>;
  }

  function pick(days: string) {
    savePickupDay(days);
    setDay(days);
  }

  // One weekday: our calendar file, with reminders, works for this town.
  const oneDay = info.calendar && WEEKDAYS.some(([value]) => value === day);
  return (
    <>
      <AddressForm
        town={town}
        canPick={info.calendar}
        onFound={(next) => {
          setFound(next);
          pick(next.days.join(','));
        }}
      />
      {found && <Found found={found} town={town} showUpcoming={!info.calendar} />}
      {info.calendar ? (
        <>
          <DayPicker day={day} found={found !== null} onPick={pick} />
          {oneDay && <PickupDetails town={town} day={day} info={info} />}
        </>
      ) : (
        <>
          {day && !found && <p>Your pickup days: {dayNames(day)}.</p>}
          <p>
            {info.note} <OfficialLink info={info} text={`Open ${info.official_name}`} />.
          </p>
        </>
      )}
    </>
  );
}
