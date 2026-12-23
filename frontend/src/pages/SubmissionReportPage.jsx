import { PageLoading } from '../components/Interface';
import ProblemStatement from '../components/ProblemStatement';
import { useFeedback } from '../feedback';
import { useEffectEvent, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { deleteSubmission, getSubmission } from '../api';

export default function SubmissionReportPage() {
  const { ask, notify } = useFeedback();
  const { submissionId } = useParams();
  const navigate = useNavigate();
  const [errorsOnly, setErrorsOnly] = useState(false);
  const [report,   setReport]   = useState(null);
  const [loading,  setLoading]  = useState(true);
  const [deleting, setDeleting] = useState(false);

  const refreshReport = useEffectEvent(() => loadReport());
  useEffect(() => { refreshReport(); }, [submissionId]);

  const loadReport = async () => {
    setLoading(true);
    try {
      const data = await getSubmission(submissionId);
      setReport(data);
    } catch (err) {
      console.error(err);
      setReport(null);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!report) return;
    if (!await ask('Permanently delete this submission?')) return;
    setDeleting(true);
    try {
      await deleteSubmission(report.id);
      navigate('/progress', { replace: true });
    } catch (err) {
      notify(err.message || 'Failed to delete');
    } finally {
      setDeleting(false);
    }
  };

  const exportResult = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url; a.download = `sage-report-${report.id}.json`; a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <PageLoading/>;

  if (!report) return <main className="page"><div className="container">
    <div className="q-empty" role="alert"><h2>Report unavailable</h2>
      <p>Check that the submission still exists and belongs to your account.</p>
      <button className="btn btn-outline" onClick={loadReport}>Try again</button>
      <button className="btn btn-ghost" onClick={() => navigate("/progress")}>My progress</button>
    </div></div></main>;

  const validCount   = report.steps.filter(s => s.valid).length;
  const invalidSteps = report.steps.filter(s => s.valid === false);
  const pending = report.verdict === 'Needs Review';
  const incomplete = report.verdict === 'Incomplete';
  const isCorrect    = report.verdict === 'Correct';

  return (
    <div className="page">
      <div className="container">

        {/* ── Top bar ── */}
        <div className="rpt-topbar">
          <button className="btn btn-outline btn-sm" onClick={() => navigate('/progress')}>
            <svg width="14" height="14" fill="none" viewBox="0 0 14 14">
              <path d="M9 11L5 7l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            Progress
          </button>
          <div style={{ display: 'flex', gap: 8 }}>
            <button className="btn btn-outline btn-sm" onClick={exportResult}>Export JSON</button>
            <button
              className="btn btn-sm"
              style={{ color: 'var(--color-danger)', borderColor: 'var(--color-danger)', background: 'transparent' }}
              onClick={handleDelete}
              disabled={deleting}
            >
              {deleting ? 'Deleting...' : 'Delete'}
            </button>
          </div>
        </div>

        {/* ── Summary header ── */}
        <div className="rpt-summary">
          <div className="rpt-summary-left">
            <span className="section-label">Submission #{report.id}</span>
            <h1 style={{ marginTop: 4, marginBottom: 10 }}>{report.question_title}</h1>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 16 }}>
              {report.subject  && <span className="badge badge-gray">{report.subject}</span>}
              {report.topic    && <span className="badge badge-teal">{report.topic}</span>}
              {report.validation_strategy && <span className="badge badge-navy">{report.validation_strategy.replaceAll('_', ' ').replace(/\bai\b/g, 'AI').replaceAll('sympy', 'SymPy')}</span>}
            </div>
            <div className="rpt-problem-block"><ProblemStatement value={report.problem_expr}/></div>
          </div>

          <div className="rpt-scorecard">
            {!pending && <progress value={report.score} max="100" aria-label="Submission score"/>}
            <div className={`rpt-verdict${pending || incomplete ? ' pending' : isCorrect ? ' correct' : ' wrong'}`}>
              <span className="rpt-verdict-icon">{pending || incomplete ? '…' : isCorrect ? '✓' : '✗'}</span>
              <span className="rpt-verdict-label">{report.verdict}</span>
            </div>
            <div className="rpt-stats">
              <div className="rpt-stat">
                <span className="rpt-stat-value">{pending ? 'Pending' : Math.round(report.score) + '%'}</span>
                <span className="rpt-stat-label">Score</span>
              </div>
              <div className="rpt-stat-divider" />
              <div className="rpt-stat">
                <span className="rpt-stat-value">{validCount}/{report.steps.length}</span>
                <span className="rpt-stat-label">Valid steps</span>
              </div>
              <div className="rpt-stat-divider" />
              <div className="rpt-stat">
                <span className="rpt-stat-value" style={{ color: invalidSteps.length ? 'var(--color-danger)' : 'var(--color-success)' }}>
                  {invalidSteps.length}
                </span>
                <span className="rpt-stat-label">Errors</span>
              </div>
            </div>
          </div>
        </div>

        {/* ── Main two-column ── */}
        <div className="rpt-layout">

          {/* Steps */}
          <main className="solve-panel">
            <div className="solve-panel-header">
              <span className="solve-panel-title">Step-by-Step Validation</span>
              {invalidSteps.length > 0 && <label className="review-filter">
                <input type="checkbox" checked={errorsOnly} onChange={e => setErrorsOnly(e.target.checked)}/> Only errors ({invalidSteps.length})
              </label>}
            </div>
            <div className="rpt-steps-body">
              {!report.steps.length && <p>No individual steps were recorded for this submission.</p>}
              {report.steps.map((step, i) => errorsOnly && step.valid !== false ? null : (
                <div key={i} className={`rpt-step${step.valid == null ? ' pending' : step.valid ? ' valid' : ' invalid'}`}>
                  <div className="rpt-step-top">
                    <span className="rpt-step-line">Step {step.step ?? i + 1}</span>
                    <span className={`badge${step.valid == null ? ' badge-yellow' : step.valid ? ' badge-green' : ' badge-red'}`}>
                      {step.valid == null ? 'Needs review' : step.valid ? 'Valid' : 'Invalid'}
                    </span>
                  </div>
                  <div className="rpt-step-expr"><ProblemStatement value={step.expression}/></div>
                  {step.error && (
                    <p className={`rpt-step-note${step.valid == null ? '' : step.valid ? ' ok' : ' err'}`}>
                      {step.error}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </main>

          {/* Aside */}
          <aside style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            {/* Correct answer */}
            {report.correct_answer && (
              <div className="solve-panel">
                <div className="solve-panel-header">
                  <span className="solve-panel-title">Correct Answer</span>
                </div>
                <div style={{ padding: 16 }}>
                  <div className="sol-answer-block">
                    <span className="solve-telem-label">{report.reference_status === 'teacher_confirmed' ? 'Teacher solution' : 'Reference answer'}</span>
                    <div className="sol-answer-value"><ProblemStatement value={report.correct_answer}/></div>
                  </div>
                  {!isCorrect && !pending && (
                    <p style={{ fontSize: '0.82rem', color: 'var(--ink-400)', marginTop: 10, lineHeight: 1.6 }}>
                      Compare your final step against this to find where your derivation diverged.
                    </p>
                  )}
                </div>
              </div>
            )}

            {/* Failed steps */}
            {invalidSteps.length > 0 && (
              <div className="solve-panel">
                <div className="solve-panel-header">
                  <span className="solve-panel-title" style={{ color: 'var(--color-danger)' }}>
                    {invalidSteps.length} Failed Step{invalidSteps.length > 1 ? 's' : ''}
                  </span>
                </div>
                <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {invalidSteps.map(s => (
                    <div key={s.step} className="rpt-failed-step">
                      <span className="rpt-failed-line">Step {s.step}</span>
                      <div className="rpt-failed-expr"><ProblemStatement value={s.expression}/></div>
                      {s.error && <p className="rpt-failed-note">{s.error}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Next steps */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">What next?</span>
              </div>
              <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
                {!isCorrect && (
                  <div className="rpt-guidance-note">
                    {pending ? 'Your score will appear here after your teacher reviews the pending steps.'
                      : incomplete ? 'Finish your work with the requested final answer.'
                      : 'Review the invalid steps above and try again.'}
                  </div>
                )}
                <div className="rpt-guidance-note">
                  Make sure all symbolic constants use standard notation so the engine can parse them correctly.
                </div>
                <button
                  className="btn btn-primary btn-sm"
                  style={{ width: '100%', justifyContent: 'center', marginTop: 4 }}
                  onClick={() => navigate(`/solve/${report.question_id}`)}
                >
                  {isCorrect ? 'Solve Again' : 'Re-attempt'}
                </button>
                <button
                  className="btn btn-outline btn-sm"
                  style={{ width: '100%', justifyContent: 'center' }}
                  onClick={() => navigate('/questions')}
                >
                  Browse Questions
                </button>
              </div>
            </div>

          </aside>
        </div>
      </div>
    </div>
  );
}
