import type { Here } from './distance';
import { TOWN_SHAPES } from './townShapes';

function inside(ring: [number, number][], lng: number, lat: number): boolean {
  let hit = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > lat !== yj > lat && lng < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) {
      hit = !hit;
    }
  }
  return hit;
}

/** The pilot town a spot is in, worked out on the phone; null outside them. */
export function townAt(here: Here): string | null {
  for (const [town, rings] of Object.entries(TOWN_SHAPES)) {
    if (rings.some((ring) => inside(ring, here.lng, here.lat))) return town;
  }
  return null;
}
