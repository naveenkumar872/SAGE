// Oblique projection of z = sin(x) cos(y). Build the two sets of grid lines once.
function point(u, v) {
  const z = Math.sin((u - .54) * 2.4 * Math.PI) * Math.cos((v - .18) * Math.PI);
  return [Math.round(-170 + 770 * u + 190 * v), Math.round(148 + 155 * v - 56 * u - 98 * z)];
}

function mesh(rows, columns, project) {
  return Array.from({ length: rows + 1 }, (_, i) =>
    'M' + Array.from({ length: columns + 1 }, (_, j) => project(i / rows, j / columns).join(',')).join(' ')
  ).join(' ');
}

const across = mesh(30, 96, (v, u) => point(u, v));
const along = mesh(48, 30, point);
const markers = [point(12 / 48, 9 / 30), point(36 / 48, 7 / 30), point(25 / 48, 25 / 30)];

export default function MathSurface() {
  return (
    <svg className="math-surface" viewBox="0 0 640 400" preserveAspectRatio="xMidYMin slice" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id="mesh-ink" x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="#a5f3ff"/>
          <stop offset=".55" stopColor="#7ccfff"/>
          <stop offset="1" stopColor="#639aff" stopOpacity=".08"/>
        </linearGradient>
      </defs>
      <path d={across} stroke="url(#mesh-ink)" strokeOpacity=".75"/>
      <path d={along} stroke="url(#mesh-ink)" strokeOpacity=".48"/>
      <text x="86" y="87" fill="#cdeaff">z = sin x · cos y</text>
      {markers.map(([x, y]) => (
        <g key={x} transform={`translate(${x} ${y})`}>
          <path d="M0 0v115" stroke="#bdeaff" strokeDasharray="3 5" strokeOpacity=".6"/>
          <circle r="11" fill="#9cecff" fillOpacity=".24"/>
          <circle r="5" fill="white" stroke="#8eefff" strokeWidth="2"/>
        </g>
      ))}
    </svg>
  );
}
