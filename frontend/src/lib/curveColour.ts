/**
 * The colour of one curve on a chart, given by name or as #rrggbb (Prometheus' chart card).
 *
 * The names are those the server accepts (``CURVE_COLOURS`` in ``adapters/prometheus.py``). The four that are also a
 * status follow the theme; the others are fixed tones that read on dark and light alike.
 */
const NAMED: Record<string, string> = {
  accent: 'var(--nd-accent)',
  blue: '#4f8cff',
  violet: '#9b7bff',
  pink: '#ff6fb1',
  red: 'var(--nd-bad)',
  orange: '#ff9a3d',
  yellow: 'var(--nd-warn)',
  green: 'var(--nd-ok)',
}

const HEX = /^#[0-9a-f]{6}$/i

/** The colour asked for, or null for anything else: the curve then takes the card's next colour. */
export function curveColour(value: unknown): string | null {
  if (typeof value !== 'string' || !value) return null
  if (Object.prototype.hasOwnProperty.call(NAMED, value)) return NAMED[value]
  return HEX.test(value) ? value : null
}
