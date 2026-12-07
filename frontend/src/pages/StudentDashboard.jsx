import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  deleteSubmission, getStudentDashboard,
  getClasses, joinClass,
  getAssignments, getAssignment,
  getStudentErrorProfile,
  getAssignmentLeaderboard,
} from '../api';

/* -- Mastery bar ----------------------------------------------------------- */
function MasteryBar({ topic, value }) {
  const color = value > 80 ? 'var(--color-success)' : value > 50 ? 'var(--color-warning)' : 'var(--color-danger)';
  return (
    <div className="dash-mastery-row">
      <div className="dash-mastery-label">{topic}</div>
      <div className="dash-mastery-track">
        <div className="dash-mastery-fill" style={{ width: `${value}%`, background: color }} />
      </div>
      <span className="dash-mastery-pct" style={{ color }}>{value}%</span>
    </div>
  );
}

/* -- Status badge for assignment ------------------------------------------ */
function StatusBadge({ status }) {
  const map = { active: 'badge-green', upcoming: 'badge-yellow', closed: 'badge-gray' };
  return <span className={`badge ${map[status] || 'badge-gray'}`}>{status}</span>;
}

/* -- Countdown timer ------------------------------------------------------- */
function Countdown({ targetDate, label }) {
  const calc = () => {
    const diff = new Date(targetDate) - Date.now();
    if (diff <= 0) return null;
    const totalSec = Math.floor(diff / 1000);
    const d = Math.floor(totalSec / 86400);
    const h = Math.floor((totalSec % 86400) / 3600);
    const m = Math.floor((totalSec % 3600) / 60);
    const s = totalSec % 60;
    return { d, h, m, s, totalSec };
  };

  const [time, setTime] = useState(calc);

  useEffect(() => {
    const id = setInterval(() => setTime(calc()), 1000);
    return () => clearInterval(id);
  }, [targetDate]);

  if (!time) return (
    <div className="countdown expired">
      <span className="countdown-label">{label} — Expired</span>
    </div>
  );

  return (
    <div className="countdown">
      <span className="countdown-label">{label}</span>
      <div className="countdown-digits">
        {time.d > 0 && (
          <div className="countdown-unit">
            <span className="countdown-num">{String(time.d).padStart(2, '0')}</span>
            <span className="countdown-unit-label">d</span>
          </div>
        )}
        <div className="countdown-unit">
          <span className="countdown-num">{String(time.h).padStart(2, '0')}</span>
          <span className="countdown-unit-label">h</span>
        </div>
        <div className="countdown-unit">
          <span className="countdown-num">{String(time.m).padStart(2, '0')}</span>
          <span className="countdown-unit-label">m</span>
        </div>
        <div className="countdown-unit">
          <span className="countdown-num">{String(time.s).padStart(2, '0')}</span>
          <span className="countdown-unit-label">s</span>
        </div>
      </div>
    </div>
  );
}

