import { useState } from 'react';

/* ─── Symbol data ─────────────────────────────────────────────────────────── */
const CATEGORIES = [
  {
    id: 'basic',
    label: 'Basic',
    symbols: [
      { label: 'x²',  insert: '^{2}' },
      { label: 'xⁿ',  insert: '^{}' },
      { label: 'x/y', insert: '\\frac{}{}' },
      { label: '√',   insert: '\\sqrt{}' },
      { label: 'ⁿ√',  insert: '\\sqrt[n]{}' },
      { label: '|x|', insert: '\\left|\\right|' },
      { label: 'π',   insert: '\\pi' },
      { label: 'e',   insert: 'e' },
      { label: '∞',   insert: '\\infty' },
      { label: '±',   insert: '\\pm' },
      { label: '≠',   insert: '\\neq ' },
      { label: '≤',   insert: '\\leq ' },
      { label: '≥',   insert: '\\geq ' },
      { label: '→',   insert: '\\to ' },
      { label: '⇒',   insert: '\\Rightarrow ' },
      { label: 'log', insert: '\\log' },
      { label: 'ln',  insert: '\\ln' },
      { label: '+C',  insert: '+C' },
    ],
  },
  {
    id: 'calculus',
    label: 'Calculus',
    symbols: [
      { label: '∫',       insert: '\\int' },
      { label: '∫ₐᵇ',    insert: '\\int_{a}^{b}' },
      { label: '∬',       insert: '\\iint' },
      { label: '∭',       insert: '\\iiint' },
      { label: 'd/dx',    insert: '\\frac{d}{dx}' },
      { label: 'd²/dx²',  insert: '\\frac{d^{2}}{dx^{2}}' },
      { label: '∂/∂x',    insert: '\\frac{\\partial}{\\partial x}' },
      { label: '∂²',      insert: '\\frac{\\partial^{2}}{\\partial x^{2}}' },
      { label: '∇',       insert: '\\nabla' },
      { label: 'lim',     insert: '\\lim_{x \\to }' },
      { label: 'x→∞',     insert: '\\lim_{x \\to \\infty}' },
      { label: 'Σ',       insert: '\\sum_{n=0}^{\\infty}' },
      { label: '∏',       insert: '\\prod_{n=1}^{\\infty}' },
      { label: 'dx',      insert: '\\,dx' },
      { label: 'dy',      insert: '\\,dy' },
      { label: 'dt',      insert: '\\,dt' },
    ],
  },
  {
    id: 'trig',
    label: 'Trig',
    symbols: [
      { label: 'sin',     insert: '\\sin' },
      { label: 'cos',     insert: '\\cos' },
      { label: 'tan',     insert: '\\tan' },
      { label: 'sec',     insert: '\\sec' },
      { label: 'csc',     insert: '\\csc' },
      { label: 'cot',     insert: '\\cot' },
      { label: 'sin²',    insert: '\\sin^{2}' },
      { label: 'cos²',    insert: '\\cos^{2}' },
      { label: 'arcsin',  insert: '\\arcsin' },
      { label: 'arccos',  insert: '\\arccos' },
      { label: 'arctan',  insert: '\\arctan' },
      { label: 'sinh',    insert: '\\sinh' },
      { label: 'cosh',    insert: '\\cosh' },
      { label: 'tanh',    insert: '\\tanh' },
    ],
  },
  {
    id: 'transforms',
    label: 'Transforms',
    symbols: [
      { label: 'ℒ',       insert: '\\mathcal{L}\\{\\}' },
      { label: 'ℒ⁻¹',    insert: '\\mathcal{L}^{-1}\\{\\}' },
      { label: 'ℱ',       insert: '\\mathcal{F}\\{\\}' },
      { label: '𝒵',       insert: '\\mathcal{Z}\\{\\}' },
      { label: 'a₀',      insert: 'a_{0}' },
      { label: 'aₙ',      insert: 'a_{n}' },
      { label: 'bₙ',      insert: 'b_{n}' },
      { label: 'cos nx',  insert: '\\cos nx' },
      { label: 'sin nx',  insert: '\\sin nx' },
      { label: 'δ(t)',    insert: '\\delta(t)' },
      { label: 'u(t)',    insert: 'u(t)' },
      { label: 'e^st',    insert: 'e^{st}' },
    ],
  },
  {
    id: 'matrices',
    label: 'Matrices',
    symbols: [
      { label: '2×2',    insert: '\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}' },
      { label: '3×3',    insert: '\\begin{pmatrix} a & b & c \\\\ d & e & f \\\\ g & h & i \\end{pmatrix}' },
      { label: 'det',    insert: '\\det\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}' },
      { label: 'Aᵀ',    insert: '^{T}' },
      { label: 'A⁻¹',   insert: '^{-1}' },
      { label: 'λ',     insert: '\\lambda' },
      { label: 'I',     insert: 'I' },
      { label: 'rank',  insert: '\\operatorname{rank}' },
      { label: '·',     insert: '\\cdot' },
      { label: '×',     insert: '\\times' },
    ],
  },
  {
    id: 'greek',
    label: 'Greek',
    symbols: [
      { label: 'α',  insert: '\\alpha' },
      { label: 'β',  insert: '\\beta' },
      { label: 'γ',  insert: '\\gamma' },
      { label: 'δ',  insert: '\\delta' },
      { label: 'ε',  insert: '\\epsilon' },
      { label: 'ζ',  insert: '\\zeta' },
      { label: 'η',  insert: '\\eta' },
      { label: 'θ',  insert: '\\theta' },
      { label: 'λ',  insert: '\\lambda' },
      { label: 'μ',  insert: '\\mu' },
      { label: 'ρ',  insert: '\\rho' },
      { label: 'σ',  insert: '\\sigma' },
      { label: 'φ',  insert: '\\phi' },
      { label: 'ω',  insert: '\\omega' },
      { label: 'Δ',  insert: '\\Delta' },
      { label: 'Σ',  insert: '\\Sigma' },
      { label: 'Ω',  insert: '\\Omega' },
      { label: 'Π',  insert: '\\Pi' },
    ],
  },
  {
    id: 'stats',
    label: 'Stats',
    symbols: [
      { label: 'P(X)',   insert: 'P(X)' },
      { label: 'E(X)',   insert: 'E(X)' },
      { label: 'Var',    insert: '\\operatorname{Var}(X)' },
      { label: 'μ',      insert: '\\mu' },
      { label: 'σ',      insert: '\\sigma' },
      { label: 'σ²',     insert: '\\sigma^{2}' },
      { label: 'χ²',     insert: '\\chi^{2}' },
      { label: 'n!',     insert: 'n!' },
      { label: 'ⁿCᵣ',   insert: '\\binom{n}{r}' },
      { label: 'x̄',     insert: '\\bar{x}' },
    ],
  },
];

