import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { login, signup } from '../api';
import { Brand, Icon } from './Interface';
import MathSurface from './MathSurface';
import '../auth.css';

const COPY = {
  student: {
    headline: <>Learn at your pace,<br/><em>one step at a time.</em></>,
    description: 'Work through problems, get hints when you’re stuck and see how your reasoning improves with practice.',
  },
  teacher: {
    headline: <>See how your<br/><em>students think.</em></>,
    description: 'Create assignments, review each step of your students’ work and spot the mistakes your class has in common.',
  },
};

export default function AuthForm({ register = false, onLogin }) {
  const [params] = useSearchParams();
  const [role,    setRole]    = useState(() => params.get('role') === 'teacher' ? 'teacher' : 'student');
  const [visible, setVisible] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');
  const navigate = useNavigate();
  const copy = COPY[role];

  async function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    setLoading(true);
    setError('');
    try {
      const data = register
        ? await signup({ ...fields, role })
        : await login(fields);
      if (!register && data.user.role !== role) {
        setError(`This account is registered as a ${data.user.role}. Select ${data.user.role} to sign in.`);
        return;
      }
      localStorage.setItem('token', data.token);
      localStorage.setItem('user', JSON.stringify(data.user));
      onLogin(data.user);
      navigate(data.user.role === 'teacher' ? '/teacher' : '/questions');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="access">
      <section className="access-copy">
        <header>
          <Brand/>
          <Link className="access-home" to="/"><Icon name="arrow" size={16}/>Back to home</Link>
        </header>
        <div className="access-intro">
          <span className="eyeline">{role} workspace</span>
          <h2>{copy.headline}</h2>
          <p>{copy.description}</p>
        </div>
        <MathSurface/>
      </section>

      <section className="access-body">
        <div className="access-content">
          <h1>{register ? 'Create your account' : 'Welcome back'}</h1>
          <p>{register ? 'Choose your role to get started with SAGE.' : 'Sign in to continue to your SAGE workspace.'}</p>

          <form onSubmit={submit} aria-busy={loading}>
            <fieldset>
              <legend>Account type</legend>
              <div className="auth-role-switch">
                {['student', 'teacher'].map(r => (
                  <button
                    key={r}
                    type="button"
                    aria-pressed={r === role}
                    onClick={() => { setRole(r); setError(''); }}
                    disabled={loading}
                    className="auth-role-btn"
                  >
                    <Icon name={r === 'student' ? 'bank' : 'classes'}/>
                    {r === 'student' ? 'Student' : 'Teacher'}
                  </button>
                ))}
              </div>
            </fieldset>

            {register && (
              <div>
                <label htmlFor="username">Username</label>
                <div className="auth-input">
                  <Icon name="user"/>
                  <input id="username" name="username" type="text" autoComplete="username"
                    required pattern=".*\S.*" title="Enter a username" placeholder="Choose a username"/>
                </div>
              </div>
            )}

            <div>
              <label htmlFor="email">Email address</label>
              <div className="auth-input">
                <Icon name="mail"/>
                <input id="email" name="email" type="email" autoComplete="email" required placeholder="you@example.com"/>
              </div>
            </div>

            <div>
              <label htmlFor="password">Password</label>
              <div className="auth-input">
                <Icon name="lock"/>
                <input id="password" name="password" type={visible ? 'text' : 'password'}
                  autoComplete={register ? 'new-password' : 'current-password'} required
                  placeholder={register ? 'Create a password' : 'Enter your password'}/>
                <button type="button" className="icon-btn" onClick={() => setVisible(v => !v)}
                  aria-label={visible ? 'Hide password' : 'Show password'}>
                  <Icon name={visible ? 'eyeOff' : 'eye'}/>
                </button>
              </div>
            </div>

            {error && <div className="auth-error" role="alert">{error}</div>}

            <button className="btn btn-primary btn-lg" disabled={loading}>
              {loading
                ? <><span className="auth-spinner"/> Please wait…</>
                : <>{register ? `Create ${role} account` : `Sign in as ${role}`}<Icon name="arrow"/></>
              }
            </button>

            {register && (
              <p className="auth-terms">
                By signing up you agree to our Terms of Service and Privacy Policy.
              </p>
            )}
          </form>

          <p className="access-switch">
            {register ? 'Already have an account? ' : 'New to SAGE? '}
            <Link to={`${register ? '/login' : '/signup'}${role === 'teacher' ? '?role=teacher' : ''}`}>
              {register ? 'Sign in' : 'Create an account'}
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}
