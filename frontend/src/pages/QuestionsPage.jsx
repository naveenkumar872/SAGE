import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getQuestions, getQuestionAnswer } from '../api';

const TOPICS = [
  'All',
  'Matrices',
  'Differential Equations',
  'Functions of Several Variables',
  'Multiple Integrals',
  'Vector Calculus',
  'Fourier Series',
  'Fourier Transforms',
  'Laplace Transforms',
  'Inverse Laplace Transforms',
  'Z-Transforms',
  'Probability',
  'Random Variables',
  'Design of Experiments',
  'Hypothesis Testing',
];

const DIFFICULTIES = ['', 'easy', 'medium', 'hard'];
const DIFF_LABEL   = { '': 'All', easy: 'Easy', medium: 'Medium', hard: 'Hard' };
const PAGE_SIZE    = 20;

function DiffBadge({ level }) {
  const map = { easy: 'badge-green', medium: 'badge-yellow', hard: 'badge-red' };
  return (
    <span className={`badge ${map[level] || 'badge-gray'}`}>
      {level || 'unknown'}
    </span>
  );
}

function SkeletonCard() {
  return (
    <div className="q-card">
      <div className="q-card-top">
        <div className="skel skel-text" style={{ width: '60%' }} />
        <div className="skel skel-pill" />
      </div>
      <div className="skel skel-block" style={{ marginTop: 14 }} />
      <div className="skel skel-block" style={{ marginTop: 6, width: '75%' }} />
      <div style={{ display: 'flex', gap: 6, marginTop: 14 }}>
        <div className="skel skel-pill" />
        <div className="skel skel-pill" />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 16 }}>
        <div className="skel" style={{ height: 36, borderRadius: 8 }} />
        <div className="skel" style={{ height: 36, borderRadius: 8 }} />
      </div>
    </div>
  );
}

