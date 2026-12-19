const PATHS = {
  arrow: 'M3 8h10M9 4l4 4-4 4',
  external: 'M5 11 11 5M6 5h5v5',
  chevron: 'm4 6 4 4 4-4',
  close: 'm4 4 8 8M12 4l-8 8',
  plus: 'M8 3v10M3 8h10',
  minus: 'M3 8h10',
  cursor: 'm4 3 8 5-3.7.9L6.5 12.5z',
  block: 'M8 2.5a5.5 5.5 0 1 1 0 11 5.5 5.5 0 0 1 0-11ZM5 8h6',
  slow: 'M3 11.5a5.5 5.5 0 1 1 10 0M8 9.5 10.5 6',
  route: 'M4 13a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM12 6a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM5.5 11.5H10a2 2 0 0 0 0-4H6a2 2 0 0 1 0-4h4.5',
  play: 'M5 3.5v9l7-4.5z',
  pause: 'M5.5 3.5v9M10.5 3.5v9',
  replay: 'M3.5 8A4.5 4.5 0 1 0 5 4.6M3.5 2.8v2.5H6',
  copy: 'M5.5 5.5h7v7h-7zM3.5 10.5v-7h7',
  archive: 'M2.5 3.5h11v3h-11zM3.5 6.5v6h9v-6M6.5 9h3',
  download: 'M8 3v7M5 7.5l3 3 3-3M3 13h10',
  check: 'm3.5 8.5 3 3 6-7',
  warning: 'M8 3 2.5 12.5h11zM8 6.5v3M8 11v.1',
  cube: 'M8 2.5 13 5v6l-5 2.5L3 11V5zM3 5l5 2.5L13 5M8 7.5v6',
  locate: 'M8 5.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5ZM8 1.5V4M8 12v2.5M1.5 8H4M12 8h2.5',
  settings: 'M2.5 5h6M11.5 5h2M2.5 11h2M7.5 11h6M10 3.5v3M6 9.5v3',
  help: 'M8 2.5a5.5 5.5 0 1 1 0 11 5.5 5.5 0 0 1 0-11ZM6.4 6.5a1.6 1.6 0 1 1 2.3 1.4c-.5.3-.7.6-.7 1.1M8 11v.1',
  chart: 'M3 13V8M8 13V3M13 13V6',
}

export default function Icon({ name, size = 16 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={PATHS[name]} />
    </svg>
  )
}
