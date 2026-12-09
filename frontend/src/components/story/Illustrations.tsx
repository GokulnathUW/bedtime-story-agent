// Hand-drawn style SVG illustrations used instead of emojis.
import type { StoryTheme } from "@/lib/story-api";

type P = { className?: string | undefined };
const ink = "oklch(0.32 0.07 260)";

export function MoonLogo({ className }: P) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden>
      <circle cx="32" cy="32" r="26" fill="oklch(0.88 0.16 90)" />
      <circle cx="44" cy="24" r="22" fill="var(--background)" />
      <circle cx="22" cy="34" r="2" fill={ink} />
      <path d="M18 42 q5 4 10 0" stroke={ink} strokeWidth="2.5" fill="none" strokeLinecap="round" />
      <path d="M50 44 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2z" fill="oklch(0.88 0.16 90)" />
    </svg>
  );
}

function Wrap({ children, className }: P & { children: React.ReactNode }) {
  return <svg viewBox="0 0 80 60" className={className} aria-hidden strokeLinecap="round" strokeLinejoin="round">{children}</svg>;
}

const art: Record<StoryTheme, React.ReactNode> = {
  adventure: (
    <>
      <path d="M8 52 L30 16 L44 36 L54 24 L74 52Z" fill="oklch(0.7 0.1 160)" stroke={ink} strokeWidth="2" />
      <path d="M26 22 L30 16 L34 22" fill="white" stroke={ink} strokeWidth="2" />
      <path d="M30 16 V6 l10 3 -10 3" fill="oklch(0.7 0.18 25)" stroke={ink} strokeWidth="2" />
    </>
  ),
  friendship: (
    <>
      <circle cx="28" cy="24" r="9" fill="oklch(0.8 0.1 50)" stroke={ink} strokeWidth="2" />
      <circle cx="52" cy="24" r="9" fill="oklch(0.65 0.08 50)" stroke={ink} strokeWidth="2" />
      <path d="M16 54 q12 -22 24 0 M40 54 q12 -22 24 0" fill="oklch(0.78 0.12 230)" stroke={ink} strokeWidth="2" />
      <path d="M40 12 c-3 -4 -8 0 0 6 c8 -6 3 -10 0 -6z" fill="oklch(0.7 0.18 25)" />
    </>
  ),
  animal_tales: (
    <>
      <ellipse cx="32" cy="10" rx="5" ry="12" fill="white" stroke={ink} strokeWidth="2" transform="rotate(-10 32 20)" />
      <ellipse cx="48" cy="10" rx="5" ry="12" fill="white" stroke={ink} strokeWidth="2" transform="rotate(10 48 20)" />
      <circle cx="40" cy="34" r="16" fill="white" stroke={ink} strokeWidth="2" />
      <circle cx="34" cy="32" r="2" fill={ink} /><circle cx="46" cy="32" r="2" fill={ink} />
      <path d="M38 38 h4 l-2 2z" fill="oklch(0.7 0.18 25)" />
      <circle cx="30" cy="38" r="2.5" fill="oklch(0.85 0.08 20)" /><circle cx="50" cy="38" r="2.5" fill="oklch(0.85 0.08 20)" />
    </>
  ),
  space: (
    <>
      <path d="M40 6 c10 8 12 22 8 34 h-16 c-4 -12 -2 -26 8 -34z" fill="white" stroke={ink} strokeWidth="2" />
      <circle cx="40" cy="22" r="5" fill="oklch(0.78 0.12 230)" stroke={ink} strokeWidth="2" />
      <path d="M32 34 l-8 10 h9 M48 34 l8 10 h-9" fill="oklch(0.7 0.18 25)" stroke={ink} strokeWidth="2" />
      <path d="M36 42 q4 12 8 0" fill="oklch(0.88 0.16 90)" stroke={ink} strokeWidth="2" />
      <circle cx="14" cy="14" r="2" fill={ink} /><circle cx="66" cy="20" r="2" fill={ink} /><circle cx="64" cy="48" r="1.5" fill={ink} />
    </>
  ),
  magic: (
    <>
      <path d="M14 50 L52 12" stroke={ink} strokeWidth="4" />
      <path d="M56 4 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="oklch(0.88 0.16 90)" stroke={ink} strokeWidth="2" />
      <circle cx="30" cy="16" r="2.5" fill="oklch(0.75 0.13 310)" /><circle cx="62" cy="36" r="2.5" fill="oklch(0.75 0.13 310)" />
      <circle cx="44" cy="44" r="2" fill="white" stroke={ink} />
    </>
  ),
  silly: (
    <>
      <circle cx="40" cy="30" r="22" fill="oklch(0.88 0.16 90)" stroke={ink} strokeWidth="2" />
      <circle cx="32" cy="24" r="5" fill="white" stroke={ink} strokeWidth="2" /><circle cx="33" cy="25" r="2" fill={ink} />
      <circle cx="48" cy="24" r="5" fill="white" stroke={ink} strokeWidth="2" /><circle cx="47" cy="23" r="2" fill={ink} />
      <path d="M28 36 q12 12 24 0z" fill="white" stroke={ink} strokeWidth="2" />
      <path d="M42 40 q4 8 8 0" fill="oklch(0.7 0.18 25)" stroke={ink} strokeWidth="2" />
    </>
  ),
};

export function ThemeArt({ theme, className }: P & { theme: StoryTheme }) {
  return <Wrap className={className}>{art[theme]}</Wrap>;
}

export function OpenBookArt({ className }: P) {
  return (
    <Wrap className={className}>
      <path d="M40 18 C30 10 16 10 8 14 V50 C16 46 30 46 40 54 C50 46 64 46 72 50 V14 C64 10 50 10 40 18Z" fill="white" stroke={ink} strokeWidth="2" />
      <path d="M40 18 V54 M16 22 h16 M16 30 h16 M48 22 h16 M48 30 h16" stroke={ink} strokeWidth="2" />
    </Wrap>
  );
}

export function PathsArt({ className }: P) {
  return (
    <Wrap className={className}>
      <path d="M40 58 V34 Q40 26 24 18 M40 34 Q40 26 56 18" stroke="oklch(0.7 0.1 60)" strokeWidth="7" fill="none" />
      <path d="M40 30 V8" stroke={ink} strokeWidth="2.5" />
      <path d="M40 10 h16 l4 4 -4 4 h-16z M40 20 h-16 l-4 4 4 4 h16z" fill="oklch(0.88 0.16 90)" stroke={ink} strokeWidth="2" />
    </Wrap>
  );
}

export function SleepyScene({ className }: P) {
  return (
    <svg viewBox="0 0 160 70" className={className} aria-hidden>
      <path d="M10 64 Q80 30 150 64Z" fill="oklch(0.82 0.13 165)" />
      <circle cx="40" cy="22" r="14" fill="oklch(0.88 0.16 90)" />
      <circle cx="47" cy="17" r="12" fill="oklch(0.975 0.025 85)" />
      {[[100, 14], [124, 26], [86, 34], [140, 10]].map(([x, y]) => (
        <path key={`${x}-${y}`} d={`M${x} ${(y ?? 0) - 5} l1.5 3.5 3.5 1.5 -3.5 1.5 -1.5 3.5 -1.5 -3.5 -3.5 -1.5 3.5 -1.5z`} fill="oklch(0.88 0.16 90)" />
      ))}
      <text x="64" y="54" fontSize="12" fontWeight="700" fill={ink}>z z z</text>
    </svg>
  );
}
