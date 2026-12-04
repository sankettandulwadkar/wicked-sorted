import { useEffect, useState } from 'react';

import { pickupCalendarUrl, pickupInfo, type PickupInfo } from '../api/client';
import { WEEKDAYS, loadPickupDay, pickupLabel, savePickupDay } from '../lib/pickupDay';

function OfficialLink({ info, text }: { info: PickupInfo; text: string }) {
  return (
    <a href={info.official_calendar} target="_blank" rel="noreferrer">
      {text}
    </a>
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

function Calendar({ town, info }: { town: string; info: PickupInfo }) {
  const [day, setDay] = useState(loadPickupDay);
  return (
    <>
      <p>Which day is your trash and recycling picked up?</p>
      <div className="chips" role="group" aria-label="Pickup day">
        {WEEKDAYS.map(([value, label]) => (
          <button
            key={value}
            type="button"
            className="chip"
            aria-pressed={day === value}
            onClick={() => {
              savePickupDay(value);
              setDay(value);
            }}
          >
            {label}
          </button>
        ))}
      </div>
      {day && <PickupDetails town={town} day={day} info={info} />}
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
      <a className="button primary" href={pickupCalendarUrl(town, day)}>
        Add pickups to my calendar
      </a>
      <p className="hint">
        Adds the next 12 months, each with a reminder at 7 p.m. the night before, and
        moves pickups a day after holidays. For weather delays or your exact address, use{' '}
        <OfficialLink info={info} text={info.official_name} />.
      </p>
    </>
  );
}

/** Pickup reminders in Settings: a calendar file, or the town's own calendar. */
export function PickupReminders({ town }: { town: string }) {
  const [info, setInfo] = useState<PickupInfo | null | undefined>(undefined);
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
  if (!info.calendar) {
    return (
      <p>
        {info.note} <OfficialLink info={info} text={`Open ${info.official_name}`} />.
      </p>
    );
  }
  return <Calendar town={town} info={info} />;
}
