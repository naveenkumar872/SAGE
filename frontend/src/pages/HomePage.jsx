import { Link } from 'react-router-dom';
import { Brand, Icon } from '../components/Interface';
import IntegralExample from '../components/IntegralExample';
import Formula from '../components/Formula';
import Reveal from '../components/Reveal';
import { usePrefersReducedMotion } from '../hooks/usePrefersReducedMotion';

const ORBIT_PATH = 'M52 430 C-22 284 314 42 560 42 C885 42 623 486 235 520 C132 529 76 490 52 430Z';

// Keep the pointer response independent of the card's continuous CSS float.
function moveArtwork(event) {
  if (event.pointerType !== 'mouse') return;
  const hero = event.currentTarget;
  const box = hero.getBoundingClientRect();
  hero.style.setProperty('--drift-x', `${((event.clientX - box.left) / box.width - .5) * 24}px`);
  hero.style.setProperty('--drift-y', `${((event.clientY - box.top) / box.height - .5) * 16}px`);
}

function resetArtwork(event) {
  event.currentTarget.style.removeProperty('--drift-x');
  event.currentTarget.style.removeProperty('--drift-y');
}

// Each term gets its own position in the walkthrough, without splitting
// superscripts or parentheses away from the expressions they belong to.
const previewSteps = [
  { terms: ['x^2', '-', '5x', '+', '6', '=', '0'], label: 'Write in standard form' },
  { terms: ['(x-2)', '(x-3)', '=', '0'], label: 'Factor the quadratic' },
  { terms: ['x', '=', '2', 'or', 'x', '=', '3'], label: 'Set each factor to zero' },
];

function AnimatedEquation({ terms }) {
  return (
    <span className="preview-equation" role="math" aria-label={terms.join(' ')}>
      {terms.map((term, index) => (
        <span className="preview-term" key={index} aria-hidden="true" style={{ '--term': index }}>
          {term === 'or' ? term : <Formula>{term}</Formula>}
        </span>
      ))}
    </span>
  );
}

function VerificationPreview() {
  return (
    <figure className="preview-stage">
      <div className="verification-preview">
        <figcaption>
          <span><Icon name="bank" size={15}/> Algebra</span>
          <span>Worked example</span>
        </figcaption>
        <div className="preview-problem">
          <span>Solve for <em>x</em></span>
          <AnimatedEquation terms={['x^2', '+', '6', '=', '5x']}/>
        </div>
        <ol>
          {previewSteps.map(({ terms, label }, i) => (
            <li key={label} style={{ '--step': i }}>
              <span className="step-index">{i + 1}</span>
              <div>
                <AnimatedEquation terms={terms}/>
                <small>{label}</small>
              </div>
              <span className="checked" aria-label="Correct">
                <Icon name="tick" size={16}/>
              </span>
            </li>
          ))}
        </ol>
        <div className="preview-verdict">
          <span className="preview-checking" aria-hidden="true">
            <span className="checking-dots"><i/><i/><i/></span> Checking each step
          </span>
          <span className="preview-verified"><Icon name="tick" size={16}/> All three steps verified</span>
        </div>
      </div>
    </figure>
  );
}

/* ── Step showcase — correct + incorrect example ─────────────── */
function StepShowcase() {
  return (
    <div className="steps-showcase">
      <div className="step-row valid">
        <span className="step-row-num">1</span>
        <code className="step-row-expr">∫ x² dx = x³/3 + C</code>
        <span className="step-row-status">Valid ✓</span>
      </div>
      <div className="step-row valid">
        <span className="step-row-num">2</span>
        <code className="step-row-expr">Evaluate at x = 2: (2)³/3 = 8/3</code>
        <span className="step-row-status">Valid ✓</span>
      </div>
      <div className="step-row invalid">
        <span className="step-row-num">3</span>
        <code className="step-row-expr">Evaluate at x = 0: (0)³/3 = 1</code>
        <span className="step-row-status">Invalid ✗</span>
        <p className="step-row-note">0³ = 0, not 1. Check your substitution.</p>
      </div>
      <div className="step-row valid">
        <span className="step-row-num">4</span>
        <code className="step-row-expr">Result = 8/3 − 0 = 8/3</code>
        <span className="step-row-status">Valid ✓</span>
      </div>
    </div>
  );
}

