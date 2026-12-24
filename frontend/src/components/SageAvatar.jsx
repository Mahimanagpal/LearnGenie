/** A cute cartoon owl reading a book — Sage's mascot. Fixed illustration
 * colors (not theme variables), so it looks the same in light and dark mode. */
export default function SageAvatar({ size = 40 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 100 110" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      {/* ear tufts */}
      <path d="M26 26 L19 8 L37 20 Z" fill="#b97a50" />
      <path d="M74 26 L81 8 L63 20 Z" fill="#b97a50" />
      {/* wings */}
      <ellipse cx="19" cy="58" rx="9" ry="17" fill="#b97a50" transform="rotate(-18 19 58)" />
      <ellipse cx="81" cy="58" rx="9" ry="17" fill="#b97a50" transform="rotate(18 81 58)" />
      {/* body + belly */}
      <ellipse cx="50" cy="54" rx="34" ry="34" fill="#c98b5e" />
      <ellipse cx="50" cy="62" rx="21" ry="21" fill="#f7e9d7" />
      {/* eyes */}
      <circle cx="37" cy="46" r="13" fill="#fff" />
      <circle cx="63" cy="46" r="13" fill="#fff" />
      <circle cx="37" cy="47" r="6.5" fill="#3b2a22" />
      <circle cx="63" cy="47" r="6.5" fill="#3b2a22" />
      <circle cx="39.5" cy="44.5" r="2.2" fill="#fff" />
      <circle cx="65.5" cy="44.5" r="2.2" fill="#fff" />
      {/* beak */}
      <path d="M45 54 L55 54 L50 62 Z" fill="#e0a458" />
      {/* sage scarf */}
      <path d="M27 68 Q50 80 73 68 L70 76 Q50 86 30 76 Z" fill="#7c9473" />
      {/* open book, maroon spine */}
      <path d="M22 86 Q36 79 50 86 L50 100 Q36 93 22 100 Z" fill="#fff" stroke="#d9c9a8" strokeWidth="1.5" />
      <path d="M50 86 Q64 79 78 86 L78 100 Q64 93 50 100 Z" fill="#fff" stroke="#d9c9a8" strokeWidth="1.5" />
      <line x1="50" y1="86" x2="50" y2="100" stroke="#7a2838" strokeWidth="2" />
      <line x1="27" y1="89" x2="44" y2="92" stroke="#d9c9a8" strokeWidth="1.2" />
      <line x1="27" y1="93" x2="44" y2="96" stroke="#d9c9a8" strokeWidth="1.2" />
      <line x1="56" y1="89" x2="73" y2="92" stroke="#d9c9a8" strokeWidth="1.2" />
      <line x1="56" y1="93" x2="73" y2="96" stroke="#d9c9a8" strokeWidth="1.2" />
    </svg>
  );
}