export default function QuestionsPage() {
  const [questions,       setQuestions]       = useState([]);
  const [difficulty,      setDifficulty]      = useState('');
  const [topic,           setTopic]           = useState('All');
  const [search,          setSearch]          = useState('');
  const [loading,         setLoading]         = useState(true);
  const [revealedAnswers, setRevealedAnswers] = useState({});
  const [loadingAnswer,   setLoadingAnswer]   = useState(null);
  const [page,            setPage]            = useState(1);
  const [totalPages,      setTotalPages]      = useState(1);
  const [total,           setTotal]           = useState(0);
  const navigate = useNavigate();

  const user = JSON.parse(localStorage.getItem('user') || 'null');

  useEffect(() => { setPage(1); }, [difficulty, topic]);
  useEffect(() => { loadQuestions(); }, [difficulty, topic, page]);

  const loadQuestions = async () => {
    setLoading(true);
    try {
      const data = await getQuestions(difficulty, topic, page, PAGE_SIZE);
      setQuestions(data.questions);
      setTotalPages(data.pages);
      setTotal(data.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRevealAnswer = async (e, qId) => {
    e.stopPropagation();
    if (revealedAnswers[qId]) {
      setRevealedAnswers(prev => { const n = { ...prev }; delete n[qId]; return n; });
      return;
    }
    setLoadingAnswer(qId);
    try {
      const data = await getQuestionAnswer(qId);
      setRevealedAnswers(prev => ({ ...prev, [qId]: data.correct_answer || 'Unable to compute for this problem type.' }));
    } catch (err) {
      setRevealedAnswers(prev => ({ ...prev, [qId]: 'Error: ' + err.message }));
    } finally {
      setLoadingAnswer(null);
    }
  };

  const visible = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return questions;
    return questions.filter(q =>
      [q.title, q.problem_expr, q.subject, q.topic, q.unit_name]
        .filter(Boolean)
        .some(v => v.toLowerCase().includes(term))
    );
  }, [questions, search]);

  return (
    <div className="page" style={{ padding: '32px 0 64px' }}>
      <div className="container">

        {/* ── Page header ── */}
        <div className="q-page-header">
          <div>
            <span className="section-label">Workspace</span>
            <h1 style={{ marginTop: 4 }}>Question Bank</h1>
            <p style={{ marginTop: 6 }}>
              Browse {total} questions across all topics. AI validates every step.
            </p>
          </div>
          <div className="q-header-stats">
            <div className="q-stat">
              <span className="q-stat-value">{total}</span>
              <span className="q-stat-label">Questions</span>
            </div>
            <div className="q-stat-divider" />
            <div className="q-stat">
              <span className="q-stat-value">{TOPICS.length - 1}</span>
              <span className="q-stat-label">Topics</span>
            </div>
            <div className="q-stat-divider" />
            <div className="q-stat">
              <span className="q-stat-value" style={{ color: 'var(--teal-600)' }}>AI</span>
              <span className="q-stat-label">SymPy Engine</span>
            </div>
          </div>
        </div>

        <div className="q-layout">

          {/* ── Sidebar ── */}
          <aside className="q-sidebar">
            <div className="card" style={{ padding: 0, overflow: 'hidden', position: 'sticky', top: 88 }}>
              <div className="q-sidebar-heading">Topics</div>
              <nav className="q-topic-nav">
                {TOPICS.map(t => (
                  <button
                    key={t}
                    className={`q-topic-btn${topic === t ? ' active' : ''}`}
                    onClick={() => setTopic(t)}
                  >
                    {t}
                  </button>
                ))}
              </nav>
            </div>
          </aside>

          {/* ── Main content ── */}
          <main>

            {/* Search + difficulty bar */}
            <div className="q-toolbar">
              <div className="q-search-wrap">
                <svg className="q-search-icon" width="16" height="16" fill="none" viewBox="0 0 16 16">
                  <circle cx="7" cy="7" r="4.5" stroke="currentColor" strokeWidth="1.5"/>
                  <path d="M10.5 10.5L14 14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
                </svg>
                <input
                  className="q-search"
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  placeholder="Search by title, topic, or expression..."
                />
              </div>
              <div className="q-diff-tabs">
                {DIFFICULTIES.map(d => (
                  <button
                    key={d || 'all'}
                    className={`q-diff-tab${difficulty === d ? ' active' : ''}`}
                    onClick={() => setDifficulty(d)}
                  >
                    {DIFF_LABEL[d]}
                  </button>
                ))}
              </div>
            </div>

            {/* Cards */}
            {loading ? (
              <div className="q-grid">
                {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
              </div>
            ) : visible.length === 0 ? (
              <div className="q-empty">
                <div className="q-empty-icon">&#x222B;</div>
                <h3>No questions found</h3>
                <p>Try adjusting your filters or search term.</p>
              </div>
            ) : (
              <>
                <div className="q-grid">
                  {visible.map((q, i) => (
                    <div
                      key={q.id}
                      className="q-card"
                      style={{ animationDelay: `${i * 0.04}s`, cursor: 'pointer' }}
                      onClick={() => navigate(`/solve/${q.id}`)}
                    >
                      <div className="q-card-top">
                        <div>
                          <h3 className="q-card-title">{q.title}</h3>
                          <span className="q-card-subject">{q.subject}</span>
                        </div>
                        <DiffBadge level={q.difficulty} />
                      </div>

                      <div className="q-problem-block">
                        {q.problem_expr}
                      </div>

                      {q.problem_image && (
                        <img
                          src={q.problem_image}
                          alt="Expression"
                          className="q-problem-img"
                        />
                      )}

                      <div className="q-chips">
                        {q.topic    && <span className="badge badge-teal">{q.topic}</span>}
                        {q.unit_name && <span className="badge badge-gray">{q.unit_name}</span>}
                      </div>

                      {/* Student actions */}
                      {user?.role === 'student' && (
                        <div
                          className="q-actions"
                          onClick={e => e.stopPropagation()}
                        >
                          <button
                            className="btn btn-primary btn-sm"
                            style={{ flex: 1, justifyContent: 'center' }}
                            onClick={() => navigate(`/solve/${q.id}`)}
                          >
                            Solve
                          </button>
                          <button
                            className="btn btn-outline btn-sm"
                            style={{ flex: 1, justifyContent: 'center' }}
                            onClick={() => navigate(`/solution/${q.id}`)}
                          >
                            See Solution
                          </button>
                        </div>
                      )}

                      {/* Teacher actions */}
                      {user?.role === 'teacher' && (
                        <div
                          className="q-actions"
                          onClick={e => e.stopPropagation()}
                        >
                          <button
                            className={`btn btn-sm${revealedAnswers[q.id] ? ' btn-secondary' : ' btn-outline'}`}
                            style={{ flex: 1, justifyContent: 'center' }}
                            onClick={e => handleRevealAnswer(e, q.id)}
                            disabled={loadingAnswer === q.id}
                          >
                            {loadingAnswer === q.id
                              ? 'Computing...'
                              : revealedAnswers[q.id]
                              ? 'Hide Answer'
                              : 'Reveal Answer'}
                          </button>
                        </div>
                      )}

                      {revealedAnswers[q.id] && (
                        <div className="q-answer-reveal" onClick={e => e.stopPropagation()}>
                          <span className="q-answer-label">Answer</span>
                          <code className="q-answer-value">{revealedAnswers[q.id]}</code>
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="q-pagination">
                    <button
                      className="btn btn-outline btn-sm"
                      onClick={() => setPage(p => Math.max(1, p - 1))}
                      disabled={page === 1}
                    >
                      ← Prev
                    </button>

                    {Array.from({ length: totalPages }, (_, i) => i + 1)
                      .filter(p => p === 1 || p === totalPages || Math.abs(p - page) <= 2)
                      .map((p, idx, arr) => (
                        <span key={p} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                          {idx > 0 && arr[idx - 1] !== p - 1 && (
                            <span className="q-pag-ellipsis">…</span>
                          )}
                          <button
                            className={`q-pag-btn${page === p ? ' active' : ''}`}
                            onClick={() => setPage(p)}
                          >
                            {p}
                          </button>
                        </span>
                      ))}

                    <button
                      className="btn btn-outline btn-sm"
                      onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                      disabled={page === totalPages}
                    >
                      Next →
                    </button>
                  </div>
                )}
              </>
            )}
          </main>
        </div>
      </div>
    </div>
  );
}
