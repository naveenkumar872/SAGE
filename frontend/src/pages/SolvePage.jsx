import { useEffect, useRef, useState, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getHint as apiGetHint, getQuestion, getStepHint, validateSteps, getQuestionWindowStatus } from '../api';
import 'mathlive';
import MathKeyboard from '../components/MathKeyboard';
import MathStepEditor from '../components/MathStepEditor';
import {
  buildExplanationSegments,
  speakSegments,
  stopSpeech,
  pauseSpeech,
  resumeSpeech,
  speechToLatex,
} from '../utils/mathSpeech';

function formatTime(s) {
  const m = Math.floor(s / 60);
  return `${String(m).padStart(2,'0')}:${String(s % 60).padStart(2,'0')}`;
}

/* -- Window locked card ---------------------------------------------------- */
function WindowLocked({ status, reason, opensAt, closedAt, onBack }) {
  const isUpcoming = status === 'upcoming';

  /* countdown for upcoming */
  const calcTime = () => {
    if (!opensAt) return null;
    const diff = new Date(opensAt) - Date.now();
    if (diff <= 0) return null;
    const totalSec = Math.floor(diff / 1000);
    return {
      d: Math.floor(totalSec / 86400),
      h: Math.floor((totalSec % 86400) / 3600),
      m: Math.floor((totalSec % 3600) / 60),
      s: totalSec % 60,
    };
  };
  const [time, setTime] = useState(calcTime);
  useEffect(() => {
    if (!isUpcoming || !opensAt) return;
    const id = setInterval(() => setTime(calcTime()), 1000);
    return () => clearInterval(id);
  }, [opensAt]);

  return (
    <div className="page" style={{ padding: '28px 0 64px' }}>
      <div className="container">
        <div style={{ marginBottom: 20 }}>
          <button className="btn btn-outline btn-sm" onClick={onBack}>
            <svg width="14" height="14" fill="none" viewBox="0 0 14 14">
              <path d="M9 11L5 7l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            Back
          </button>
        </div>
        <div className="sol-locked-card">
          <div className="sol-locked-icon">{isUpcoming ? '⏰' : '🔒'}</div>
          <h2 className="sol-locked-title">
            {isUpcoming ? 'Assignment Not Open Yet' : 'Assignment Closed'}
          </h2>
          <p className="sol-locked-desc">{reason}</p>

          {isUpcoming && time && (
            <div className="countdown" style={{ margin: '8px 0' }}>
              <span className="countdown-label">Opens in</span>
              <div className="countdown-digits">
                {time.d > 0 && (
                  <div className="countdown-unit">
                    <span className="countdown-num">{String(time.d).padStart(2,'0')}</span>
                    <span className="countdown-unit-label">d</span>
                  </div>
                )}
                <div className="countdown-unit">
                  <span className="countdown-num">{String(time.h).padStart(2,'0')}</span>
                  <span className="countdown-unit-label">h</span>
                </div>
                <div className="countdown-unit">
                  <span className="countdown-num">{String(time.m).padStart(2,'0')}</span>
                  <span className="countdown-unit-label">m</span>
                </div>
                <div className="countdown-unit">
                  <span className="countdown-num">{String(time.s).padStart(2,'0')}</span>
                  <span className="countdown-unit-label">s</span>
                </div>
              </div>
            </div>
          )}

          {!isUpcoming && closedAt && (
            <p style={{ fontSize: '0.82rem', color: 'var(--ink-400)' }}>
              Deadline was {new Date(closedAt).toLocaleString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
            </p>
          )}

          <div className="sol-locked-actions">
            <button className="btn btn-outline btn-lg" onClick={onBack}>
              Back to Assignments
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function SolvePage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const user = JSON.parse(localStorage.getItem('user') || 'null');
  const isStudent = user?.role === 'student';

  // Window lock state (students only)
  const [windowStatus, setWindowStatus] = useState(null);  // null = loading

  const [question,         setQuestion]         = useState(null);
  const [draftRestored, setDraftRestored] = useState(false);

  const DRAFT_KEY = `sage_draft_${id}`;

  const [steps,            setSteps]            = useState(() => {
    // Restore saved draft on mount
    try {
      const saved = localStorage.getItem(`sage_draft_${id}`);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0 && parsed.some(s => s.trim())) {
          setTimeout(() => setDraftRestored(true), 100);
          return parsed;
        }
      }
    } catch {}
    return [''];
  });
  const [results,          setResults]          = useState(null);
  const [verdict,          setVerdict]          = useState(null);
  const [correctAnswer,    setCorrectAnswer]    = useState(null);
  const [validationError,  setValidationError]  = useState('');
  const [questionAnalysis, setQuestionAnalysis] = useState(null);
  const [feedback,         setFeedback]         = useState(null);
  const [submissionId,     setSubmissionId]     = useState(null);
  const [solutionSteps,    setSolutionSteps]    = useState([]);
  const [evaluationMode,   setEvaluationMode]   = useState('');
  const [overallFeedback,  setOverallFeedback]  = useState('');
  const [loading,          setLoading]          = useState(false);
  const [validating,       setValidating]       = useState(false);
  const [hint,             setHint]             = useState('');
  const [hintFormulas,     setHintFormulas]     = useState([]);
  const [hintApproach,     setHintApproach]     = useState('');
  const [hintLoading,      setHintLoading]      = useState(false);
  const [stepHints,        setStepHints]        = useState({});
  const [loadingHintIndex, setLoadingHintIndex] = useState(null);
  const [timer,            setTimer]            = useState(0);
  const [timerActive,      setTimerActive]      = useState(false);
  const [activeStepIndex,  setActiveStepIndex]  = useState(0);
  const [speaking,         setSpeaking]         = useState(false);
  const [speechPaused,     setSpeechPaused]     = useState(false);
  const [speechReady,      setSpeechReady]      = useState(false);
  const [speakingStepIndex,setSpeakingStepIndex]= useState(null);
  const [voiceLang,        setVoiceLang]        = useState('en-IN');
  const [voiceSpeaker,     setVoiceSpeaker]     = useState('ritu');
  const [voicePace,        setVoicePace]        = useState(1.0);
  const [isRecording,      setIsRecording]      = useState(false);
  const [micLoading,       setMicLoading]       = useState(false);

  const speechSegmentsRef      = useRef([]);
  const insertFromKeyboardRef  = useRef(null);
  const mediaRecorderRef       = useRef(null);
  const audioChunksRef         = useRef([]);

  useEffect(() => { loadQuestion(); }, [id]);

  useEffect(() => {
    let interval;
    if (timerActive) interval = setInterval(() => setTimer(c => c + 1), 1000);
    return () => clearInterval(interval);
  }, [timerActive]);

  // ── Auto-save draft steps to localStorage ────────────────────────────────
  useEffect(() => {
    if (!id) return;
    const hasContent = steps.some(s => s.trim());
    if (hasContent) {
      localStorage.setItem(`sage_draft_${id}`, JSON.stringify(steps));
    }
  }, [steps, id]);

  useEffect(() => {
    if (!verdict || !question) return;
    const segments = buildExplanationSegments({
      questionTitle: question.title, problemExpr: question.problem_expr,
      verdict, correctAnswer, solutionSteps, overallFeedback, results, feedback,
    });
    speechSegmentsRef.current = segments;
    setSpeechReady(true); setSpeaking(false); setSpeechPaused(false); setSpeakingStepIndex(null);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [verdict]);

  useEffect(() => () => stopSpeech(), []);

  const handleSpeechPlay = () => {
    if (speechPaused) { resumeSpeech(); setSpeaking(true); setSpeechPaused(false); return; }
    if (!speaking && speechSegmentsRef.current.length > 0) {
      setSpeaking(true);
      speakSegments(speechSegmentsRef.current, {
        language: voiceLang, speaker: voiceSpeaker, pace: voicePace,
        onStepChange: si => setSpeakingStepIndex(si),
        onStart: () => { setSpeaking(true); setSpeechPaused(false); },
        onEnd:   () => { setSpeaking(false); setSpeechPaused(false); setSpeakingStepIndex(null); },
        onError: () => { setSpeaking(false); setSpeechPaused(false); setSpeakingStepIndex(null); },
      });
    }
  };

  const handleSpeechPause = () => { pauseSpeech(); setSpeaking(false); setSpeechPaused(true); };
  const handleSpeechStop  = () => { stopSpeech(); setSpeaking(false); setSpeechPaused(false); setSpeakingStepIndex(null); };

  const loadQuestion = async () => {
    setLoading(true);
    try {
      const data = await getQuestion(id);
      setQuestion(data);
      // Check assignment window for students
      if (user?.role === 'student') {
        try {
          const ws = await getQuestionWindowStatus(id);
          setWindowStatus(ws);
        } catch {
          setWindowStatus({ status: 'open', reason: null });
        }
      } else {
        setWindowStatus({ status: 'open', reason: null });
      }
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  const handleStepsChange = useCallback((newSteps) => {
    setSteps(newSteps);
    if (results) {
      setResults(null); setVerdict(null); setCorrectAnswer(null);
      setValidationError(''); setOverallFeedback(''); setFeedback(null);
    }
    if (!timerActive) setTimerActive(true);
  }, [timerActive, results]);

  const handleInsertSymbol = (latex) => {
    if (insertFromKeyboardRef.current) insertFromKeyboardRef.current(latex);
    if (!timerActive) setTimerActive(true);
  };

  const handleValidate = async () => {
    const latexSteps = steps.filter(s => s.trim());
    if (latexSteps.length === 0) return;
    setValidating(true);
    setResults(null); setVerdict(null); setCorrectAnswer(null); setValidationError('');
    setQuestionAnalysis(null); setFeedback(null); setSubmissionId(null);
    setSolutionSteps([]); setEvaluationMode(''); setOverallFeedback(''); setTimerActive(false);
    try {
      const data = await validateSteps({ question_id: parseInt(id, 10), steps: latexSteps, latex_steps: latexSteps });
      setResults(data.steps || []); setVerdict(data.verdict || null);
      setCorrectAnswer(data.correct_answer || null); setQuestionAnalysis(data.question_analysis || null);
      setFeedback(data.feedback || null); setSubmissionId(data.submission_id || null);
      setSolutionSteps(data.solution_steps || []); setEvaluationMode(data.evaluation_mode || '');
      setOverallFeedback(data.overall_feedback || '');
      if (data.error) setValidationError(data.error);
      // Clear draft on successful submission
      if (data.submission_id) {
        localStorage.removeItem(`sage_draft_${id}`);
      }
    } catch (err) {
      setValidationError(err.message || 'Validation failed');
    } finally { setValidating(false); }
  };

  const handleGetHint = async () => {
    setHintLoading(true);
    try {
      const data = await apiGetHint({ question_id: parseInt(id, 10), step_number: steps.filter(s => s.trim()).length });
      setHint(data.hint); setHintFormulas(data.formulas || []); setHintApproach(data.approach || '');
    } catch (err) { console.error(err); }
    finally { setHintLoading(false); }
  };

  const handleStepHint = async (stepIndex) => {
    setLoadingHintIndex(stepIndex);
    try {
      const data = await getStepHint({ question_id: parseInt(id, 10), step_index: stepIndex, latex_steps: steps.filter(s => s.trim()) });
      setStepHints(prev => ({ ...prev, [stepIndex]: data.hint }));
    } catch {
      setStepHints(prev => ({ ...prev, [stepIndex]: 'Could not get hint right now.' }));
    } finally { setLoadingHintIndex(null); }
  };

  const handleMicInput = async () => {
    if (isRecording) {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive')
        mediaRecorderRef.current.stop();
      setIsRecording(false); return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunksRef.current = [];
      const recorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
      mediaRecorderRef.current = recorder;
      recorder.ondataavailable = e => { if (e.data.size > 0) audioChunksRef.current.push(e.data); };
      recorder.onstop = async () => {
        stream.getTracks().forEach(t => t.stop());
        setMicLoading(true);
        try {
          const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
          const formData = new FormData();
          formData.append('file', blob, 'recording.webm');
          const res = await fetch('/api/voice/stt', { method: 'POST', body: formData });
          if (!res.ok) throw new Error(`STT failed: ${res.status}`);
          const { transcript } = await res.json();
          if (transcript && insertFromKeyboardRef.current)
            insertFromKeyboardRef.current(speechToLatex(transcript));
        } catch (err) { console.error('STT error:', err); }
        finally { setMicLoading(false); }
      };
      recorder.start(); setIsRecording(true);
      if (!timerActive) setTimerActive(true);
    } catch (err) { console.error('Mic access denied:', err); }
  };

  const handleReset = () => {
    if (!window.confirm('Delete all steps and reset?')) return;
    handleSpeechStop(); setSpeechReady(false); speechSegmentsRef.current = []; setSpeakingStepIndex(null);
    setSteps(['']); setResults(null); setVerdict(null); setCorrectAnswer(null);
    setValidationError(''); setQuestionAnalysis(null); setFeedback(null);
    setHint(''); setHintFormulas([]); setHintApproach(''); setStepHints({});
    setSubmissionId(null); setSolutionSteps([]); setEvaluationMode(''); setOverallFeedback('');
    setTimer(0); setTimerActive(false);
    // Clear saved draft
    localStorage.removeItem(`sage_draft_${id}`);
  };

  /* ── Loading / not found ── */
  if (loading || windowStatus === null) return (
    <div className="page"><div className="container">
      <div className="solve-loading"><div className="solve-spinner" /></div>
    </div></div>
  );

  if (!question) return (
    <div className="page"><div className="container">
      <div className="card solve-not-found">
        <h3>Question not found</h3>
        <button className="btn btn-primary" onClick={() => navigate('/questions')}>Back to Workspace</button>
      </div>
    </div></div>
  );

  /* ── Assignment window lock ── */
  if (windowStatus && windowStatus.status !== 'open') {
    return (
      <WindowLocked
        status={windowStatus.status}
        reason={windowStatus.reason}
        opensAt={windowStatus.opens_at}
        closedAt={windowStatus.closed_at}
        onBack={() => navigate('/progress')}
      />
    );
  }

  const activeStepCount = steps.filter(s => s.trim()).length;
  const validCount   = results ? results.filter(r => r.valid).length : 0;
  const invalidCount = results ? results.length - validCount : 0;

  return (
    <div className="page" style={{ padding: '28px 0 64px' }}>
      <div className="container">

        {/* ── Top bar ── */}
        <div className="solve-topbar">
          <button className="btn btn-outline btn-sm" onClick={() => navigate('/questions')}>
            <svg width="14" height="14" fill="none" viewBox="0 0 14 14">
              <path d="M9 11L5 7l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            Back
          </button>

          <div className="solve-topbar-mid">
            <span className="section-label" style={{ margin: 0 }}>Solver</span>
            <h2 className="solve-topbar-title">{question.title}</h2>
            <div className="solve-topbar-badges">
              {question.subject && <span className="badge badge-gray">{question.subject}</span>}
              {question.topic   && <span className="badge badge-teal">{question.topic}</span>}
              {question.difficulty && <span className={`badge badge-${question.difficulty === 'easy' ? 'green' : question.difficulty === 'hard' ? 'red' : 'yellow'}`}>{question.difficulty}</span>}
            </div>
          </div>

          <div className="solve-timer">
            <span className="solve-timer-label">Time</span>
            <span className={`solve-timer-value${timerActive ? ' active' : ''}`}>
              {formatTime(timer)}
            </span>
          </div>
        </div>

        {/* ── Draft restored banner ── */}
        {draftRestored && (
          <div className="draft-banner">
            <svg width="14" height="14" fill="none" viewBox="0 0 14 14">
              <path d="M7 1v6l3 3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
              <circle cx="7" cy="7" r="6" stroke="currentColor" strokeWidth="1.5"/>
            </svg>
            Draft restored — your previous steps are back.
            <button
              className="btn btn-ghost btn-sm"
              style={{ padding: '2px 8px', fontSize: '0.75rem', marginLeft: 'auto' }}
              onClick={() => setDraftRestored(false)}
            >
              Dismiss
            </button>
          </div>
        )}

        {/* ── Problem statement ── */}
        <div className="solve-problem-card">
          <span className="section-label">Problem</span>
          <div className="solve-problem-expr">
            <math-field
              read-only
              style={{ fontSize: '1.25rem', background: 'transparent', border: 'none', width: '100%', color: 'var(--navy-800)' }}
            >{question.problem_expr}</math-field>
          </div>
          {question.problem_image && (
            <img src={question.problem_image} alt="Expression" className="solve-problem-img" />
          )}
        </div>

        {/* ── Main two-column workspace ── */}
        <div className="solve-workspace">

          {/* Left: Keyboard */}
          <div className="solve-col-keyboard">
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">Symbols</span>
              </div>
              <div className="solve-panel-body" style={{ padding: 0 }}>
                <MathKeyboard onInsert={handleInsertSymbol} />
              </div>
            </div>
          </div>

          {/* Right: Editor */}
          <div className="solve-col-editor">
            <div className="solve-panel" style={{ flex: 1 }}>
              <div className="solve-panel-header">
                <span className="solve-panel-title">Your Solution</span>
                <span className="solve-panel-meta">{activeStepCount} step{activeStepCount !== 1 ? 's' : ''}</span>
              </div>
              <div className="solve-panel-body" style={{ padding: '12px 16px', overflowY: 'auto', flex: 1 }}>
                <MathStepEditor
                  steps={steps}
                  onChange={handleStepsChange}
                  results={isStudent ? null : results}
                  onInsertFromKeyboard={insertFromKeyboardRef}
                  activeStepIndex={activeStepIndex}
                  onActiveStepChange={setActiveStepIndex}
                  onStepHint={handleStepHint}
                  stepHints={stepHints}
                  loadingHintIndex={loadingHintIndex}
                />
              </div>

              {/* Action bar */}
              <div className="solve-action-bar">
                <button
                  className="btn btn-primary"
                  style={{ flex: 1, justifyContent: 'center' }}
                  onClick={handleValidate}
                  disabled={validating}
                >
                  {validating
                    ? <><span className="solve-spinner-sm" /> Validating...</>
                    : verdict ? 'Resubmit' : 'Submit & Validate'}
                </button>
                <button className="btn btn-outline btn-sm" onClick={handleGetHint} disabled={hintLoading}>
                  {hintLoading ? '...' : 'Hint'}
                </button>
                <button
                  className={`btn btn-sm${isRecording ? ' btn-danger' : ' btn-outline'}`}
                  onClick={handleMicInput}
                  disabled={micLoading}
                  title={isRecording ? 'Stop recording' : 'Voice input'}
                >
                  {micLoading ? '...' : isRecording ? '⏹' : '🎙'}
                </button>
                <button className="btn btn-ghost btn-sm" onClick={handleReset}>Reset</button>
              </div>

              {/* Hint box */}
              {(hint || hintFormulas.length > 0) && (
                <div className="solve-hint-box">
                  {hintApproach && (
                    <div className="solve-hint-row">
                      <span className="solve-hint-label">Approach</span>
                      <p className="solve-hint-text">{hintApproach}</p>
                    </div>
                  )}
                  {hint && (
                    <div className="solve-hint-row">
                      <span className="solve-hint-label">AI Hint</span>
                      <p className="solve-hint-text">{hint}</p>
                    </div>
                  )}
                  {hintFormulas.length > 0 && (
                    <div className="solve-hint-row">
                      <span className="solve-hint-label">Formulas</span>
                      <div className="solve-formula-list">
                        {hintFormulas.map((f, i) => (
                          <div key={i} className="solve-formula-card">
                            <span className="solve-formula-name">{f.name}</span>
                            <math-field read-only style={{ background: 'transparent', border: 'none', fontSize: '1rem', display: 'block' }}>
                              {f.latex}
                            </math-field>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* ── Results panel ── */}
        {isStudent ? (
          /* Student: simple correct / not correct */
          <div className="solve-panel solve-result-panel">
            <div className="solve-panel-header">
              <span className="solve-panel-title">Result</span>
              <span className={`badge${verdict === 'Correct' ? ' badge-green' : verdict ? ' badge-red' : ' badge-gray'}`}>
                {verdict ? 'checked' : 'waiting'}
              </span>
            </div>
            <div className="solve-panel-body solve-result-body">
              {!verdict && !validationError && (
                <div className="solve-empty">
                  <div className="solve-empty-icon">?</div>
                  <p>Submit your answer when ready.</p>
                </div>
              )}
              {validationError && (
                <div className="solve-error-msg">Could not validate: {validationError}</div>
              )}
              {verdict && !validationError && (
                <div className={`solve-verdict-block${verdict === 'Correct' ? ' correct' : ' wrong'}`}>
                  <div className="solve-verdict-icon">
                    {verdict === 'Correct' ? '✓' : '✗'}
                  </div>
                  <div className="solve-verdict-text">
                    {verdict === 'Correct' ? 'Correct' : 'Not Correct'}
                  </div>
                  {submissionId && (
                    <button
                      className="btn btn-outline btn-sm"
                      style={{ marginTop: 16 }}
                      onClick={() => navigate(`/submission-report/${submissionId}`)}
                    >
                      View Report
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>
        ) : (
          /* Teacher: full telemetry */
          <div className="solve-output-grid">

            {/* SymPy reference steps */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">SymPy Reference</span>
                <span className="solve-panel-meta">{solutionSteps.length} steps</span>
              </div>
              <div className="solve-panel-body solve-telem-body">
                {solutionSteps.length === 0 ? (
                  <div className="solve-empty">
                    <div className="solve-empty-icon">&#x2211;</div>
                    <p>Awaiting validation to generate the SymPy path.</p>
                  </div>
                ) : (
                  <div className="solve-step-list">
                    {solutionSteps.map(s => (
                      <div key={s.step} className={`solve-step-item${speakingStepIndex === s.step ? ' speaking' : ''}`}>
                        <div className="solve-step-num">{s.step}</div>
                        <div>
                          <div className="solve-step-title">{s.title}</div>
                          <div className="solve-step-detail">{s.detail}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* AI evaluation */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">AI Evaluation</span>
                <span className="solve-panel-meta">{evaluationMode || 'awaiting'}</span>
              </div>
              <div className="solve-panel-body solve-telem-body">
                {!results && !validationError ? (
                  <div className="solve-empty">
                    <div className="solve-empty-icon">&#x25CC;</div>
                    <p>Awaiting symbolic commit for line-by-line verification.</p>
                  </div>
                ) : (
                  <div className="solve-telem-stack">

                    {/* Audio explanation */}
                    {speechReady && (
                      <div className={`solve-audio-card${speaking ? ' playing' : ''}`}>
                        <div className="solve-audio-top">
                          <div>
                            <div className="solve-telem-label">Audio Explanation</div>
                            <div className="solve-telem-sub">
                              {speaking ? 'Playing...' : speechPaused ? 'Paused' : 'Click Explain to hear the solution'}
                            </div>
                          </div>
                          {speaking && (
                            <div className="solve-audio-bars">
                              {[1,2,3,4,3,2].map((h, i) => (
                                <div key={i} className="solve-audio-bar" style={{ height: h * 4, animationDelay: `${i * 0.1}s` }} />
                              ))}
                            </div>
                          )}
                        </div>
                        <div className="solve-audio-controls">
                          <select value={voiceLang} onChange={e => setVoiceLang(e.target.value)} disabled={speaking} className="solve-select">
                            <option value="en-IN">English (India)</option>
                            <option value="ta-IN">Tamil</option>
                            <option value="hi-IN">Hindi</option>
                            <option value="te-IN">Telugu</option>
                            <option value="kn-IN">Kannada</option>
                            <option value="ml-IN">Malayalam</option>
                          </select>
                          <select value={voiceSpeaker} onChange={e => setVoiceSpeaker(e.target.value)} disabled={speaking} className="solve-select">
                            <option value="ritu">Ritu (F)</option>
                            <option value="priya">Priya (F)</option>
                            <option value="neha">Neha (F)</option>
                            <option value="rahul">Rahul (M)</option>
                            <option value="aditya">Aditya (M)</option>
                          </select>
                        </div>
                        <div className="solve-audio-speed">
                          <span className="solve-telem-label">Speed: {voicePace}×</span>
                          <input type="range" min="0.5" max="2.0" step="0.1" value={voicePace}
                            disabled={speaking} onChange={e => setVoicePace(parseFloat(e.target.value))} />
                        </div>
                        <div className="solve-audio-btns">
                          {speaking ? (
                            <button className="btn btn-outline btn-sm" style={{ flex: 1, justifyContent: 'center' }} onClick={handleSpeechPause}>⏸ Pause</button>
                          ) : (
                            <button className="btn btn-outline btn-sm" style={{ flex: 1, justifyContent: 'center' }} onClick={handleSpeechPlay}>
                              ▶ {speechPaused ? 'Resume' : 'Explain'}
                            </button>
                          )}
                          <button className="btn btn-ghost btn-sm" onClick={handleSpeechStop} disabled={!speaking && !speechPaused}>■ Stop</button>
                        </div>
                      </div>
                    )}

                    {/* Verdict strip */}
                    <div className="solve-verdict-strip">
                      <div className="solve-mini-stat">
                        <span className="solve-mini-label">Verdict</span>
                        <span className={`solve-mini-value${verdict === 'Correct' ? ' good' : verdict ? ' bad' : ''}`}>{verdict || 'Pending'}</span>
                      </div>
                      <div className="solve-mini-stat">
                        <span className="solve-mini-label">Valid steps</span>
                        <span className="solve-mini-value good">{validCount}</span>
                      </div>
                      <div className="solve-mini-stat">
                        <span className="solve-mini-label">Invalid</span>
                        <span className="solve-mini-value bad">{invalidCount}</span>
                      </div>
                    </div>

                    {validationError && <div className="solve-error-msg">{validationError}</div>}

                    {overallFeedback && (
                      <div className="solve-telem-card">
                        <span className="solve-telem-label">Overall Feedback</span>
                        <p className="solve-telem-copy">{overallFeedback}</p>
                      </div>
                    )}

                    {correctAnswer && (
                      <div className="solve-telem-card accent">
                        <span className="solve-telem-label">Correct Answer</span>
                        <code className="solve-telem-mono">{correctAnswer}</code>
                      </div>
                    )}

                    {results && results.map((res, i) => (
                      <div key={i} className={`solve-step-result${res.valid ? ' valid' : ' invalid'}`}>
                        <div className="solve-step-result-top">
                          <span className="solve-step-result-line">Step {res.step}</span>
                          <span className={`badge${res.valid ? ' badge-green' : ' badge-red'}`} style={{ fontSize: '0.65rem' }}>
                            {res.valid ? 'Valid' : 'Invalid'}
                          </span>
                        </div>
                        <code className="solve-step-result-expr">{res.expression}</code>
                        {res.error && (
                          <p className={`solve-step-result-note${res.valid ? ' ok' : ' err'}`}>{res.error}</p>
                        )}
                      </div>
                    ))}

                    {feedback && (
                      <div className="solve-telem-card">
                        <span className="solve-telem-label">AI Feedback</span>
                        <p className="solve-telem-copy">{feedback.summary}</p>
                        {feedback.mistakes?.length > 0 && feedback.mistakes.slice(0,3).map(m => (
                          <div key={m} className="solve-chip bad">{m}</div>
                        ))}
                        {feedback.strengths?.length > 0 && feedback.strengths.slice(0,2).map(s => (
                          <div key={s} className="solve-chip good">{s}</div>
                        ))}
                      </div>
                    )}

                    {questionAnalysis && (
                      <div className="solve-telem-card">
                        <span className="solve-telem-label">Question Analysis</span>
                        <p className="solve-telem-copy">
                          {questionAnalysis.subject} &bull; {questionAnalysis.topic} &bull; {questionAnalysis.validation_strategy}
                        </p>
                      </div>
                    )}

                    {submissionId && (
                      <div className="solve-telem-card">
                        <span className="solve-telem-label">Submission</span>
                        <p className="solve-telem-copy">Saved as #{submissionId}</p>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
