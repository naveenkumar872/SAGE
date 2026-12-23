import { Component, lazy, Suspense, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import SignupPage from './pages/SignupPage';

import AppShell from './components/AppShell';
import { PageLoading } from './components/Interface';

const QuestionsPage = lazy(() => import('./pages/QuestionsPage'));
const SolutionPage = lazy(() => import('./pages/SolutionPage'));
const SolvePage = lazy(() => import('./pages/SolvePage'));
const StudentDashboard = lazy(() => import('./pages/StudentDashboard'));
const SubmissionReportPage = lazy(() => import('./pages/SubmissionReportPage'));
const TeacherDashboard = lazy(() => import('./pages/TeacherDashboard'));

/* -- Protected Route ------------------------------------------------------- */
function ProtectedRoute({ children, user, requiredRole }) {
  if (!user) return <Navigate to="/login" replace />;
  if (requiredRole && user.role !== requiredRole) return <Navigate to="/" replace />;
  return children;
}

/* -- App Root -------------------------------------------------------------- */
class PageBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return <main className="page"><div className="container">
      <section role="alert" className="q-empty">
        <h1>We couldn’t display this page</h1>
        <p>Reload to fetch the latest version or return to the homepage.</p>
        <button className="btn btn-primary" onClick={() => window.location.reload()}>Reload page</button>
        <a className="btn btn-ghost" href="/">Back to home</a>
      </section>
    </div></main>;
  }
}

export default function App() {
  const [user, setUser] = useState(() => {
    const stored = localStorage.getItem('user');
    if (stored) {
      try { return JSON.parse(stored); }
      catch { localStorage.removeItem('user'); localStorage.removeItem('token'); }
    }
    return null;
  });

  const handleLogin  = (userData) => setUser(userData);
  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
    window.location.href = '/';
  };

  return (
    <BrowserRouter>
      <PageBoundary>
        <AppShell user={user} onLogout={handleLogout}>
          <Suspense fallback={<PageLoading/>}>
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
          </Suspense>
        </AppShell>
      </PageBoundary>
    </BrowserRouter>
  );
}
