import { Icon, PageLoading } from '../components/Interface';
import ProblemStatement from '../components/ProblemStatement';
import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getQuestionSolution, requestSolutionUnlock, getUnlockStatus } from '../api';
import { mathExprToSpeech, pauseSpeech, resumeSpeech, speak, stopSpeech } from '../utils/mathSpeech';
import '../mathlive';

/* ── Helpers ── */
function splitWorkedStep(step) {
  const text = String(step || '').trim();
  if (text.length <= 90) return [text];
  let remaining = text;
  const lines = [];
  const firstColon = remaining.indexOf(':');
  if (firstColon > 0 && firstColon < 42) {
    lines.push(remaining.slice(0, firstColon + 1).trim());
    remaining = remaining.slice(firstColon + 1).trim();
  }
  remaining = remaining
    .replace(/;\s*(?=at\b)/gi, '\n')
    .replace(/,\s*(?=at\b)/gi, '\n')
    .replace(/\s*(⇒|=>|->)\s*/g, '\n$1 ');
  return lines.concat(remaining.split('\n').map(l => l.trim()).filter(Boolean));
}

function explainWorkedStep(step, index) {
  const text = String(step || '').toLowerCase();
  if (/\bn\(s\)|sample space|total/.test(text))
    return 'This identifies all equally likely outcomes — the denominator of the probability.';
  if (/\bn\(a\)|favourable|favorable|kings|queens|aces|even outcomes|odd outcomes/.test(text))
    return 'This counts only outcomes that satisfy the event — the numerator.';
  if (/p\(a\)|probability formula|n\(a\)\s*\/\s*n\(s\)/.test(text))
    return 'Favorable outcomes over total outcomes — the basic probability rule.';
  if (/simplify|final answer|=/.test(text) && /\d+\s*\/\s*\d+/.test(text))
    return 'The fraction is reduced to its simplest exact form — the final probability.';
  if (/formula|definition/.test(text))
    return 'The standard formula is stated before substitution so the derivation is grounded.';
  if (/substitute|replace/.test(text))
    return 'Given values are placed into the formula before simplifying.';
  if (/integration by parts|integrate|∫|integral/.test(text))
    return 'The integration step transforms the expression into a simpler form.';
  if (/boundary|limit|at x=|evaluate/.test(text))
    return 'Limits are applied carefully so the definite expression becomes a concrete value.';
  return index === 0
    ? 'This sets up the main quantity we need to compute.'
    : 'This transforms the previous line toward the final answer.';
}