/* ── Main page ───────────────────────────────────────────────── */
export default function HomePage({ user }) {
  const workspace = user?.role === 'teacher' ? '/teacher' : user ? '/questions' : '/signup';
  const reduceMotion = usePrefersReducedMotion();

  return (
    <main className="landing">

      {/* ── Hero ─────────────────────────────────────────────── */}
      <section className="hero"
        onPointerMove={reduceMotion ? undefined : moveArtwork} onPointerLeave={resetArtwork}>
        <div className="hero-art" aria-hidden="true">
          <svg className="hero-orbit" viewBox="0 0 760 570" preserveAspectRatio="none">
            <path d={ORBIT_PATH} />
            <circle className="orbit-dot" r="5" style={{ offsetPath: `path("${ORBIT_PATH}")` }}/>
          </svg>
          <span className="hero-math hero-integral">∫</span>
          <span className="hero-math hero-pi">π</span>
          <span className="hero-math hero-sum">∑</span>
          <span className="hero-math hero-equation">a² + b² = c²</span>
          <svg className="hero-math hero-cube" viewBox="0 0 100 110" fill="none">
            <path d="M50 4 94 28v50L50 104 6 78V28L50 4ZM6 28l44 26 44-26M50 54v50" />
          </svg>
          <span className="hero-particles"><i/><i/><i/></span>
        </div>
        <div className="intro container">
          <div>
            <span className="eyeline">Mathematics learning platform</span>
            <h1>Every step,<br/><em>verified.</em></h1>
            <p>
              Understand mathematics beyond the final answer. SAGE verifies your
              mathematical reasoning step by step and helps you learn from every mistake.
            </p>
            <div className="intro-actions">
              <Link className="btn btn-primary btn-lg" to={workspace}>
                {user?.role === 'teacher' ? 'Open dashboard' : 'Start solving'}
                <Icon name="arrow"/>
              </Link>
              <a className="btn btn-outline btn-lg" href="#teachers">
                Explore for teachers
              </a>
            </div>
          </div>
          <VerificationPreview/>
        </div>
      </section>

      {/* ── How it works ─────────────────────────────────────── */}
      <Reveal as="section" id="walkthrough" className="reading-band">
        <div className="container lesson">
          <div>
            <span className="eyeline">How it works</span>
            <h2>Follow the reasoning.</h2>
            <p>
              Change the upper limit in this example to see how the shaded area
              and the answer change together.
            </p>
            <ol className="method">
              <li>
                <b>01</b>
                <span>
                  <strong>Choose a question.</strong>{' '}
                  Browse by topic and difficulty, or open a class assignment.
                </span>
              </li>
              <li>
                <b>02</b>
                <span>
                  <strong>Show your work.</strong>{' '}
                  Write one equation per line using the symbol keyboard or LaTeX.
                </span>
              </li>
              <li>
                <b>03</b>
                <span>
                  <strong>Review each step.</strong>{' '}
                  See which steps are correct, read the feedback, and try again.
                </span>
              </li>
            </ol>
          </div>
          <IntegralExample/>
        </div>
      </Reveal>

      {/* ── Step verification showcase ────────────────────────── */}
      <Reveal as="section" className="steps-band">
        <div className="container">
          <div className="section-header">
            <span className="eyeline">Step-by-step verification</span>
            <h2 className="section-title">
              SAGE checks the method, not just the answer.
            </h2>
            <p style={{ color: 'var(--ink-400)', fontSize: '.93rem', marginTop: 8, maxWidth: '52ch', marginInline: 'auto' }}>
              Every line of your working is evaluated symbolically. You see
              exactly which step went wrong and why — not just a red cross on
              the final answer.
            </p>
          </div>
          <StepShowcase/>
        </div>
      </Reveal>

      {/* ── For students ─────────────────────────────────────── */}
      <Reveal as="section" className="container editorial" id="features">
        <div>
          <span className="eyeline">For students</span>
          <h2>Get more from practice.</h2>
          <p style={{ color: 'var(--ink-400)', fontSize: '.91rem', marginTop: 6 }}>
            Practice at your own pace with immediate, step-level feedback on
            every submission.
          </p>
        </div>
        <div>
          <ul className="feature-list">
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Hints when you need them.</strong>{' '}
              Ask for help on a single step without seeing the full answer.</span>
            </li>
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Voice walkthroughs.</strong>{' '}
              Listen to a worked solution in English or any of eight Indian
              regional languages.</span>
            </li>
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Progress tracking.</strong>{' '}
              Revisit submissions, compare scores across attempts and see which
              topics need more work.</span>
            </li>
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Error profiles.</strong>{' '}
              See your most common mistake types — sign errors, missing
              constants, wrong formulas — so you can target what to fix.</span>
            </li>
          </ul>
          <Link
            to={user?.role === 'student' ? '/progress' : workspace}
            style={{ display: 'inline-flex', alignItems: 'center', gap: 7, fontWeight: 600, fontSize: '.9rem', marginTop: 20, color: 'var(--color-primary)' }}
          >
            Explore SAGE <Icon name="arrow"/>
          </Link>
        </div>
      </Reveal>

      {/* ── For teachers ─────────────────────────────────────── */}
      <Reveal as="section" className="container editorial" id="teachers">
        <div>
          <span className="eyeline">For teachers</span>
          <h2>See how your class thinks.</h2>
          <p style={{ color: 'var(--ink-400)', fontSize: '.91rem', marginTop: 6 }}>
            Move beyond scores. Understand where reasoning breaks down across
            your whole class.
          </p>
        </div>
        <div>
          <ul className="feature-list">
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Set the work.</strong>{' '}
              Build a question with the symbol editor, assign it to a class with
              a start date and deadline.</span>
            </li>
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Step failure heatmap.</strong>{' '}
              See which step in a question the class fails at most — plan your
              next lesson from real data.</span>
            </li>
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Integrity signals.</strong>{' '}
              Submissions that look copied — single-step answers, sub-20 second
              completions — are flagged automatically.</span>
            </li>
            <li>
              <Icon name="tick" size={16}/>
              <span><strong style={{ color: 'var(--ink-900)' }}>Unlock requests.</strong>{' '}
              Students who are genuinely stuck can request you to unlock the
              worked solution — you approve or dismiss.</span>
            </li>
          </ul>
          <Link
            to={user ? workspace : '/signup?role=teacher'}
            style={{ display: 'inline-flex', alignItems: 'center', gap: 7, fontWeight: 600, fontSize: '.9rem', marginTop: 20, color: 'var(--color-primary)' }}
          >
            {user ? 'Open workspace' : 'Create a teacher account'} <Icon name="arrow"/>
          </Link>
        </div>
      </Reveal>

      {/* ── Final CTA ────────────────────────────────────────── */}
      {!user && (
        <Reveal as="section" className="cta-band">
          <div className="container">
            <h2>Ready to start?</h2>
            <p>
              Join students and teachers already using SAGE to build real
              mathematical understanding — one step at a time.
            </p>
            <div className="cta-actions">
              <Link className="btn btn-white btn-lg" to="/signup">
                Create a free account <Icon name="arrow"/>
              </Link>
              <Link className="btn btn-outline-white btn-lg" to="/login">
                Sign in
              </Link>
            </div>
          </div>
        </Reveal>
      )}

      {/* ── Footer ───────────────────────────────────────────── */}
      <footer className="container public-footer">
        <Brand/>
        <span>© 2026 SAGE · Symbolic AI for Guided Education</span>
        {!user && <Link to="/login">Sign in</Link>}
      </footer>

    </main>
  );
}
