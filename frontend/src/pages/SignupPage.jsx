import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { signup as apiSignup } from '../api';

const perks = [
  { icon: '&#x2713;', text: 'Step-by-step symbolic validation' },
  { icon: '&#x2713;', text: 'Instant feedback on every answer' },
  { icon: '&#x2713;', text: 'Voice walkthrough on solutions' },
  { icon: '&#x2713;', text: 'Progress tracking across topics' },
];

export default function SignupPage({ onLogin }) {
  const [username, setUsername] = useState('');
  const [email,    setEmail]    = useState('');
  const [password, setPassword] = useState('');
  const [role,     setRole]     = useState('student');
  const [error,    setError]    = useState('');
  const [loading,  setLoading]  = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await apiSignup({ username, email, password, role });
      localStorage.setItem('token', data.token);
      localStorage.setItem('user', JSON.stringify(data.user));
      onLogin(data.user);
      navigate(data.user.role === 'teacher' ? '/teacher' : '/questions');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-split">

        {/* ── Left panel ── */}
        <div className="auth-art-panel">
          <div className="auth-art-logo">
            <div className="auth-art-logo-mark">S</div>
            <span>SAGE</span>
          </div>

          {/* Decorative symbols */}
          <div className="auth-art-symbols" aria-hidden="true">
            <span>&#x03B1;</span>
            <span>&#x03B2;</span>
            <span>&#x03BB;</span>
            <span>&#x03BC;</span>
            <span>&#x03B8;</span>
            <span>&#x03C9;</span>
          </div>

          <div className="auth-art-copy">
            <h2>
              {role === 'teacher'
                ? 'Build better practice for your class.'
                : 'Start solving with confidence.'}
            </h2>
            <p>
              {role === 'teacher'
                ? 'Set questions, review every submission, and track progress for your whole class.'
                : 'Join SAGE and practise mathematics step by step with instant AI-powered feedback.'}
            </p>

            {/* Perks list — student only */}
            {role === 'student' && (
              <ul className="auth-art-perks">
                {perks.map((p) => (
                  <li key={p.text}>
                    <span dangerouslySetInnerHTML={{ __html: p.icon }} />
                    {p.text}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* ── Right form panel ── */}
        <div className="auth-form-panel">
          <div style={{ marginBottom: 16 }}>
            <Link to="/" className="auth-back-btn">
              <svg width="16" height="16" fill="none" viewBox="0 0 16 16">
                <path d="M10 12L6 8l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              Back to home
            </Link>
          </div>

          <h1>Create your account</h1>
          <p className="auth-form-subtitle">
            Already have one?{' '}
            <Link to="/login">Sign in</Link>
          </p>

          {/* Role switcher */}
          <div className="auth-role-switch">
            <button
              type="button"
              className={`auth-role-btn${role === 'student' ? ' active' : ''}`}
              onClick={() => setRole('student')}
            >
              Student
            </button>
            <button
              type="button"
              className={`auth-role-btn${role === 'teacher' ? ' active' : ''}`}
              onClick={() => setRole('teacher')}
            >
              Teacher
            </button>
          </div>

          {error && <div className="auth-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="auth-input-stack">
              <input
                type="text"
                placeholder="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoComplete="username"
              />
              <input
                type="email"
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
              />
              <input
                type="password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="new-password"
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: '100%', justifyContent: 'center', padding: '10px', marginBottom: 12 }}
            >
              {loading ? 'Creating account...' : `Create ${role} account`}
            </button>

            <p className="auth-terms">
              By signing up you agree to our{' '}
              <span style={{ color: 'var(--teal-600)', fontWeight: 600 }}>Terms of Service</span>{' '}
              and{' '}
              <span style={{ color: 'var(--teal-600)', fontWeight: 600 }}>Privacy Policy</span>.
            </p>
          </form>
        </div>

      </div>
    </div>
  );
}