/* -- Main component -------------------------------------------------------- */
export default function StudentDashboard() {
  const navigate = useNavigate();

  /* Progress tab */
  const [dashboard,  setDashboard]  = useState(null);
  const [loading,    setLoading]    = useState(true);
  const [deletingId, setDeletingId] = useState(null);

  /* Tab */
  const [tab, setTab] = useState('progress');

  /* Classes tab */
  const [classes,      setClasses]      = useState([]);
  const [classLoading, setClassLoading] = useState(false);
  const [joinCode,     setJoinCode]     = useState('');
  const [joinError,    setJoinError]    = useState('');
  const [joinSuccess,  setJoinSuccess]  = useState('');
  const [joining,      setJoining]      = useState(false);

  /* Assignments tab */
  const [assignments,   setAssignments]   = useState([]);
  const [assignLoading, setAssignLoading] = useState(false);
  const [openAssign,    setOpenAssign]    = useState(null);   // expanded detail
  const [detailLoading, setDetailLoading] = useState(false);

  /* Leaderboard */
  const [leaderboards,     setLeaderboards]     = useState({});   // { [aid]: data | 'loading' }
  const [openLeaderboardId,setOpenLeaderboardId]= useState(null);

  /* Error profile */
  const [errorProfile,     setErrorProfile]     = useState(null);
  const [errorProfileLoaded, setErrorProfileLoaded] = useState(false);

  /* ── Load on mount ── */
  useEffect(() => { loadDashboard(); }, []);

  /* ── Load error profile once on progress tab ── */
  useEffect(() => {
    if (tab === 'progress' && !errorProfileLoaded) {
      getStudentErrorProfile()
        .then(data => { setErrorProfile(data); setErrorProfileLoaded(true); })
        .catch(err => console.error(err));
    }
  }, [tab, errorProfileLoaded]);

  const loadDashboard = async () => {
    setLoading(true);
    try { const data = await getStudentDashboard(); setDashboard(data); }
    catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  /* ── Load on tab switch ── */
  useEffect(() => {
    if (tab === 'classes')     loadClasses();
    if (tab === 'assignments') { loadClasses(); loadAssignments(); }
  }, [tab]);

  const loadClasses = async () => {
    setClassLoading(true);
    try { const data = await getClasses(); setClasses(data.classes || []); }
    catch (err) { console.error(err); }
    finally { setClassLoading(false); }
  };

  const loadAssignments = async () => {
    setAssignLoading(true);
    try { const data = await getAssignments(); setAssignments(data.assignments || []); }
    catch (err) { console.error(err); }
    finally { setAssignLoading(false); }
  };

  /* ── Handlers ── */
  const handleDelete = async (id) => {
    if (!window.confirm('Delete this submission?')) return;
    setDeletingId(id);
    try { await deleteSubmission(id); await loadDashboard(); }
    catch (err) { alert(err.message || 'Failed to delete'); }
    finally { setDeletingId(null); }
  };

  const handleJoinClass = async (e) => {
    e.preventDefault();
    setJoinError(''); setJoinSuccess('');
    if (!joinCode.trim()) { setJoinError('Enter a join code.'); return; }
    setJoining(true);
    try {
      const data = await joinClass({ join_code: joinCode.trim().toUpperCase() });
      setJoinSuccess(`Joined "${data.class.name}" successfully!`);
      setJoinCode('');
      loadClasses();
    } catch (err) { setJoinError(err.message); }
    finally { setJoining(false); }
  };

  const handleOpenAssign = async (id) => {
    if (openAssign?.id === id) { setOpenAssign(null); return; }
    setDetailLoading(true);
    try { const data = await getAssignment(id); setOpenAssign(data.assignment); }
    catch (err) { console.error(err); }
    finally { setDetailLoading(false); }
  };

  const handleToggleLeaderboard = async (aid) => {
    if (openLeaderboardId === aid) { setOpenLeaderboardId(null); return; }
    setOpenLeaderboardId(aid);
    if (leaderboards[aid] && leaderboards[aid] !== 'loading') return;
    setLeaderboards(prev => ({ ...prev, [aid]: 'loading' }));
    try {
      const data = await getAssignmentLeaderboard(aid);
      setLeaderboards(prev => ({ ...prev, [aid]: data }));
    } catch (err) {
      setLeaderboards(prev => ({ ...prev, [aid]: null }));
    }
  };

  /* ── Loading ── */
  if (loading) return (
    <div className="page"><div className="container">
      <div className="solve-loading"><div className="solve-spinner" /></div>
    </div></div>
  );
  if (!dashboard) return null;

  const ov          = dashboard.overview;
  const xpInLevel   = ov.xp % 1000;
  const xpPct       = Math.round(xpInLevel / 10);
  const masteryKeys = Object.keys(dashboard.mastery || {});

  return (
    <div className="page" style={{ padding: '28px 0 64px' }}>
      <div className="container">

        {/* ── Page header ── */}
        <div className="dash-page-header">
          <div>
            <span className="section-label">My Dashboard</span>
            <h1 style={{ marginTop: 4 }}>
              Level {ov.level}&nbsp;
              <span style={{ color: 'var(--teal-600)' }}>Engineer</span>
            </h1>
            <p style={{ marginTop: 6, color: 'var(--ink-400)' }}>
              Tracking performance across {masteryKeys.length} topic{masteryKeys.length !== 1 ? 's' : ''}.
            </p>
          </div>
          <div className="dash-xp-card">
            <div className="dash-xp-top">
              <span className="dash-xp-label">XP this level</span>
              <span className="dash-xp-total">{ov.xp} total XP</span>
            </div>
            <div className="dash-xp-track">
              <div className="dash-xp-fill" style={{ width: `${xpPct}%` }} />
            </div>
            <div className="dash-xp-sub">{xpInLevel} / 1000 XP to next level</div>
          </div>
        </div>

        {/* ── Stats strip ── */}
        <div className="dash-stats-strip">
          <div className="dash-stat">
            <span className="dash-stat-value">{ov.total_submissions}</span>
            <span className="dash-stat-label">Submissions</span>
          </div>
          <div className="dash-stat-div" />
          <div className="dash-stat">
            <span className="dash-stat-value" style={{ color: 'var(--color-success)' }}>{ov.correct_submissions}</span>
            <span className="dash-stat-label">Correct</span>
          </div>
          <div className="dash-stat-div" />
          <div className="dash-stat">
            <span className="dash-stat-value" style={{ color: 'var(--teal-600)' }}>{ov.accuracy}%</span>
            <span className="dash-stat-label">Accuracy</span>
          </div>
          <div className="dash-stat-div" />
          <div className="dash-stat">
            <span className="dash-stat-value">{ov.avg_score}%</span>
            <span className="dash-stat-label">Avg Score</span>
          </div>
        </div>

        {/* ── Tab bar ── */}
        <div className="tchr-tabs" style={{ marginBottom: 24 }}>
          {[
            { key: 'progress',    label: 'My Progress' },
            { key: 'classes',     label: 'My Classes' },
            { key: 'assignments', label: 'My Assignments' },
          ].map(t => (
            <button
              key={t.key}
              className={`tchr-tab${tab === t.key ? ' active' : ''}`}
              onClick={() => setTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* ════════ TAB: PROGRESS ════════ */}
        {tab === 'progress' && (
          <div className="dash-layout">

            <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              {/* Questions attempted */}
              <div className="solve-panel">
                <div className="solve-panel-header">
                  <span className="solve-panel-title">Questions Attempted</span>
                  <span className="solve-panel-meta">{dashboard.question_stats.length} questions</span>
                </div>
                <div style={{ overflowX: 'auto' }}>
                  {dashboard.question_stats.length === 0 ? (
                    <div className="dash-empty">
                      <div className="dash-empty-icon">&#x222B;</div>
                      <p>No questions attempted yet.</p>
                      <button className="btn btn-primary btn-sm" onClick={() => navigate('/questions')}>Browse Questions</button>
                    </div>
                  ) : (
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Question</th>
                          <th>Attempts</th>
                          <th>Best Score</th>
                          <th>Progress</th>
                          <th>Status</th>
                          <th style={{ textAlign: 'right' }}>Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {dashboard.question_stats.map(q => (
                          <tr key={q.question_id}>
                            <td style={{ fontWeight: 600, color: 'var(--ink-900)' }}>{q.question_title}</td>
                            <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.88rem' }}>{q.attempts}</td>
                            <td style={{ fontWeight: 700, color: 'var(--teal-600)' }}>{Math.round(q.best_score)}%</td>
                            <td>
                              {/* Sparkline — one bar per attempt, height = score */}
                              <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 20 }}>
                                {(q.scores_over_attempts || []).slice(-8).map((score, i) => (
                                  <div
                                    key={i}
                                    title={`Attempt ${i + 1}: ${Math.round(score)}%`}
                                    style={{
                                      width: 6,
                                      height: Math.max(3, Math.round((score / 100) * 20)),
                                      borderRadius: 2,
                                      flexShrink: 0,
                                      background: score >= 80
                                        ? 'var(--color-success)'
                                        : score >= 50
                                        ? 'var(--color-warning)'
                                        : 'var(--color-danger)',
                                    }}
                                  />
                                ))}
                              </div>
                            </td>
                            <td>
                              <span className={`badge ${q.solved ? 'badge-green' : 'badge-yellow'}`}>
                                {q.solved ? 'Solved' : 'In Progress'}
                              </span>
                            </td>
                            <td style={{ textAlign: 'right' }}>
                              <button className="btn btn-outline btn-sm" onClick={() => navigate(`/solve/${q.question_id}`)}>
                                {q.solved ? 'Retry' : 'Solve'}
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>

              {/* Mastery */}
              {masteryKeys.length > 0 && (
                <div className="solve-panel">
                  <div className="solve-panel-header">
                    <span className="solve-panel-title">Topic Mastery</span>
                    <span className="solve-panel-meta">{masteryKeys.length} topics</span>
                  </div>
                  <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
                    {masteryKeys.map(k => <MasteryBar key={k} topic={k} value={dashboard.mastery[k]} />)}
                  </div>
                </div>
              )}

              {/* Common Mistakes */}
              {errorProfile && errorProfile.total_errors > 0 && (
                <div className="solve-panel">
                  <div className="solve-panel-header">
                    <span className="solve-panel-title">Common Mistakes</span>
                    <span className="solve-panel-meta">{errorProfile.total_errors} error{errorProfile.total_errors !== 1 ? 's' : ''} classified</span>
                  </div>
                  <div style={{ padding: 16 }}>
                    {/* Top mistake highlight */}
                    {errorProfile.top_mistake && (
                      <div className="error-profile-top">
                        <div className="error-profile-top-label">Most frequent mistake</div>
                        <div className="error-profile-top-name">{errorProfile.top_mistake.label}</div>
                        <div className="error-profile-top-desc">{errorProfile.top_mistake.description}</div>
                        <div className="error-profile-top-count">
                          {errorProfile.top_mistake.count} time{errorProfile.top_mistake.count !== 1 ? 's' : ''} &nbsp;&mdash;&nbsp; {errorProfile.top_mistake.percentage}% of all errors
                        </div>
                      </div>
                    )}
                    {/* Full breakdown */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 14 }}>
                      {errorProfile.profile.map((e, i) => (
                        <div key={e.error_type} className="error-profile-row">
                          <div className="error-profile-rank">{i + 1}</div>
                          <div style={{ flex: 1, minWidth: 0 }}>
                            <div className="error-profile-name">{e.label}</div>
                            <div className="error-profile-bar-track">
                              <div
                                className="error-profile-bar-fill"
                                style={{ width: `${e.percentage}%` }}
                              />
                            </div>
                          </div>
                          <div className="error-profile-pct">{e.count}×</div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Recent submissions */}
            <aside>
              <div className="solve-panel" style={{ position: 'sticky', top: 88 }}>
                <div className="solve-panel-header">
                  <span className="solve-panel-title">Recent Submissions</span>
                  <span className="solve-panel-meta">{dashboard.recent_submissions.length}</span>
                </div>
                <div className="dash-recent-list">
                  {dashboard.recent_submissions.length === 0 ? (
                    <div className="dash-empty">
                      <div className="dash-empty-icon">&#x1F4CB;</div>
                      <p>No submissions yet.</p>
                    </div>
                  ) : dashboard.recent_submissions.map(s => (
                    <div key={s.id} className="dash-sub-card">
                      <div className="dash-sub-top">
                        <span className="dash-sub-title">{s.question_title}</span>
                        <span className="dash-sub-score" style={{ color: s.is_correct ? 'var(--color-success)' : 'var(--color-danger)' }}>
                          {Math.round(s.score)}%
                        </span>
                      </div>
                      <div className="dash-sub-bottom">
                        <span className="dash-sub-date">
                          {new Date(s.submitted_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}
                        </span>
                        <div style={{ display: 'flex', gap: 6 }}>
                          <button className="btn btn-outline btn-sm" style={{ padding: '4px 10px', fontSize: '0.75rem' }}
                            onClick={() => navigate(`/submission-report/${s.id}`)}>Report</button>
                          <button className="btn btn-ghost btn-sm" style={{ padding: '4px 8px', fontSize: '0.75rem', color: 'var(--color-danger)' }}
                            onClick={() => handleDelete(s.id)} disabled={deletingId === s.id}>
                            {deletingId === s.id ? '...' : '×'}
                          </button>
                        </div>
                      </div>
                      <div className="dash-sub-bar">
                        <div className="dash-sub-bar-fill" style={{ width: `${s.score}%`, background: s.is_correct ? 'var(--color-success)' : 'var(--color-danger)' }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </aside>
          </div>
        )}

        {/* ════════ TAB: CLASSES ════════ */}
        {tab === 'classes' && (
          <div className="tchr-create-layout">

            {/* Join a class */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">Join a Class</span>
              </div>
              <div style={{ padding: 20 }}>
                {joinError   && <div className="auth-error" style={{ marginBottom: 12 }}>{joinError}</div>}
                {joinSuccess && <div className="tchr-success">{joinSuccess}</div>}
                <form onSubmit={handleJoinClass} style={{ display: 'flex', gap: 10 }}>
                  <input
                    value={joinCode}
                    onChange={e => setJoinCode(e.target.value.toUpperCase())}
                    placeholder="Enter 6-character code (e.g. ABC123)"
                    maxLength={8}
                    style={{ flex: 1, fontFamily: 'var(--font-mono)', letterSpacing: '0.08em', textTransform: 'uppercase' }}
                  />
                  <button type="submit" className="btn btn-primary btn-sm" disabled={joining} style={{ flexShrink: 0 }}>
                    {joining ? 'Joining...' : 'Join'}
                  </button>
                </form>
                <p style={{ fontSize: '0.8rem', color: 'var(--ink-400)', marginTop: 10 }}>
                  Ask your teacher for the class join code.
                </p>
              </div>

              {/* My classes list */}
              <div className="solve-panel-header" style={{ borderTop: '1px solid var(--border-light)' }}>
                <span className="solve-panel-title">My Classes</span>
                <span className="solve-panel-meta">{classes.length}</span>
              </div>
              <div style={{ padding: 12, display: 'flex', flexDirection: 'column', gap: 10 }}>
                {classLoading ? (
                  <p style={{ fontSize: '0.88rem', color: 'var(--ink-400)', padding: 8 }}>Loading...</p>
                ) : classes.length === 0 ? (
                  <div className="dash-empty" style={{ minHeight: 100 }}>
                    <p>You haven't joined any classes yet.</p>
                  </div>
                ) : classes.map(cls => (
                  <div key={cls.id} className="tchr-class-card">
                    <div className="tchr-class-info">
                      <span className="tchr-class-name">{cls.name}</span>
                      <span className="tchr-class-meta">
                        {cls.member_count} member{cls.member_count !== 1 ? 's' : ''}
                        {cls.teacher_name ? ` · ${cls.teacher_name}` : ''}
                      </span>
                    </div>
                    <button
                      className="btn btn-outline btn-sm"
                      onClick={() => { setTab('assignments'); }}
                    >
                      View Assignments
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {/* Info panel */}
            <div className="solve-panel" style={{ alignSelf: 'start' }}>
              <div className="solve-panel-header">
                <span className="solve-panel-title">How Classes Work</span>
              </div>
              <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
                {[
                  { n: '1', text: 'Get a 6-character join code from your teacher.' },
                  { n: '2', text: 'Enter it above to join the class.' },
                  { n: '3', text: 'Your teacher assigns questions with deadlines.' },
                  { n: '4', text: 'You can only submit answers during the assignment window.' },
                ].map(item => (
                  <div key={item.n} style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                    <div className="sol-step-num" style={{ flexShrink: 0 }}>{item.n}</div>
                    <p style={{ fontSize: '0.88rem', color: 'var(--ink-600)', margin: 0, lineHeight: 1.6 }}>{item.text}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ════════ TAB: ASSIGNMENTS ════════ */}
        {tab === 'assignments' && (
          <div>
            {assignLoading ? (
              <div className="solve-loading"><div className="solve-spinner" /></div>
            ) : assignments.length === 0 ? (
              <div className="dash-empty" style={{ minHeight: 280, border: '1px solid var(--border-light)', borderRadius: 'var(--radius-lg)', background: 'var(--surface-white)' }}>
                <div className="dash-empty-icon">&#x1F4DD;</div>
                <p>No assignments yet.</p>
                <p style={{ fontSize: '0.82rem' }}>Join a class first to see assignments from your teacher.</p>
                <button className="btn btn-primary btn-sm" style={{ marginTop: 8 }} onClick={() => setTab('classes')}>
                  Join a Class
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {assignments.map(a => (
                  <div key={a.id} className="solve-panel">
                    {/* Assignment header row */}
                    <div
                      className="stud-assign-header"
                      onClick={() => handleOpenAssign(a.id)}
                    >
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
                          <span style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--ink-900)' }}>{a.title}</span>
                          <StatusBadge status={a.status} />
                        </div>
                        <div style={{ fontSize: '0.78rem', color: 'var(--ink-400)', display: 'flex', gap: 16, flexWrap: 'wrap' }}>
                          <span>{a.question_count} question{a.question_count !== 1 ? 's' : ''}</span>
                          {a.due_date && (
                            <span>Due {new Date(a.due_date).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })}</span>
                          )}
                          {a.status === 'closed' && <span style={{ color: 'var(--color-danger)' }}>Closed</span>}
                          {a.status === 'upcoming' && a.start_date && (
                            <span style={{ color: 'var(--color-warning)' }}>
                              Opens {new Date(a.start_date).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}
                            </span>
                          )}
                        </div>
                        {/* Countdown timers */}
                        {a.status === 'active' && a.due_date && (
                          <Countdown targetDate={a.due_date} label="Closes in" />
                        )}
                        {a.status === 'upcoming' && a.start_date && (
                          <Countdown targetDate={a.start_date} label="Opens in" />
                        )}
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0 }}>
                        {a.status === 'active' && (
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={e => { e.stopPropagation(); handleOpenAssign(a.id); }}
                          >
                            {detailLoading && openAssign?.id !== a.id ? 'Loading...' : 'View Questions'}
                          </button>
                        )}
                        {a.leaderboard_enabled && (
                          <button
                            className={`btn btn-sm${openLeaderboardId === a.id ? ' btn-secondary' : ' btn-outline'}`}
                            onClick={e => { e.stopPropagation(); handleToggleLeaderboard(a.id); }}
                          >
                            {openLeaderboardId === a.id ? 'Hide Board' : '&#x1F3C6; Leaderboard'}
                          </button>
                        )}
                        <span style={{ color: 'var(--ink-300)', fontSize: '1.1rem' }}>
                          {openAssign?.id === a.id ? '▲' : '▼'}
                        </span>
                      </div>
                    </div>

                    {/* Expanded question list */}
                    {openAssign?.id === a.id && (
                      <div className="stud-assign-body">
                        {detailLoading ? (
                          <p style={{ fontSize: '0.88rem', color: 'var(--ink-400)', padding: '12px 16px' }}>Loading questions...</p>
                        ) : (openAssign.questions || []).length === 0 ? (
                          <p style={{ fontSize: '0.88rem', color: 'var(--ink-400)', padding: '12px 16px' }}>No questions in this assignment.</p>
                        ) : (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: 0 }}>
                            {openAssign.questions.map((q, i) => {
                              const sub = q.my_submission;
                              return (
                                <div key={q.id} className="stud-assign-question">
                                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
                                    <div className="sol-step-num" style={{ flexShrink: 0 }}>{i + 1}</div>
                                    <div style={{ minWidth: 0 }}>
                                      <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--ink-900)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{q.title}</div>
                                      <div style={{ fontSize: '0.75rem', color: 'var(--ink-400)' }}>{q.topic} · {q.difficulty}</div>
                                    </div>
                                  </div>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
                                    {sub?.id ? (
                                      <>
                                        <span className={`badge ${sub.is_correct ? 'badge-green' : 'badge-red'}`}>
                                          {sub.is_correct ? 'Correct' : `${Math.round(sub.score)}%`}
                                        </span>
                                        <button className="btn btn-outline btn-sm" onClick={() => navigate(`/solve/${q.id}`)}>Retry</button>
                                      </>
                                    ) : (
                                      <button
                                        className="btn btn-primary btn-sm"
                                        disabled={a.status !== 'active'}
                                        onClick={() => navigate(`/solve/${q.id}`)}
                                      >
                                        {a.status === 'active' ? 'Solve' : 'Locked'}
                                      </button>
                                    )}
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Leaderboard panel */}
                    {openLeaderboardId === a.id && (
                      <div className="stud-assign-body">
                        {leaderboards[a.id] === 'loading' ? (
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '12px 16px' }}>
                            <div className="solve-spinner" style={{ width: 16, height: 16 }} />
                            <span style={{ fontSize: '0.84rem', color: 'var(--ink-400)' }}>Loading leaderboard...</span>
                          </div>
                        ) : !leaderboards[a.id] ? (
                          <p style={{ padding: '12px 16px', fontSize: '0.84rem', color: 'var(--ink-400)' }}>Leaderboard not available.</p>
                        ) : (
                          <div style={{ padding: '14px 16px' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                              <span style={{ fontSize: '0.78rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em', color: 'var(--ink-400)' }}>
                                Top {leaderboards[a.id].leaderboard.length} of {leaderboards[a.id].total_participants} students
                              </span>
                              {leaderboards[a.id].my_rank && (
                                <span className="badge badge-teal">Your rank: #{leaderboards[a.id].my_rank}</span>
                              )}
                            </div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                              {leaderboards[a.id].leaderboard.map(row => {
                                const isMe = row.student_id === JSON.parse(localStorage.getItem('user') || '{}')?.id;
                                return (
                                  <div key={row.student_id} className={`leaderboard-row${isMe ? ' me' : ''}`}>
                                    <span className="leaderboard-rank">
                                      {row.rank === 1 ? '🥇' : row.rank === 2 ? '🥈' : row.rank === 3 ? '🥉' : `#${row.rank}`}
                                    </span>
                                    <span className="leaderboard-name">{isMe ? `${row.username} (you)` : row.username}</span>
                                    <div style={{ marginLeft: 'auto', display: 'flex', gap: 12, alignItems: 'center' }}>
                                      <span style={{ fontSize: '0.78rem', color: 'var(--ink-400)' }}>
                                        {row.questions_correct}/{row.total_questions} correct
                                      </span>
                                      <span className="leaderboard-score">{row.avg_score}%</span>
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
