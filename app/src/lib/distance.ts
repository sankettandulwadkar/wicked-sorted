import type { Place } from '../api/types';

/** Where the phone is. Kept in memory only: never saved or sent to our server. */
export interface Here {
  lat: number;
  lng: number;
}

const EARTH_MILES = 3958.8;

function radians(degrees: number): number {
  return (degrees * Math.PI) / 180;
}

/** Straight-line miles between two points (haversine). */
export function milesBetween(a: Here, b: Here): number {
  const dLat = radians(b.lat - a.lat);
  const dLng = radians(b.lng - a.lng);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(radians(a.lat)) * Math.cos(radians(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_MILES * Math.asin(Math.sqrt(h));
}

/** "0.4 mi", "12 mi". */
export function formatMiles(miles: number): string {
  return miles < 10 ? `${miles.toFixed(1)} mi` : `${Math.round(miles)} mi`;
}

export interface PlaceWithMiles {
  place: Place;
  miles: number | null;
}

/** Closest first. Places without a map position keep their order, after the rest. */
export function byDistance(places: Place[], here: Here | null): PlaceWithMiles[] {
  const rows = places.map((place) => ({
    place,
    miles:
      here && place.lat != null && place.lng != null
        ? milesBetween(here, { lat: place.lat, lng: place.lng })
        : null,
  }));
  if (!here) return rows;
  return [...rows].sort((a, b) => (a.miles ?? Infinity) - (b.miles ?? Infinity));
}

/** Asks the browser for the phone's position, roughly (no GPS warm-up). */
export function locate(): Promise<Here> {
  return new Promise((resolve, reject) => {
    if (!('geolocation' in navigator)) {
      reject(new Error('No location on this device.'));
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (spot) => resolve({ lat: spot.coords.latitude, lng: spot.coords.longitude }),
      reject,
      { enableHighAccuracy: false, maximumAge: 10 * 60 * 1000, timeout: 10000 },
    );
  });
}
