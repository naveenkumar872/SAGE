import { useState } from 'react';

/* ─── Symbol data ─────────────────────────────────────────────────────────── */
const CATEGORIES = [
  {
    id: 'basic',
    label: 'Basic',
    color: '#2e3cb5',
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
    color: '#0891b2',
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
    color: '#7c3aed',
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
    color: '#b45309',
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
    color: '#be185d',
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
    color: '#065f46',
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
    color: '#1d4ed8',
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
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#f8faff' }}>

      {/* ── Header ── */}
      <div style={{
        padding: '10px 14px 8px',
        background: 'linear-gradient(135deg,#1e3a5f 0%,#2e3cb5 100%)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      }}>
        <div>
          <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.6rem', fontWeight: 800, letterSpacing: '0.1em', textTransform: 'uppercase' }}>Notation Centre</div>
          <div style={{ color: '#fff', fontSize: '0.88rem', fontWeight: 700, marginTop: 1 }}>Symbol Keyboard</div>
        </div>
        <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.65rem' }}>tap to insert</div>
      </div>

      {/* ── Quick strip (always visible) ── */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(6, 1fr)',
        gap: 4,
        padding: '8px 10px 6px',
        background: '#eef2ff',
        borderBottom: '1px solid #dde3f7',
      }}>
        {QUICK.map((s, i) => (
          <button
            key={i}
            type="button"
            onClick={e => ins(s.insert, e)}
            style={{
              background: '#fff',
              border: '1px solid #c7d0ef',
              borderRadius: 6,
              padding: '7px 2px',
              fontSize: '0.9rem',
              fontWeight: 700,
              color: '#1e293b',
              cursor: 'pointer',
              textAlign: 'center',
              lineHeight: 1,
              transition: 'background 0.1s',
            }}
            title={s.label}
          >{s.label}</button>
        ))}
      </div>

      {/* ── Category tabs (horizontal scroll, compact) ── */}
      <div style={{
        display: 'flex',
        gap: 4,
        padding: '6px 10px',
        overflowX: 'auto',
        background: '#f0f4ff',
        borderBottom: '1px solid #dde3f7',
        scrollbarWidth: 'none',
      }}>
        {CATEGORIES.map(cat => (
          <button
            key={cat.id}
            type="button"
            onClick={e => { e.preventDefault(); setActiveId(cat.id); }}
            style={{
              flexShrink: 0,
              padding: '5px 11px',
              borderRadius: 20,
              border: activeId === cat.id ? 'none' : '1px solid #c7d0ef',
              background: activeId === cat.id ? cat.color : '#fff',
              color: activeId === cat.id ? '#fff' : '#374151',
              fontSize: '0.65rem',
              fontWeight: 800,
              letterSpacing: '0.04em',
              cursor: 'pointer',
              textTransform: 'uppercase',
              transition: 'all 0.15s',
              whiteSpace: 'nowrap',
            }}
          >{cat.label}</button>
        ))}
      </div>

      {/* ── Context tools (Calculus limits / Matrix size / Fourier) ── */}
      {activeId === 'calculus' && (
        <div style={{ padding: '8px 10px', background: '#f0f9ff', borderBottom: '1px solid #bae6fd', display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
          <span style={{ fontSize: '0.62rem', color: '#0369a1', fontWeight: 800, letterSpacing: '0.08em' }}>LIMITS</span>
          <input
            type="text" value={lowerLimit} onChange={e => setLowerLimit(e.target.value)}
            placeholder="lower" title="Lower limit"
            style={{ width: 44, padding: '3px 6px', borderRadius: 5, border: '1px solid #93c5fd', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }}
          />
          <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>to</span>
          <input
            type="text" value={upperLimit} onChange={e => setUpperLimit(e.target.value)}
            placeholder="upper" title="Upper limit"
            style={{ width: 44, padding: '3px 6px', borderRadius: 5, border: '1px solid #93c5fd', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }}
          />
          {[
            { label: '∫ₐᵇ',    insert: `\\int_{${lowerLimit}}^{${upperLimit}}`,       color: '#2e3cb5' },
            { label: '[·]ₐᵇ',  insert: `\\left[\\right]_{${lowerLimit}}^{${upperLimit}}`, color: '#b45309' },
            { label: 'Σₐᵇ',    insert: `\\sum_{n=${lowerLimit}}^{${upperLimit}}`,      color: '#7c3aed' },
            { label: 'limₐ',   insert: `\\lim_{x \\to ${lowerLimit}}`,                color: '#065f46' },
          ].map((b, i) => (
            <button key={i} type="button" onClick={e => ins(b.insert, e)}
              style={{ padding: '4px 10px', borderRadius: 5, border: `1px solid ${b.color}`, background: `${b.color}18`, color: b.color, fontSize: '0.72rem', fontWeight: 800, cursor: 'pointer', whiteSpace: 'nowrap' }}>
              {b.label}
            </button>
          ))}
        </div>
      )}

      {activeId === 'matrices' && (
        <div style={{ padding: '8px 10px', background: '#fdf4ff', borderBottom: '1px solid #e9d5ff', display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
          <span style={{ fontSize: '0.62rem', color: '#7c3aed', fontWeight: 800, letterSpacing: '0.08em' }}>CUSTOM SIZE</span>
          <input type="number" min={1} max={6} value={matrixRows} onChange={e => setMatrixRows(+e.target.value)}
            style={{ width: 36, padding: '3px 6px', borderRadius: 5, border: '1px solid #c4b5fd', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }} />
          <span style={{ color: '#94a3b8' }}>×</span>
          <input type="number" min={1} max={6} value={matrixCols} onChange={e => setMatrixCols(+e.target.value)}
            style={{ width: 36, padding: '3px 6px', borderRadius: 5, border: '1px solid #c4b5fd', fontSize: '0.78rem', textAlign: 'center', background: '#fff' }} />
          <button type="button" onClick={buildMatrix}
            style={{ padding: '4px 12px', borderRadius: 5, border: '1px solid #be185d', background: '#be185d18', color: '#be185d', fontSize: '0.72rem', fontWeight: 800, cursor: 'pointer' }}>
            Insert {matrixRows}×{matrixCols}
          </button>
        </div>
      )}

      {activeId === 'transforms' && (
        <div style={{ padding: '8px 10px', background: '#fffbeb', borderBottom: '1px solid #fde68a', display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
          <span style={{ fontSize: '0.62rem', color: '#b45309', fontWeight: 800, letterSpacing: '0.08em' }}>FOURIER</span>
          <select value={fourierInterval} onChange={e => setFourierInterval(e.target.value)}
            style={{ padding: '3px 7px', borderRadius: 5, border: '1px solid #fcd34d', fontSize: '0.72rem', background: '#fff', cursor: 'pointer' }}>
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
              style={{ padding: '4px 10px', borderRadius: 5, border: '1px solid #b45309', background: '#b4530918', color: '#b45309', fontSize: '0.7rem', fontWeight: 800, cursor: 'pointer', whiteSpace: 'nowrap' }}>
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
              border: `1px solid ${activeCat.color}40`,
              borderRadius: 7,
              padding: '9px 4px',
              fontSize: '0.88rem',
              fontWeight: 700,
              color: '#1e293b',
              cursor: 'pointer',
              textAlign: 'center',
              lineHeight: 1,
              transition: 'all 0.1s',
              minWidth: 52,
              boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
            }}
            onMouseEnter={e => { e.currentTarget.style.background = `${activeCat.color}12`; e.currentTarget.style.borderColor = activeCat.color; }}
            onMouseLeave={e => { e.currentTarget.style.background = '#fff'; e.currentTarget.style.borderColor = `${activeCat.color}40`; }}
          >
            {sym.label}
          </button>
        ))}
      </div>
    </div>
  );
}
