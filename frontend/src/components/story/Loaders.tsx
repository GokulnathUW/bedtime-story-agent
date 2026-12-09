// One sheet gets crumpled: an SVG noise filter wrinkles it more and more while it
// shrinks and rounds into a ball, then the ball rocks gently until the new text arrives.
export function CrumpleLoader() {
  return (
    <div role="status" aria-live="polite" className="absolute inset-0 z-20 flex flex-col items-center justify-center rounded-[2rem] bg-night/85">
      <svg width="0" height="0" className="absolute" aria-hidden>
        <filter id="crumple" x="-20%" y="-20%" width="140%" height="140%">
          <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="3" seed="4" result="n" />
          <feDisplacementMap in="SourceGraphic" in2="n" scale="0" xChannelSelector="R" yChannelSelector="G">
            <animate attributeName="scale" values="0;30;80;130" keyTimes="0;0.3;0.7;1" dur="1.4s" fill="freeze" />
          </feDisplacementMap>
          <feDiffuseLighting in="n" surfaceScale="2" lightingColor="white" result="light">
            <feDistantLight azimuth="235" elevation="55" />
          </feDiffuseLighting>
          <feComposite in="light" in2="SourceGraphic" operator="in" result="lit" />
          <feBlend in="SourceGraphic" in2="lit" mode="multiply" />
        </filter>
      </svg>
      <div className="relative grid h-72 w-56 place-items-center">
        <div className="crumple-sheet h-72 w-56" style={{ filter: "url(#crumple)" }}>
          <div className="crumple-paper h-full w-full bg-paper p-5">
            {Array.from({ length: 10 }, (_, i) => (
              <div key={i} className="mb-4 h-2 rounded bg-ink/25" style={{ width: `${60 + ((i * 37) % 40)}%` }} />
            ))}
          </div>
        </div>
        <div className="ball-shadow absolute -bottom-2 h-3 w-16 rounded-full bg-ink" />
      </div>
      <p className="mt-6 text-2xl font-semibold text-foreground">Writing a fresh page…</p>
    </div>
  );
}

export function WritingLoader({ label }: { label: string }) {
  return (
    <div role="status" aria-live="polite" className="flex flex-col items-center gap-4 py-16 text-center">
      <div className="wiggle text-7xl">🪶</div>
      <p className="text-2xl font-semibold">{label}</p>
    </div>
  );
}
