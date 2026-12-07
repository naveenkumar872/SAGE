import { useEffect, useState } from 'react';
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import LoginPage from './pages/LoginPage';
import QuestionsPage from './pages/QuestionsPage';
import SignupPage from './pages/SignupPage';
import SolvePage from './pages/SolvePage';
import SolutionPage from './pages/SolutionPage';
import StudentDashboard from './pages/StudentDashboard';
import SubmissionReportPage from './pages/SubmissionReportPage';
import TeacherDashboard from './pages/TeacherDashboard';

/* -- Navbar ---------------------------------------------------------------- */
function Navbar({ user, onLogout }) {
  const location = useLocation();
  const navigate  = useNavigate();
  const [scrolled, setScrolled] = useState(false);

  const isHome   = location.pathname === '/';
  const isActive = (path) =>
    location.pathname === path || location.pathname.startsWith(path + '/');

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 10);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const initials = user ? user.username.slice(0, 2).toUpperCase() : null;

  return (
    <nav className={`navbar${scrolled ? ' navbar-scrolled' : ''}`}>
      <div className="navbar-inner">
        <Link to="/" className="navbar-brand">
          <div className="brand-mark">S</div>
          <span className="brand-name">SAGE</span>
        </Link>

        {user && !isHome && (
          <div className="navbar-nav">
            <Link to="/questions" className={`nav-link${isActive('/questions') || isActive('/solve') ? ' active' : ''}`}>
              Workspace
            </Link>
            {user.role === 'student' && (
              <Link to="/progress" className={`nav-link${isActive('/progress') ? ' active' : ''}`}>
                Progress
              </Link>
            )}
            {user.role === 'teacher' && (
              <Link to="/teacher" className={`nav-link${isActive('/teacher') ? ' active' : ''}`}>
                Dashboard
              </Link>
            )}
          </div>
        )}

        <div className="navbar-actions">
          {user ? (
            <>
              <div className="navbar-user-chip">
                <div className="navbar-avatar">{initials}</div>
                <span className="navbar-username">{user.username}</span>
                <span className={`role-badge ${user.role === 'teacher' ? 'role-teacher' : 'role-student'}`}>
                  {user.role}
                </span>
              </div>
              <button className="btn btn-ghost btn-sm" onClick={onLogout}>Sign out</button>
            </>
          ) : (
            <>
              <Link to="/login"  className="btn btn-ghost btn-sm">Sign in</Link>
              <Link to="/signup" className="btn btn-primary btn-sm">Get started</Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}

/* -- Protected Route ------------------------------------------------------- */
function ProtectedRoute({ children, user, requiredRole }) {
  if (!user) return <Navigate to="/login" replace />;
  if (requiredRole && user.role !== requiredRole) return <Navigate to="/" replace />;
  return children;
}

/* -- Feature icons (inline SVG) ------------------------------------------- */
const IconValidation = () => (
  <svg width="22" height="22" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8">
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0
         00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138
         3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806
         3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438
         3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z"/>
  </svg>
);

const IconRouting = () => (
  <svg width="22" height="22" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8">
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"/>
  </svg>
);

const IconFeedback = () => (
  <svg width="22" height="22" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8">
    <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
  </svg>
);

const IconVoice = () => (
  <svg width="22" height="22" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8">
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4M12 3a4 4 0 014 4v4a4 4 0 01-8 0V7a4 4 0 014-4z"/>
  </svg>
);

const IconProgress = () => (
  <svg width="22" height="22" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8">
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2
         2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2
         2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
  </svg>
);

const IconTeacher = () => (
  <svg width="22" height="22" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8">
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0
         4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4"/>
  </svg>
);

/* -- Home Page data -------------------------------------------------------- */
const features = [
  { icon: <IconValidation />, title: 'Symbolic Validation',  desc: 'Every step you write is checked against a symbolic engine — not just the final answer.' },
  { icon: <IconRouting />,    title: 'Smart Routing',        desc: 'Questions are matched to the right solving strategy automatically by topic and difficulty.' },
  { icon: <IconFeedback />,   title: 'Instant Feedback',     desc: "Know immediately whether your method is correct, with a clear explanation when it isn't." },
  { icon: <IconVoice />,      title: 'Voice Walkthroughs',   desc: 'Solution pages can read the full worked example aloud at a comfortable pace.' },
  { icon: <IconProgress />,   title: 'Progress Tracking',    desc: 'Students review every attempt. Teachers see performance signals across the class.' },
  { icon: <IconTeacher />,    title: 'Teacher Controls',     desc: 'Create questions, set difficulty, and monitor class performance from one dashboard.' },
];

const steps = [
  { n: '01', title: 'Pick a problem',       desc: "Browse the question bank and choose a topic that matches what you're studying." },
  { n: '02', title: 'Solve step by step',   desc: 'Write each step in the editor using the built-in math keyboard or LaTeX input.' },
  { n: '03', title: 'Get instant results',  desc: "Submit your answer and see exactly what's right, what's wrong, and why." },
];

/* -- Home Page ------------------------------------------------------------- */
function HomePage({ user }) {
  const navigate = useNavigate();

  const primaryCTA = user
    ? { label: user.role === 'teacher' ? 'Go to Dashboard' : 'Open Workspace', to: user.role === 'teacher' ? '/teacher' : '/questions' }
    : { label: 'Get started free', to: '/signup' };

  const secondaryCTA = user ? null : { label: 'Sign in', to: '/login' };

  return (
    <div className="home-page">

      {/* Hero */}
      <section className="home-hero">
        <div className="home-hero-inner">
          <div className="hero-eyebrow">
            <span className="hero-eyebrow-dot" />
            Symbolic AI for Guided Education
          </div>

          <h1>
            Master Mathematics,<br />
            <span className="accent">Step by Step.</span>
          </h1>

          <p className="home-hero-desc">
            SAGE combines AI-powered symbolic reasoning with step-by-step pedagogy.
            Solve problems, get instant feedback, and understand where you went wrong.
          </p>

          <div className="hero-ctas">
            <button className="btn btn-primary btn-lg" onClick={() => navigate(primaryCTA.to)}>
              {primaryCTA.label} &rarr;
            </button>
            {secondaryCTA && (
              <button className="btn btn-outline btn-lg" onClick={() => navigate(secondaryCTA.to)}>
                {secondaryCTA.label}
              </button>
            )}
          </div>

          <div className="hero-social-proof">
            <div className="social-proof-item">
              <svg width="14" height="14" fill="none" viewBox="0 0 14 14" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M2 7l3 3 7-7"/>
              </svg>
              Step-by-step validation
            </div>
            <div className="social-proof-divider" />
            <div className="social-proof-item">
              <svg width="14" height="14" fill="none" viewBox="0 0 14 14" stroke="currentColor" strokeWidth="2">
                <circle cx="7" cy="7" r="5"/>
                <path strokeLinecap="round" d="M7 4v3l2 2"/>
              </svg>
              Advanced symbolic engine
            </div>
            <div className="social-proof-divider" />
            <div className="social-proof-item">
              <svg width="14" height="14" fill="none" viewBox="0 0 14 14" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M7 1l1.5 4H13l-3.5 2.5 1.5 4L7 9l-4 2.5 1.5-4L1 5h4.5z"/>
              </svg>
              Built for exams
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="home-features-section">
        <div className="container">
          <div className="section-header">
            <span className="section-label">Platform capabilities</span>
            <h2 className="section-title">Everything you need to master mathematics</h2>
            <p className="section-subtitle">
              From symbolic checking to voice explanations — SAGE handles the whole
              learning loop so you can focus on understanding.
            </p>
          </div>
          <div className="features-grid">
            {features.map((f) => (
              <div className="feature-card" key={f.title}>
                <div className="feature-icon-wrap">{f.icon}</div>
                <h3>{f.title}</h3>
                <p>{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="home-steps-section">
        <div className="container">
          <div className="section-header">
            <span className="section-label">How it works</span>
            <h2 className="section-title">Three steps to better problem solving</h2>
          </div>
          <div className="steps-grid">
            {steps.map((s) => (
              <div className="step-item" key={s.n}>
                <div className="step-number">{s.n}</div>
                <h3>{s.title}</h3>
                <p>{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA band */}
      {!user && (
        <section className="home-cta-band">
          <h2>Ready to start practising?</h2>
          <p>
            Join students and teachers already using SAGE to sharpen their mathematical thinking.
          </p>
          <div style={{ display: 'flex', gap: 12, justifyContent: 'center', flexWrap: 'wrap' }}>
            <button className="btn btn-white btn-lg" onClick={() => navigate('/signup')}>
              Create a free account &rarr;
            </button>
            <button className="btn btn-white-outline btn-lg" onClick={() => navigate('/login')}>
              Sign in
            </button>
          </div>
        </section>
      )}

      {/* Footer */}
      <footer className="home-footer">
        <div className="home-footer-inner">
          <div className="footer-brand">
            <div className="footer-brand-mark">S</div>
            <span>SAGE</span>
          </div>
          <p>&copy; 2026 SAGE &mdash; Symbolic AI for Guided Education</p>
        </div>
      </footer>

    </div>
  );
}

/* -- App Root -------------------------------------------------------------- */
export default function App() {
  const [user, setUser] = useState(null);

  useEffect(() => {
    const stored = localStorage.getItem('user');
    if (stored) {
      try { setUser(JSON.parse(stored)); }
      catch { localStorage.removeItem('user'); localStorage.removeItem('token'); }
    }
  }, []);

  const handleLogin  = (userData) => setUser(userData);
  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
    window.location.href = '/';
  };

  return (
    <BrowserRouter>
      <Navbar user={user} onLogout={handleLogout} />
      <Routes>
        <Route path="/"       element={<HomePage user={user} />} />
        <Route path="/login"  element={user ? <Navigate to={user.role === 'teacher' ? '/teacher' : '/questions'} replace /> : <LoginPage onLogin={handleLogin} />} />
        <Route path="/signup" element={user ? <Navigate to={user.role === 'teacher' ? '/teacher' : '/questions'} replace /> : <SignupPage onLogin={handleLogin} />} />

        <Route path="/questions"   element={<ProtectedRoute user={user}><QuestionsPage /></ProtectedRoute>} />
        <Route path="/solve/:id"   element={<ProtectedRoute user={user}><SolvePage /></ProtectedRoute>} />
        <Route path="/solution/:id" element={<ProtectedRoute user={user} requiredRole="student"><SolutionPage /></ProtectedRoute>} />
        <Route path="/teacher"     element={<ProtectedRoute user={user} requiredRole="teacher"><TeacherDashboard /></ProtectedRoute>} />
        <Route path="/progress"    element={<ProtectedRoute user={user} requiredRole="student"><StudentDashboard /></ProtectedRoute>} />
        <Route path="/submission-report/:submissionId" element={<ProtectedRoute user={user} requiredRole="student"><SubmissionReportPage /></ProtectedRoute>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
