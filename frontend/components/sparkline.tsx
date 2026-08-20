export function Sparkline({ values, color = "#5dffb1" }: { values: number[]; color?: string }) {
  if (!values.length) return <div className="h-10 text-xs text-mute">no trend</div>;
  const w = 160;
  const h = 40;
  const min = Math.min(...values, 0);
  const max = Math.max(...values, 100);
  const span = max - min || 1;
  const pts = values
    .map((v, i) => {
      const x = values.length === 1 ? w / 2 : (i / (values.length - 1)) * w;
      const y = h - ((v - min) / span) * (h - 4) - 2;
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="h-10 w-full" aria-hidden>
      <polyline fill="none" stroke={color} strokeWidth="2" points={pts} />
      {values.map((v, i) => {
        const x = values.length === 1 ? w / 2 : (i / (values.length - 1)) * w;
        const y = h - ((v - min) / span) * (h - 4) - 2;
        return <circle key={i} cx={x} cy={y} r="2.2" fill={color} />;
      })}
    </svg>
  );
}
