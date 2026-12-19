/** 24 m, 190 m, 1,2 km */
export function formatLength(meters) {
  if (meters < 1000) return `${Math.max(1, Math.round(meters))} m`
  return `${(meters / 1000).toLocaleString('de-DE', { maximumFractionDigits: 1 })} km`
}