/* Quick-access symbols always shown at top */
const QUICK = [
  { label: '=',   insert: '=' },
  { label: '+',   insert: '+' },
  { label: '−',   insert: '-' },
  { label: '×',   insert: '\\times' },
  { label: '÷',   insert: '\\div' },
  { label: '(',   insert: '(' },
  { label: ')',   insert: ')' },
  { label: 'x²',  insert: '^{2}' },
  { label: '√',   insert: '\\sqrt{}' },
  { label: 'π',   insert: '\\pi' },
  { label: '∞',   insert: '\\infty' },
  { label: '∫',   insert: '\\int' },
];

/* Fourier quick-inserts (shown when Transforms is active) */
const FOURIER_CONFIGS = {
  '0_2pi':     { lower: '0',      upper: '2\\pi', label: '(0, 2π)' },
  'neg_pi_pi': { lower: '-\\pi',  upper: '\\pi',  label: '(-π, π)' },
};

export default function MathKeyboard({ onInsert }) {
  const [activeId,       setActiveId]       = useState('basic');
  const [lowerLimit,     setLowerLimit]     = useState('0');
  const [upperLimit,     setUpperLimit]     = useState('\\infty');
  const [matrixRows,     setMatrixRows]     = useState(2);
  const [matrixCols,     setMatrixCols]     = useState(2);
  const [fourierInterval,setFourierInterval]= useState('neg_pi_pi');

  const fi = FOURIER_CONFIGS[fourierInterval];

  const activeCat = CATEGORIES.find(c => c.id === activeId);

  const ins = (latex, e) => {
    if (e) e.preventDefault();
    onInsert(latex);
  };

  const buildMatrix = (e) => {
    e.preventDefault();
    const r = Math.max(1, Math.min(6, matrixRows));
    const c = Math.max(1, Math.min(6, matrixCols));
    const letters = 'abcdefghijklmnopqrstuvwxyz';
    const rows = Array.from({ length: r }, (_, ri) =>
      Array.from({ length: c }, (_, ci) => letters[(ri * c + ci) % 26]).join(' & ')
    );
    onInsert(`\\begin{pmatrix} ${rows.join(' \\\\\\ ')} \\end{pmatrix}`);
  };

  return (
    <div className="symbol-pad" style={{ display: 'flex', flexDirection: 'column', height: '100%', background: 'var(--surface-page)' }}>

      {/* ── Quick strip (always visible) ── */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(6, 1fr)',
        gap: 4,
        padding: '8px 10px 6px',
        background: 'var(--surface-page)',
        borderBottom: '1px solid var(--border-light)',
      }}>
        {QUICK.map((s, i) => (
          <button
            key={i}
            type="button"
            onClick={e => ins(s.insert, e)}
            style={{
              background: '#fff',
              border: '1px solid var(--border-light)',
              borderRadius: 6,
              padding: '7px 2px',
              fontSize: '0.9rem',
              fontWeight: 700,
              color: 'var(--ink-900)',
              cursor: 'pointer',
              textAlign: 'center',
              lineHeight: 1,
              transition: 'background 0.1s',
            }}
            title={s.label}
          >{s.label}</button>
        ))}
      </div>

      {/* ── Category tabs ── */}
      <div style={{
        display: 'flex',
        gap: 4,
        padding: '6px 10px',
        flexWrap: 'wrap',
        background: 'var(--surface-page)',
        borderBottom: '1px solid var(--border-light)',
      }}>
        {CATEGORIES.map(cat => (
          <button
            key={cat.id}
            aria-pressed={activeId === cat.id}
            type="button"
            onClick={e => { e.preventDefault(); setActiveId(cat.id); }}
            style={{
              flexShrink: 0,
              padding: '6px 9px',
              borderRadius: 20,
              border: activeId === cat.id ? 'none' : '1px solid var(--border-light)',
              background: activeId === cat.id ? 'var(--color-primary-dark)' : '#fff',
              color: activeId === cat.id ? '#fff' : 'var(--ink-700)',
              fontSize: '0.75rem',
              fontWeight: 600,
              letterSpacing: '0.04em',
              cursor: 'pointer',
              transition: 'all 0.15s',
              whiteSpace: 'nowrap',
            }}
          >{cat.label}</button>
        ))}
      </div>

      {/* ── Context tools (Calculus limits / Matrix size / Fourier) ── */}
      {activeId === 'calculus' && (
        <div className="symbol-tools">
          <strong>LIMITS</strong>
          <input
            type="text" value={lowerLimit} onChange={e => setLowerLimit(e.target.value)}
            placeholder="lower" title="Lower limit"
            style={{ width: 44, padding: '3px 6px', borderRadius: 5, border: '1px solid var(--border-medium)', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }}
          />
          <span style={{ color: 'var(--ink-400)', fontSize: '0.75rem' }}>to</span>
          <input
            type="text" value={upperLimit} onChange={e => setUpperLimit(e.target.value)}
            placeholder="upper" title="Upper limit"
            style={{ width: 44, padding: '3px 6px', borderRadius: 5, border: '1px solid var(--border-medium)', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }}
          />
          {[
            { label: '∫ₐᵇ',    insert: `\\int_{${lowerLimit}}^{${upperLimit}}` },
            { label: '[·]ₐᵇ',  insert: `\\left[\\right]_{${lowerLimit}}^{${upperLimit}}` },
            { label: 'Σₐᵇ',    insert: `\\sum_{n=${lowerLimit}}^{${upperLimit}}` },
            { label: 'limₐ',   insert: `\\lim_{x \\to ${lowerLimit}}` },
          ].map((b, i) => (
            <button key={i} type="button" onClick={e => ins(b.insert, e)}
              className="symbol-tool">
              {b.label}
            </button>
          ))}
        </div>
      )}

      {activeId === 'matrices' && (
        <div className="symbol-tools">
          <strong>CUSTOM SIZE</strong>
          <input type="number" min={1} max={6} aria-label="Matrix rows" value={matrixRows} onChange={e => setMatrixRows(+e.target.value)}
            style={{ width: 36, padding: '3px 6px', borderRadius: 5, border: '1px solid var(--border-medium)', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }} />
          <span style={{ color: 'var(--ink-400)' }}>×</span>
          <input type="number" min={1} max={6} aria-label="Matrix columns" value={matrixCols} onChange={e => setMatrixCols(+e.target.value)}
            style={{ width: 36, padding: '3px 6px', borderRadius: 5, border: '1px solid var(--border-medium)', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }} />
          <button type="button" onClick={buildMatrix}
            className="symbol-tool">
            Insert {matrixRows}×{matrixCols}
          </button>
        </div>
      )}

      {activeId === 'transforms' && (
        <div className="symbol-tools">
          <strong>FOURIER</strong>
          <select aria-label="Fourier interval" value={fourierInterval} onChange={e => setFourierInterval(e.target.value)}
            style={{ padding: '3px 7px', borderRadius: 5, border: '1px solid var(--border-medium)', fontSize: '0.72rem', background: '#fff', cursor: 'pointer' }}>
            <option value="neg_pi_pi">(-π, π)</option>
            <option value="0_2pi">(0, 2π)</option>
          </select>
          {[
            { label: 'a₀',        insert: `a_0 = \\frac{1}{\\pi}\\int_{${fi.lower}}^{${fi.upper}} f(x)\\,dx` },
            { label: 'aₙ',        insert: `a_n = \\frac{1}{\\pi}\\int_{${fi.lower}}^{${fi.upper}} f(x)\\cos nx\\,dx` },
            { label: 'bₙ',        insert: `b_n = \\frac{1}{\\pi}\\int_{${fi.lower}}^{${fi.upper}} f(x)\\sin nx\\,dx` },
            { label: 'f(x) series', insert: `f(x) = \\frac{a_0}{2} + \\sum_{n=1}^{\\infty}\\left(a_n \\cos nx + b_n \\sin nx\\right)` },
            { label: 'IBP',       insert: `\\int u\\,dv = uv - \\int v\\,du` },
          ].map((b, i) => (
            <button key={i} type="button" onClick={e => ins(b.insert, e)}
              className="symbol-tool">
              {b.label}
            </button>
          ))}
        </div>
      )}

      {/* ── Main symbol grid ── */}
      <div style={{
        flex: 1,
        padding: '8px 10px 10px',
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(52px, 1fr))',
        gap: 5,
        alignContent: 'start',
        overflowY: 'auto',
        maxHeight: 220,
      }}>
        {activeCat && activeCat.symbols.map((sym, i) => (
          <button
            key={i}
            type="button"
            onClick={e => ins(sym.insert, e)}
            title={sym.label}
            style={{
              background: '#fff',
              border: '1px solid var(--border-medium)',
              borderRadius: 7,
              padding: '9px 4px',
              fontSize: '0.88rem',
              fontWeight: 700,
              color: 'var(--ink-900)',
              cursor: 'pointer',
              textAlign: 'center',
              lineHeight: 1,
              transition: 'all 0.1s',
              minWidth: 52,
              fontFamily: 'var(--font-mono)',
            }}


          >
            {sym.label}
          </button>
        ))}
      </div>
    </div>
  );
}