export default function SolutionPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [showNotes, setShowNotes] = useState(true);
  const [data,     setData]     = useState(null);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState('');
  const [locked,   setLocked]   = useState(false);   // solution gate
  const [unlockStatus,  setUnlockStatus]  = useState(null);  // null | 'pending' | 'approved' | 'dismissed'
  const [unlockNote,    setUnlockNote]    = useState('');
  const [requesting,    setRequesting]    = useState(false);
  const [requestDone,   setRequestDone]   = useState(false);
  const [requestError,  setRequestError]  = useState('');
  const [speaking, setSpeaking] = useState(false);
  const [paused,   setPaused]   = useState(false);
  const [voiceLang,    setVoiceLang]    = useState('en-IN');
  const [voiceSpeaker, setVoiceSpeaker] = useState('ritu');
  const [voicePace,    setVoicePace]    = useState(1.0);

  useEffect(() => {
    let mounted = true;
    getQuestionSolution(id)
      .then(sol => { if (mounted) setData(sol); })
      .catch(err => {
        if (!mounted) return;
        // Backend returns "solution_locked" as the detail when gate is active
        if (err.message === 'solution_locked') {
          setLocked(true);
          // Check if student already has a pending/approved request
          getUnlockStatus(id)
            .then(d => setUnlockStatus(d.status))
            .catch(() => {});
        } else {
          setError(err.message || 'Could not load the solution.');
        }
      })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; stopSpeech(); };
  }, [id]);

  const voiceText = useMemo(() => {
    if (!data) return '';
    const problem = data.question?.problem_expr ? `The problem is ${mathExprToSpeech(data.question.problem_expr)}.` : '';
    const steps   = (data.steps || []).map((s, i) => `Step ${i + 1}. ${mathExprToSpeech(s)}.`).join(' ');
    const answer  = data.correct_answer ? `The final answer is ${mathExprToSpeech(data.correct_answer)}.` : '';
    return [data.voice_script || data.explanation, problem, steps, answer].filter(Boolean).join(' ');
  }, [data]);

  const handlePlay = () => {
    if (paused) { resumeSpeech(); setSpeaking(true); setPaused(false); return; }
    if (!voiceText) return;
    setSpeaking(true); setPaused(false);
    speak(voiceText, {
      language: voiceLang, speaker: voiceSpeaker, pace: voicePace,
      onEnd:   () => { setSpeaking(false); setPaused(false); },
      onError: () => { setSpeaking(false); setPaused(false); },
    });
  };
  const handlePause = () => { pauseSpeech(); setSpeaking(false); setPaused(true); };
  const handleStop  = () => { stopSpeech(); setSpeaking(false); setPaused(false); };

  /* ── States ── */
  if (loading) return <PageLoading/>;

  /* ── Solution Gate — not attempted yet ── */
  if (locked) {
    const handleRequest = async (e) => {
      e.preventDefault();
      setRequesting(true); setRequestError('');
      try {
        await requestSolutionUnlock(id, { note: unlockNote.trim() || null });
        setUnlockStatus('pending');
        setRequestDone(true);
      } catch (err) {
        setRequestError(err.message || 'Failed to send request.');
      } finally {
        setRequesting(false);
      }
    };

    return (
      <div className="page">
        <div className="container">
          <div style={{ marginBottom: 20 }}>
            <button className="btn btn-outline btn-sm" onClick={() => navigate('/questions')}>
              <svg width="14" height="14" fill="none" viewBox="0 0 14 14">
                <path d="M9 11L5 7l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              Back to problems
            </button>
          </div>

          <div className="sol-locked-card">
            <div className="sol-locked-icon">&#x1F512;</div>
            <h2 className="sol-locked-title">Solution Locked</h2>
            <p className="sol-locked-desc">
              You need to attempt this question before the worked solution is
              revealed. Give it a try — SAGE checks each step and tells you
              exactly where you went wrong.
            </p>

            <div className="sol-locked-actions">
              <button
                className="btn btn-primary btn-lg"
                onClick={() => navigate(`/solve/${id}`)}
              >
                Attempt this question &rarr;
              </button>
              <button
                className="btn btn-outline btn-lg"
                onClick={() => navigate('/questions')}
              >
                Browse other questions
              </button>
            </div>

            {/* ── Divider ── */}
            <div className="sol-unlock-divider">
              <span>or</span>
            </div>

            {/* ── Request unlock section ── */}
            {unlockStatus === 'approved' ? (
              <div className="sol-unlock-approved">
                <span style={{ fontSize: '1.4rem' }}>&#x2705;</span>
                <div>
                  <div style={{ fontWeight: 700, color: 'var(--color-success)', marginBottom: 4 }}>
                    Teacher has unlocked this solution for you
                  </div>
                  <p style={{ fontSize: '0.85rem', color: 'var(--ink-400)', margin: 0 }}>
                    Refresh the page to view the full worked solution.
                  </p>
                </div>
                <button
                  className="btn btn-primary btn-sm"
                  onClick={() => window.location.reload()}
                >
                  View Solution
                </button>
              </div>
            ) : unlockStatus === 'pending' || requestDone ? (
              <div className="sol-unlock-pending">
                <span style={{ fontSize: '1.4rem' }}>&#x23F3;</span>
                <div>
                  <div style={{ fontWeight: 700, color: 'var(--color-warning)', marginBottom: 4 }}>
                    Unlock request sent
                  </div>
                  <p style={{ fontSize: '0.85rem', color: 'var(--ink-400)', margin: 0 }}>
                    Your teacher will review your request. You'll be able to
                    view the solution once they approve it.
                  </p>
                </div>
              </div>
            ) : (
              <div className="sol-unlock-form-wrap">
                <div className="sol-unlock-form-title">
                  Can't figure it out? Request the solution from your teacher.
                </div>
                {requestError && (
                  <div className="auth-error" style={{ marginBottom: 10 }}>{requestError}</div>
                )}
                <form onSubmit={handleRequest} style={{ display: 'flex', flexDirection: 'column', gap: 10, width: '100%' }}>
                  <textarea
                    value={unlockNote}
                    onChange={e => setUnlockNote(e.target.value)}
                    placeholder="Optional: tell your teacher what you've tried or where you're stuck..."
                    rows={3}
                    style={{ resize: 'vertical', fontSize: '0.88rem' }}
                  />
                  <button
                    type="submit"
                    className="btn btn-outline"
                    disabled={requesting}
                    style={{ justifyContent: 'center' }}
                  >
                    {requesting ? 'Sending...' : 'Request solution unlock'}
                  </button>
                </form>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  if (error || !data) return (
    <div className="page"><div className="container">
      <div className="card solve-not-found">
        <h3>{error || 'Solution not found'}</h3>
        <button className="btn btn-primary" onClick={() => navigate('/questions')}>Back to Workspace</button>
      </div>
    </div></div>
  );

  const question = data.question;

  return (
    <div className="page">
      <div className="container">

        {/* ── Back ── */}
        <div style={{ marginBottom: 20 }}>
          <button className="btn btn-outline btn-sm" onClick={() => navigate('/questions')}>
            <svg width="14" height="14" fill="none" viewBox="0 0 14 14">
              <path d="M9 11L5 7l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            Back to problems
          </button>
        </div>

        {/* ── Header ── */}
        <div className="sol-header">
          <div>
            <span className="section-label">Solution</span>
            <h1 style={{ marginTop: 4 }}>{question.title}</h1>
            <div className="sol-badges">
              {question.subject   && <span className="badge badge-gray">{question.subject}</span>}
              {question.topic     && <span className="badge badge-teal">{question.topic}</span>}
              {question.difficulty && (
                <span className={`badge badge-${question.difficulty === 'easy' ? 'green' : question.difficulty === 'hard' ? 'red' : 'yellow'}`}>
                  {question.difficulty}
                </span>
              )}
            </div>
            {/* ── Problem statement ── */}
            <div className="sol-question">
              <span className="section-label">Problem</span>
              <ProblemStatement value={question.problem_expr} />
              {question.problem_image && (
                <img src={question.problem_image} alt="Expression" className="solve-problem-img" />
              )}
            </div>
          </div>

          {/* Voice card */}
          <div className={`sol-voice-card${speaking ? ' playing' : ''}`}>
            <div className="sol-voice-header">
              <div>
                <div className="sol-voice-title">Voice Walkthrough</div>
                <div className="sol-voice-sub">
                  {speaking ? 'Playing...' : paused ? 'Paused' : 'Listen to the full solution'}
                </div>
              </div>
              {speaking && (
                <div className="solve-audio-bars">
                  {[1,2,3,4,3,2].map((h, i) => (
                    <div key={i} className="solve-audio-bar" style={{ height: h*4, animationDelay: `${i*0.1}s` }} />
                  ))}
                </div>
              )}
            </div>

            <div className="sol-voice-selects">
              <select aria-label="Voice language" value={voiceLang} onChange={e => setVoiceLang(e.target.value)} disabled={speaking} className="solve-select">
                <option value="en-IN">English (India)</option>
                <option value="ta-IN">Tamil</option>
                <option value="hi-IN">Hindi</option>
                <option value="te-IN">Telugu</option>
                <option value="kn-IN">Kannada</option>
                <option value="ml-IN">Malayalam</option>
              </select>
              <select aria-label="Speaker" value={voiceSpeaker} onChange={e => setVoiceSpeaker(e.target.value)} disabled={speaking} className="solve-select">
                <option value="ritu">Ritu (F)</option>
                <option value="priya">Priya (F)</option>
                <option value="rahul">Rahul (M)</option>
                <option value="aditya">Aditya (M)</option>
              </select>
            </div>

            <div className="sol-voice-speed">
              <span className="solve-telem-label">Speed: {voicePace.toFixed(1)}×</span>
              <input aria-label="Playback speed" type="range" min="0.5" max="2" step="0.1" value={voicePace}
                disabled={speaking} onChange={e => setVoicePace(parseFloat(e.target.value))}
                style={{ width: '100%', accentColor: 'var(--color-primary)', marginTop: 4 }}
              />
            </div>

            <div className="sol-voice-btns">
              {speaking ? (
                <button className="btn btn-outline btn-sm" style={{ flex: 1, justifyContent: 'center' }} onClick={handlePause}>⏸ Pause</button>
              ) : (
                <button className="btn btn-primary btn-sm" style={{ flex: 1, justifyContent: 'center' }} onClick={handlePlay}>
                  ▶ {paused ? 'Resume' : 'Play'}
                </button>
              )}
              <button className="btn btn-ghost btn-sm" onClick={handleStop} disabled={!speaking && !paused}>■ Stop</button>
            </div>
          </div>
        </div>

        {/* ── Main two-column ── */}
        <div className="sol-layout">

          {/* Steps / explanation */}
          <main className="solve-panel">
            <div className="solve-panel-header">
              <span className="solve-panel-title">Worked Solution</span>
              {data.steps?.length > 0 && (
                <button className="btn btn-outline btn-sm" aria-pressed={showNotes} onClick={() => setShowNotes(!showNotes)}><Icon name="list"/>{showNotes ? "Hide notes" : "Show notes"}</button>
              )}
            </div>
            <div className="sol-explanation-body">
              {!data.explanation && !data.steps?.length && <p>No worked steps are available for this problem yet. Try solving it with a hint.</p>}
              {data.explanation && (
                <p className="sol-explanation-text">{data.explanation}</p>
              )}
              {(data.steps || []).length > 0 && (
                <div className="sol-step-list">
                  {data.steps.map((step, i) => (
                    <div key={i} className="sol-step">
                      <div className="sol-step-num">{i + 1}</div>
                      <div className="sol-step-body">
                        <div className="sol-step-lines">
                          {splitWorkedStep(step).map((line, li) => (
                            <div key={li} className="sol-step-line"><ProblemStatement value={line}/></div>
                          ))}
                        </div>
                        <div className="sol-step-explain" hidden={!showNotes}>
                          {explainWorkedStep(step, i)}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </main>

          {/* Answer + try */}
          <aside className="solve-panel sol-aside">
            <div className="solve-panel-header">
              <span className="solve-panel-title">Answer</span>
            </div>
            <div className="sol-aside-body">
              <div className="sol-answer-block">
                <span className="solve-telem-label">Correct Answer</span>
                <div className="sol-answer-value"><ProblemStatement value={data.correct_answer || "Answer depends on the completed reasoning."}/></div>
              </div>
              <button
                className="btn btn-primary"
                style={{ width: '100%', justifyContent: 'center', marginTop: 'auto' }}
                onClick={() => navigate(`/solve/${id}`)}
              >
                Try Solving This →
              </button>
            </div>
          </aside>
        </div>

      </div>
    </div>
  );
}
