import ProblemStatement from '../components/ProblemStatement';
import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Icon, PageTitle } from '../components/Interface';
import { getQuestionBank, getQuestionAnswer } from '../api';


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
  const [loadFailed, setLoadFailed] = useState(false);
  const [loading,         setLoading]         = useState(true);
  const [revealedAnswers, setRevealedAnswers] = useState({});
  const [loadingAnswer,   setLoadingAnswer]   = useState(null);
  const [page,            setPage]            = useState(1);
  const [layout, setLayout] = useState('questions');
  const navigate = useNavigate();

  const user = JSON.parse(localStorage.getItem('user') || 'null');

  useEffect(() => { window.scrollTo({top: 0, behavior: "instant"}); }, [page]);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let current = true;
    setLoading(true);
    setLoadFailed(false);
    getQuestionBank().then(data => {
      if (!current) return;
      setQuestions(data);
    }).catch(err => {
      if (!current) return;
      setLoadFailed(true);
      console.error(err);
    }).finally(() => {
      if (current) setLoading(false);
    });
    return () => { current = false; };
  }, [retry]);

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

  const topics = useMemo(() => [...new Set(questions.map(q => q.topic).filter(Boolean))].sort(), [questions]);
  const matches = useMemo(() => {
    const term = search.trim().toLowerCase();
    return questions.filter(q => (topic === 'All' || q.topic === topic)
      && (!difficulty || q.difficulty === difficulty)
      && [String(q.id), q.title, q.problem_expr, q.subject, q.topic, q.unit_name].some(v => v?.toLowerCase().includes(term)));
  }, [questions, search, difficulty, topic]);
  const totalPages = Math.ceil(matches.length / PAGE_SIZE);
  const visible = matches.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <div className="page"><div className="container">
      <PageTitle section="Practice" title="Question bank"
        description={loading || loadFailed ? "Browse problems by topic and difficulty." : questions.length + " questions across " + topics.length + " topics"}>
        <button className="btn btn-primary" disabled={loading || loadFailed || !matches.length}
          onClick={() => navigate("/solve/" + matches[Math.floor(Math.random() * matches.length)].id)}>
          Pick a question <Icon name="arrow"/>
        </button>
      </PageTitle>
      <div className="library">
        <main>

            {/* Search + difficulty bar */}
            <div className="q-toolbar">
              <div className="q-search-wrap">
                <span className="q-search-icon"><Icon name="search"/></span>
                <input
                  id="question-search"
                  autoFocus={window.location.hash === "#search"}
                  className="q-search"
                  value={search}
                  type="search" onChange={e => { setSearch(e.target.value); setPage(1); }}
                  aria-label="Search all questions"
                  placeholder="Search questions…"
                />
              </div>
              <select className="topic-filter" aria-label="Topic" value={topic} onChange={e => { setTopic(e.target.value); setPage(1); }}>
                <option value="All">All topics</option>
                {topics.map(t => <option key={t}>{t}</option>)}
              </select>
              <div className="q-diff-tabs">
                {DIFFICULTIES.map(d => (
                  <button
                    aria-pressed={difficulty === d}
                    key={d || 'all'}
                    className={`q-diff-tab${difficulty === d ? ' active' : ''}`}
                    onClick={() => { setDifficulty(d); setPage(1); }}
                  >
                    {DIFF_LABEL[d]}
                  </button>
                ))}
              </div>
            </div>

            {!loading && !loadFailed && <div className="library-summary">
              <span role="status">{matches.length ? ((page - 1) * PAGE_SIZE + 1) + "–" + Math.min(page * PAGE_SIZE, matches.length) + " of " + matches.length : "0"} results</span>
              <div role="group" aria-label="View">
                {["questions","list"].map(view => <button key={view} aria-label={view === "list" ? "List view" : "Grid view"} className="icon-btn" aria-pressed={layout === view} onClick={() => setLayout(view)}><Icon name={view}/></button>)}
              </div>
            </div>}
            {loading ? (
              <div className="q-grid">
                {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
              </div>
            ) : loadFailed ? (
              <div className="q-empty" role="alert">
                <h3>Questions could not be loaded</h3>
                <button className="btn btn-outline btn-sm" onClick={() => setRetry(n => n + 1)}>Try again</button>
              </div>
            ) : visible.length === 0 ? (
              <div className="q-empty">
                <div className="q-empty-icon">&#x222B;</div>
                <h3>No questions found</h3>
                <p>Try another topic or search term.</p>
                <button className="btn btn-outline btn-sm" onClick={() => {
                  setSearch(""); setTopic("All"); setDifficulty(""); setPage(1);
                }}>Clear filters</button>
              </div>
            ) : (
              <>
                <div className={"q-grid " + layout}>
                  {visible.map((q, i) => (
                    <div
                      key={q.id}
                      className="q-card"
                      style={{ animationDelay: `${i * 0.04}s`, cursor: 'pointer' }}
                      onClick={() => navigate(`/solve/${q.id}`)}
                    >
                      <div className="q-card-top">
                        <div>
                          <h3 className="q-card-title"><button onClick={e => {
                            e.stopPropagation(); navigate("/solve/" + q.id);
                          }}>{q.title}</button></h3>
                          {q.subject !== q.topic && <span className="q-card-subject">{q.subject}</span>}
                        </div>
                        <div className="question-id"><DiffBadge level={q.difficulty} /><small>#{q.id}</small></div>
                      </div>

                      <div className="q-problem-block"><ProblemStatement value={q.problem_expr}/></div>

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
                          <div className="q-answer-value"><ProblemStatement value={revealedAnswers[q.id]}/></div>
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
                            aria-current={page === p ? "page" : undefined}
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
