import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { login as apiLogin } from '../api';

export default function LoginPage({ onLogin }) {
  const [email,        setEmail]       = useState('');
  const [password,     setPassword]    = useState('');
  const [role,         setRole]        = useState('student');
  const [error,        setError]       = useState('');
  const [loading,      setLoading]     = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await apiLogin({ email, password });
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

          {/* Decorative math symbols */}
          <div className="auth-art-symbols" aria-hidden="true">
            <span>&#x222B;</span>
            <span>&#x03A3;</span>
            <span>&#x221E;</span>
            <span>&#x2202;</span>
            <span>&#x03C0;</span>
            <span>&#x221A;</span>
          </div>

          <div className="auth-art-copy">
            <h2>
              {role === 'teacher'
                ? 'Guide every next step.'
                : 'Practice with clarity.'}
            </h2>
            <p>
              {role === 'teacher'
                ? 'Create questions, monitor class progress, and give targeted feedback — all in one place.'
                : 'Solve problems step by step, get instant feedback, and understand exactly where you went wrong.'}
            </p>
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

          <h1>Welcome back</h1>
          <p className="auth-form-subtitle">
            No account yet?{' '}
            <Link to="/signup">Create one free</Link>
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
                autoComplete="current-password"
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: '100%', justifyContent: 'center', padding: '10px' }}
            >
              {loading ? 'Signing in...' : `Sign in as ${role}`}
            </button>
          </form>
        </div>

      </div>
    </div>
  );
}
