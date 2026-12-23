import { useState } from 'react';

export default function IntegralExample() {
  const [bound, setBound] = useState(2);
  const x = 36 + 100 * bound;
  const y = 166 - 16 * bound ** 2;
  const cube = bound ** 3;
  const answer = cube % 3 === 0 ? cube / 3 : cube + '/3';

  return (
    <section className="example" aria-label="Interactive integral example">
      <header>
        <span>Area under a curve</span>
        <span>Worked example</span>
      </header>
      <svg viewBox="0 0 380 198" role="img" aria-label={`Area under y equals x squared from zero to ${bound}`}>
        <defs>
          <pattern id="squares" width="20" height="16" x="36" y="6" patternUnits="userSpaceOnUse">
            <path d="M20 0H0V16" stroke="#d1e4f7" fill="none" />
          </pattern>
        </defs>
        <rect width="380" height="198" fill="url(#squares)" />
        <path d="M36 10V166H363" fill="none" stroke="#718499" />
        <path d={`M36 166 Q${36 + 50 * bound} 166 ${x} ${y} V166Z`} fill="#0EA5E9" opacity=".25" />
        <path d="M36 166 Q186 166 336 22" stroke="#1E429F" fill="none" strokeWidth="3" />
        <path d={`M${x} 166V${y}`} stroke="#1A56DB" strokeWidth="2" strokeDasharray="5 4" />
        <circle cx={x} cy={y} r="6" fill="#1A56DB" stroke="white" strokeWidth="2" />
        <text x="184" y="61" fontSize="21" fontFamily="var(--font-math)" fontStyle="italic" fill="#1E429F">y = x²</text>
        {[0, 1, 2, 3].map(n => <text key={n} x={36 + 100 * n} y="185" textAnchor="middle" fontSize="12" fill="#374151">{n}</text>)}
      </svg>
      <div className="example-controls">
        Upper limit
        <div role="group" aria-label="Choose upper limit">
          {[1, 2, 3].map(n => (
            <button key={n} aria-pressed={n === bound} onClick={() => setBound(n)}>{n}</button>
          ))}
        </div>
      </div>
      <div className="example-answer" aria-live="polite">
        <span>∫<sup>{bound}</sup><sub>0</sub> x² dx = {bound}³ / 3</span>
        <strong>Area = {answer}</strong>
      </div>
    </section>
  );
}
