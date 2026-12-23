import ProblemStatement from '../components/ProblemStatement';
import ReferencePreview from '../components/ReferencePreview';
import ReviewQueue from '../components/ReviewQueue';
import ClassMembers from '../components/ClassMembers';
import ScoreHistory from '../components/ScoreHistory';
import { useFeedback } from '../feedback';
import { Icon, Metrics, PageLoading, PageTitle } from '../components/Interface';
import { useDashboardView } from '../navigation';
import { Fragment, useEffectEvent, useEffect, useRef, useState } from 'react';
import '../mathlive';
import MathKeyboard from '../components/MathKeyboard';
import {
  analyzeQuestion, createQuestion, previewReference, deleteQuestion, downloadTeacherReport,
  formatNaturalQuestion, getQuestionAnswer, getQuestionBank,
  getTeacherDashboard, parseExpressionImage,
  // Classes + Assignments
  getClasses, createClass, deleteClass,
  getAssignments, createAssignment, deleteAssignment,
  // Integrity
  getFlaggedSubmissions,
  // Step analysis
  getQuestionStepAnalysis,
  // Unlock requests
  getUnlockRequests, decideUnlockRequest,
  // Error profile
  getStudentErrorProfileTeacher,
} from '../api';

const BUILDER_LIBRARY = [
  { id: 'task_fourier',         label: 'Find the Fourier Series of',         value: 'Find the Fourier Series of' },
  { id: 'task_laplace',         label: 'Find the Laplace Transform of',       value: 'Find the Laplace Transform of' },
  { id: 'task_inverse_laplace', label: 'Find the Inverse Laplace Transform of', value: 'Find the Inverse Laplace Transform of' },
  { id: 'fx',         label: 'f(x)=',          value: 'f(x)=' },
  { id: 'expr_x2',    label: 'x**2',            value: 'x**2' },
  { id: 'expr_sinx',  label: 'sin(x)',          value: 'sin(x)' },
  { id: 'expr_cosx',  label: 'cos(x)',          value: 'cos(x)' },
  { id: 'expr_expx',  label: 'exp(x)',          value: 'exp(x)' },
  { id: 'interval_pi',      label: 'on (-pi, pi)', value: 'on (-pi, pi)' },
  { id: 'interval_half_pi', label: 'on (0, pi)',   value: 'on (0, pi)' },
  { id: 'note_even', label: 'where f(-x)=f(x)',  value: 'where f(-x)=f(x)' },
  { id: 'note_odd',  label: 'where f(-x)=-f(x)', value: 'where f(-x)=-f(x)' },
];

const DEFAULT_FORM = {
  title: '', problem_expr: '', problem_image: null, difficulty: '',
  topic: '', subject: '', unit_name: '', problem_type: '',
  concept_tags: [], hints: [''], allow_copy_paste: true,
};


/* -- Step Heatmap component ------------------------------------------------ */
function StepHeatmap({ data }) {
  if (!data || !data.steps || data.steps.length === 0) {
    return (
      <div className="heatmap-empty">
        <p>No step data yet. Students need to submit answers first.</p>
      </div>
    );
  }
  return (
    <div className="heatmap-wrap">
      <div className="heatmap-meta">
        <span>{data.total_submissions} submission{data.total_submissions !== 1 ? 's' : ''}</span>
        {data.worst_step != null && (
          <span className="heatmap-worst">
            Highest failure at Step {data.worst_step}
          </span>
        )}
      </div>
      <div className="heatmap-bars">
        {data.steps.map(s => {
          const pctValid = s.pct_valid;
          const color = pctValid >= 80
            ? 'var(--color-success)'
            : pctValid >= 50
            ? 'var(--color-warning)'
            : 'var(--color-danger)';
          return (
            <div key={s.step} className="heatmap-bar-col">
              <div className="heatmap-bar-track">
                <div
                  className="heatmap-bar-fill"
                  style={{ height: `${pctValid}%`, background: color }}
                  title={`Step ${s.step}: ${pctValid}% valid (${s.valid}/${s.total})`}
                />
              </div>
              <div className="heatmap-bar-label">{pctValid}%</div>
              <div className="heatmap-bar-step">S{s.step}</div>
            </div>
          );
        })}
      </div>
      <div className="heatmap-legend">
        <span style={{ color: 'var(--color-success)' }}>&#9646; &ge;80% pass</span>
        <span style={{ color: 'var(--color-warning)' }}>&#9646; 50-79%</span>
        <span style={{ color: 'var(--color-danger)' }}>&#9646; &lt;50% (needs reteaching)</span>
      </div>
    </div>
  );
}

export default function TeacherDashboard() {
  const { tab, setTab, title, description } = useDashboardView('teacher');
  const { ask, notify } = useFeedback();
  const [questionSearch, setQuestionSearch] = useState('');
  const [assignmentSearch, setAssignmentSearch] = useState('');
  const [filter, setFilter] = useState('');
  const [dashboard,        setDashboard]        = useState(null);
  const [questions,        setQuestions]        = useState([]);
  const [loading,          setLoading]          = useState(true);
  const [form,             setForm]             = useState(DEFAULT_FORM);
  const [preview, setPreview] = useState(null);
  const reference = preview?.form === form ? preview.data : null;
  const [analysis,         setAnalysis]         = useState(null);
  const [analyzing,        setAnalyzing]        = useState(false);
  const [formError,        setFormError]        = useState('');
  const [formSuccess,      setFormSuccess]      = useState('');
  const [submitting,       setSubmitting]       = useState(false);
  const [revealedAnswers,  setRevealedAnswers]  = useState({});
  const [loadingAnswer,    setLoadingAnswer]    = useState(null);
  const [builderItems,     setBuilderItems]     = useState([]);
  const [customToken,      setCustomToken]      = useState('');
  const [imageParseLoading,setImageParseLoading]= useState(false);
  const [naturalQuestion,  setNaturalQuestion]  = useState('');
  const [formattingNatural,setFormattingNatural]= useState(false);

  const imageInputRef = useRef(null);
  const mathFieldRef  = useRef(null);


  const [classes,          setClasses]          = useState([]);
  const [classLoading,     setClassLoading]     = useState(false);
  const [newClassName,     setNewClassName]     = useState('');
  const [classError,       setClassError]       = useState('');
  const [classSuccess,     setClassSuccess]     = useState('');
  const [openClassId,      setOpenClassId]      = useState(null);

  const [assignments,      setAssignments]      = useState([]);
  const [assignLoading,    setAssignLoading]    = useState(false);
  const [assignError,      setAssignError]      = useState('');
  const [assignSuccess,    setAssignSuccess]    = useState('');
  const [aForm, setAForm] = useState({
    title: '', class_id: '', question_ids: [],
    start_date: '', due_date: '', allow_late: false, leaderboard_enabled: false,
  });
  const [selectedClassId,  setSelectedClassId]  = useState('');  // filter

  // ── Integrity flags state ─────────────────────────────────────────────────
  const [flagged,        setFlagged]        = useState([]);
  const [flagLoading,    setFlagLoading]    = useState(false);

  // ── Class filter state (dashboard tab) ───────────────────────────────────
  const [filterClassId,  setFilterClassId]  = useState('');  // '' = all classes

  // ── Unlock requests state ─────────────────────────────────────────────────
  const [unlockReqs,     setUnlockReqs]     = useState([]);
  const [unlockLoading,  setUnlockLoading]  = useState(false);
  const [decidingId,     setDecidingId]     = useState(null);

  // ── Step analysis state ───────────────────────────────────────────────────
  const [stepAnalysis,     setStepAnalysis]     = useState({});   // { [qid]: data | 'loading' | null }
  const [openHeatmapId,    setOpenHeatmapId]    = useState(null); // which card is expanded

  // ── Student error profile state ───────────────────────────────────────────
  const [studentProfiles,  setStudentProfiles]  = useState({}); // { [student_id]: data | 'loading' }
  const [openProfileId,    setOpenProfileId]    = useState(null);


  useEffect(() => {
    const mf = mathFieldRef.current; if (!mf) return;
    if (mf.getValue('latex') !== form.problem_expr)
      mf.setValue(form.problem_expr, { suppressChangeNotifications: true });
  }, [form.problem_expr, tab, loading]);

  useEffect(() => {
    const mf = mathFieldRef.current; if (!mf) return;
    const onInput = () => {
      const val = mf.getValue('latex');
      setForm(c => ({ ...c, problem_expr: val }));
    };
    mf.addEventListener('input', onInput);
    return () => mf.removeEventListener('input', onInput);
  }, [tab, loading]);

  const handleInsertSymbol = (latex) => {
    const mf = mathFieldRef.current;
    if (mf) { mf.insert(latex); setForm(c => ({ ...c, problem_expr: mf.getValue('latex') })); }
  };


  const refreshData = useEffectEvent(() => loadData());
  useEffect(() => { refreshData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      await Promise.all([
        getTeacherDashboard(filterClassId).then(setDashboard).catch(err => { setDashboard(null); notify(err.message); }),
        getQuestionBank().then(setQuestions),
      ]);
    } catch (err) { notify(err.message); }
    finally { setLoading(false); }
  };

  const refreshTab = useEffectEvent(() => {
    if (['dashboard','classes','assignments'].includes(tab)) loadClasses();
    if (tab === 'assignments') loadAssignments();
    if (tab === 'integrity')   loadFlagged();
    if (tab === 'unlocks')     loadUnlockReqs();
  });
  useEffect(() => { refreshTab(); }, [tab]);

  const loadClasses = async () => {
    setClassLoading(true);
    try { const data = await getClasses(); setClasses(data.classes || []); }
    catch (err) { notify(err.message); }
    finally { setClassLoading(false); }
  };

  const loadAssignments = async (cid = selectedClassId) => {
    setAssignLoading(true);
    try {
      const data = await getAssignments(cid || undefined);
      setAssignments(data.assignments || []);
    } catch (err) { notify(err.message); }
    finally { setAssignLoading(false); }
  };

  const loadFlagged = async () => {
    setFlagLoading(true);
    try { const data = await getFlaggedSubmissions(); setFlagged(data.flagged || []); }
    catch (err) { notify(err.message); }
    finally { setFlagLoading(false); }
  };

  const loadUnlockReqs = async () => {
    setUnlockLoading(true);
    try { const data = await getUnlockRequests(); setUnlockReqs(data.requests || []); }
    catch (err) { notify(err.message); }
    finally { setUnlockLoading(false); }
  };

  const handleDecide = async (reqId, action) => {
    setDecidingId(reqId);
    try {
      await decideUnlockRequest(reqId, action);
      await loadUnlockReqs();
    } catch (err) { notify(err.message); }
    finally { setDecidingId(null); }
  };

  const handleToggleHeatmap = async (qid) => {
    // Toggle off
    if (openHeatmapId === qid) { setOpenHeatmapId(null); return; }
    setOpenHeatmapId(qid);
    // Already loaded
    if (stepAnalysis[qid] && stepAnalysis[qid] !== 'loading') return;
    // Fetch
    setStepAnalysis(prev => ({ ...prev, [qid]: 'loading' }));
    try {
      const data = await getQuestionStepAnalysis(qid);
      setStepAnalysis(prev => ({ ...prev, [qid]: data }));
    } catch (err) {
      notify(err.message);
      setStepAnalysis(prev => ({ ...prev, [qid]: null }));
    }
  };

  const handleToggleProfile = async (sid) => {
    if (openProfileId === sid) { setOpenProfileId(null); return; }
    setOpenProfileId(sid);
    if (studentProfiles[sid] && studentProfiles[sid] !== 'loading') return;
    setStudentProfiles(prev => ({ ...prev, [sid]: 'loading' }));
    try {
      const data = await getStudentErrorProfileTeacher(sid);
      setStudentProfiles(prev => ({ ...prev, [sid]: data }));
    } catch (err) {
      notify(err.message);
      setStudentProfiles(prev => ({ ...prev, [sid]: null }));
    }
  };


  const handleCreateClass = async (e) => {
    e.preventDefault();
    setClassError(''); setClassSuccess('');
    if (!newClassName.trim()) { setClassError('Enter a class name.'); return; }
    try {
      await createClass({ name: newClassName.trim() });
      setNewClassName('');
      setClassSuccess('Class created successfully.');
      loadClasses();
    } catch (err) { setClassError(err.message); }
  };

  const handleDeleteClass = async (id) => {
    if (!await ask('Delete this class and all its assignments?')) return;
    try {
      await deleteClass(id);
      if (openClassId === id) setOpenClassId(null);
      if (String(id) === selectedClassId) setSelectedClassId('');
      if (String(id) === aForm.class_id) setAForm(current => ({ ...current, class_id: '' }));
      if (String(id) === filterClassId) {
        setFilterClassId('');
        setDashboard(await getTeacherDashboard());
      }
      loadClasses();
    }
    catch (err) { notify(err.message); }
  };


  const handleCreateAssignment = async (e) => {
    e.preventDefault();
    setAssignError(''); setAssignSuccess('');
    if (aForm.start_date && aForm.due_date && aForm.start_date >= aForm.due_date) { setAssignError('The due date must be after the start date.'); return; }
    if (!aForm.title.trim())    { setAssignError('Enter a title.'); return; }
    if (!aForm.class_id)        { setAssignError('Select a class.'); return; }
    if (!aForm.question_ids.length) { setAssignError('Select at least one question.'); return; }
    try {
      await createAssignment({
        title:               aForm.title.trim(),
        class_id:            parseInt(aForm.class_id),
        question_ids:        aForm.question_ids,
        start_date:          aForm.start_date || null,
        due_date:            aForm.due_date   || null,
        allow_late:          aForm.allow_late,
        leaderboard_enabled: aForm.leaderboard_enabled,
      });
      setAForm({ title: '', class_id: '', question_ids: [], start_date: '', due_date: '', allow_late: false, leaderboard_enabled: false });
      setAssignSuccess('Assignment created.');
      loadAssignments();
    } catch (err) { setAssignError(err.message); }
  };

  const handleDeleteAssignment = async (id) => {
    if (!await ask('Delete this assignment?')) return;
    try { await deleteAssignment(id); loadAssignments(); }
    catch (err) { notify(err.message); }
  };

  const toggleQuestionId = (qid) => {
    setAForm(f => ({
      ...f,
      question_ids: f.question_ids.includes(qid)
        ? f.question_ids.filter(id => id !== qid)
        : [...f.question_ids, qid],
    }));
  };


  useEffect(() => {
    if (form.title.trim().length < 4 || form.problem_expr.trim().length < 3) { setAnalysis(null); return; }
    const t = setTimeout(runAnalysis, 350);
    return () => clearTimeout(t);
  }, [form.title, form.problem_expr, form.topic]);

  const runAnalysis = useEffectEvent(async () => {
    setAnalyzing(true);
    try { const r = await analyzeQuestion(form); setAnalysis(r.analysis); }
    catch (err) { console.error(err); }
    finally { setAnalyzing(false); }
  });

  const updateField = (field, value) => setForm(c => ({ ...c, [field]: value }));


  const syncBuilder = (items) => {
    const expr = items.map(i => i.value).join(' ').replace(/\s+/g, ' ').trim();
    setBuilderItems(items);
    setForm(c => ({ ...c, problem_expr: expr || c.problem_expr }));
  };

  const addBuilderBlock = (block) => syncBuilder([
    ...builderItems,
    { ...block, uid: `${block.id}-${Date.now()}-${Math.random().toString(36).slice(2,7)}` },
  ]);

  const removeBuilderItem = (uid) => {
    const next = builderItems.filter(i => i.uid !== uid);
    setBuilderItems(next);
    setForm(c => ({ ...c, problem_expr: next.map(i => i.value).join(' ').trim() }));
  };

  const addCustomToken = () => {
    const val = customToken.trim(); if (!val) return;
    addBuilderBlock({ id: `custom-${Date.now()}`, uid: `custom-${Date.now()}`, label: val, value: val });
    setCustomToken('');
  };

  const handleDragStart = (e, block) => e.dataTransfer.setData('application/json', JSON.stringify(block));
  const handleDrop = (e) => {
    e.preventDefault();
    const block = JSON.parse(e.dataTransfer.getData('application/json'));
    if (block) addBuilderBlock(block);
  };


  const handleImageUpload = (e) => {
    const file = e.target.files?.[0]; if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => updateField('problem_image', ev.target.result);
    reader.readAsDataURL(file); e.target.value = '';
  };

  const handleParseImage = async () => {
    if (!form.problem_image) return;
    setImageParseLoading(true);
    try {
      const raw = form.problem_image.split(',')[1] ?? form.problem_image;
      const result = await parseExpressionImage(raw);
      if (result.expression) {
        setForm(f => ({
          ...f, problem_expr: result.expression,
          title: result.title || f.title, topic: result.topic || f.topic,
          difficulty: result.difficulty || f.difficulty,
        }));
      } else { setFormError(result.error || 'Could not extract expression from image.'); }
    } catch (err) { setFormError(err.message); }
    finally { setImageParseLoading(false); }
  };


  const handleFormatNatural = async () => {
    if (!naturalQuestion.trim()) { setFormError('Enter a question first.'); return; }
    setFormattingNatural(true); setFormError(''); setFormSuccess('');
    try {
      const result = await formatNaturalQuestion(naturalQuestion.trim());
      const f = result.fields || {};
      const formatted = {
        ...form,
        title: f.title || form.title, problem_expr: f.problem_expr || naturalQuestion,
        difficulty: f.difficulty || form.difficulty, topic: f.topic || form.topic,
        subject: f.subject || form.subject, unit_name: f.unit_name || form.unit_name,
        problem_type: f.problem_type || form.problem_type,
        concept_tags: Array.isArray(f.concept_tags) ? f.concept_tags : form.concept_tags,
        hints: Array.isArray(f.hints) && f.hints.length ? f.hints : form.hints,
      };
      setForm(formatted);
      setPreview(result.tool_result ? { form: formatted, data: result.tool_result } : null);
      setBuilderItems([]);
      setFormSuccess(result.tool_result ? 'SymPy checked the calculation. Review the question and solution below.'
        : result.source === 'ai' ? 'Fields formatted by AI.' : 'Fields formatted locally.');
    } catch (err) { setFormError(err.message); }
    finally { setFormattingNatural(false); }
  };


  const handleCreate = async (e) => {
    e.preventDefault(); setFormError(''); setFormSuccess(''); setSubmitting(true);
    try {
      const payload = {
        ...form,
        difficulty: form.difficulty || undefined, topic: form.topic || undefined,
        subject: form.subject || undefined, unit_name: form.unit_name || undefined,
        hints: form.hints.filter(h => h.trim()),
      };
      if (!payload.problem_expr.trim()) throw new Error('Enter a question expression first.');
      if (!reference) {
        const data = await previewReference(payload);
        setPreview({ form, data });
        return;
      }
      if (reference.status !== 'verified') {
        const inputs = new FormData(e.currentTarget);
        payload.teacher_answer = inputs.get('teacherAnswer');
        payload.teacher_steps = inputs.get('teacherSteps').split(/\r?\n/);
        payload.confirm_manual = inputs.has('confirmManual');
      }
      await createQuestion(payload);
      setPreview(null);
      setFormSuccess('Question created successfully.');
      setForm(DEFAULT_FORM); setAnalysis(null); setBuilderItems([]); setNaturalQuestion('');
      await loadData();
    } catch (err) { setFormError(err.message); }
    finally { setSubmitting(false); }
  };


  const handleDelete = async (qid) => {
    if (!await ask('Delete this question?')) return;
    try { await deleteQuestion(qid); await loadData(); }
    catch (err) { console.error(err); }
  };


  const handleReveal = async (qid) => {
    if (revealedAnswers[qid]) {
      setRevealedAnswers(p => { const n = { ...p }; delete n[qid]; return n; }); return;
    }
    setLoadingAnswer(qid);
    try {
      const data = await getQuestionAnswer(qid);
      setRevealedAnswers(p => ({ ...p, [qid]: data.correct_answer || 'Unable to compute.' }));
    } catch (err) { setRevealedAnswers(p => ({ ...p, [qid]: 'Error: ' + err.message })); }
    finally { setLoadingAnswer(null); }
  };

  if (loading) return <PageLoading/>;

  const findQuestions = query => questions.filter(q => [q.id, q.title, q.topic, q.subject, q.problem_expr]
    .some(value => String(value ?? '').toLowerCase().includes(query.trim().toLowerCase())));
  const filtered = dashboard?.student_stats.filter(s => s.username.toLowerCase().includes(filter.trim().toLowerCase()));
  const ov = dashboard?.overview || {};

  return (
    <div className="page">
      <div className="container">


        <PageTitle section="Teaching" title={title} description={description}>
          {tab === 'dashboard' && <>
            {classes.length > 0 && <select className="topic-filter" aria-label="Filter by class" value={filterClassId} onChange={async e => {
              const id = e.target.value;
              setLoading(true);
              try { setDashboard(await getTeacherDashboard(id)); setFilterClassId(id); }
              catch (error) { notify(error.message); }
              finally { setLoading(false); }
            }}><option value="">All classes</option>{classes.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}
            <button className="btn btn-outline" onClick={async () => { try { await downloadTeacherReport(); } catch { notify("Report download failed."); } }}><Icon name="save"/>Export CSV report</button>
            <button className="btn btn-primary" onClick={() => setTab("assignments")}>Manage assignments<Icon name="arrow"/></button>
          </>}
          {tab === "integrity" && <button className="btn btn-outline" onClick={loadFlagged}>Refresh</button>}
          {tab === "unlocks" && <>
            <span className="badge badge-navy">{unlockReqs.filter(r => r.status === "pending").length} pending</span>
            <button className="btn btn-outline" onClick={loadUnlockReqs}>Refresh</button>
          </>}
          {tab === "questions" && <button className="btn btn-primary" onClick={() => setTab("create")}><Icon name="create"/>Add question</button>}
        </PageTitle>
        {tab === "dashboard" && dashboard && <Metrics items={[
          ["bank","Questions",ov.total_questions],["assignments","Submissions",ov.total_submissions],
          ["tick","Correct",ov.total_correct],["target","Accuracy",ov.overall_accuracy + "%"],
        ]}/>}

        {tab === 'dashboard' && !dashboard && (
          <div className="q-empty" role="alert">
            <h2>Class performance could not be loaded</h2>
            <button className="btn btn-outline" onClick={loadData}>Try again</button>
          </div>
        )}
        {tab === 'dashboard' && dashboard && (
          <ReviewQueue onGraded={loadData}/>
        )}
        {tab === 'dashboard' && dashboard && (
          <div className="tchr-dash-layout">
            <ScoreHistory teacher attempts={dashboard.recent_submissions}/>
            <main className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">Student Performance</span>
                <input type="search" className="table-filter" value={filter} aria-label="Filter students" placeholder="Filter students…" onChange={e => setFilter(e.target.value)} />
              </div>
              <div style={{ overflowX: 'auto' }}>
                {dashboard.student_stats.length === 0 ? (
                  <div className="dash-empty">
                    <h3>No submissions yet</h3>
                    <p>Create a class and share its join code with students to get started.</p>
                    <button className="btn btn-primary btn-sm" onClick={() => setTab("classes")}>Manage classes</button>
                  </div>
                ) : !filtered.length ? <div className="dash-empty" role="status">No matches. Try another search.</div> : (
                  <table className="data-table adaptive-table">
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Submissions</th>
                        <th>Correct</th>
                        <th>Accuracy</th>
                        <th>Avg Score</th>
                        <th>Avg Attempts</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filtered.map(s => (
                        <Fragment key={s.id}>
                          <tr style={{ cursor: 'pointer' }} onClick={() => handleToggleProfile(s.id)}>
                            <td data-label="Student" style={{ fontWeight: 600, color: 'var(--ink-900)' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                <span style={{ color: 'var(--ink-300)', fontSize: '0.72rem' }}>
                                  {openProfileId === s.id ? '▲' : '▼'}
                                </span>
                                <button className="row-name" aria-expanded={openProfileId === s.id}>{s.username}</button>
                              </div>
                            </td>
                            <td data-label="Submissions" style={{ fontFamily: 'var(--font-mono)', fontSize: '0.88rem' }}>{s.total_submissions}</td>
                            <td data-label="Correct" style={{ color: 'var(--color-success)', fontWeight: 700 }}>{s.correct_submissions}</td>
                            <td data-label="Accuracy" style={{ fontWeight: 700 }}><meter min="0" max="100" value={s.accuracy} aria-label="Accuracy"/> {s.accuracy}%</td>
                            <td data-label="Avg Score" style={{ color: 'var(--color-primary)', fontWeight: 700 }}>{s.avg_score}</td>
                            <td data-label="Avg Attempts" style={{ fontFamily: 'var(--font-mono)', fontSize: '0.88rem', color: 'var(--ink-400)' }}>
                              {s.avg_attempts ?? '—'}×
                            </td>
                          </tr>
                          {openProfileId === s.id && (
                            <tr key={`${s.id}-profile`}>
                              <td colSpan={6} style={{ padding: 0, background: 'var(--surface-page)' }}>
                                <div className="student-profile-expand">
                                  {studentProfiles[s.id] === 'loading' ? (
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 16px' }}>
                                      <div className="solve-spinner" style={{ width: 16, height: 16 }} />
                                      <span style={{ fontSize: '0.82rem', color: 'var(--ink-400)' }}>Loading error profile...</span>
                                    </div>
                                  ) : !studentProfiles[s.id] || studentProfiles[s.id].total_errors === 0 ? (
                                    <p style={{ padding: '10px 16px', margin: 0, fontSize: '0.82rem', color: 'var(--ink-400)' }}>
                                      No classified errors yet — student needs to make more attempts.
                                    </p>
                                  ) : (
                                    <div style={{ padding: '12px 16px' }}>
                                      <div style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em', color: 'var(--ink-400)', marginBottom: 8 }}>
                                        Top mistakes &mdash; {studentProfiles[s.id].total_errors} errors classified
                                      </div>
                                      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                                        {studentProfiles[s.id].profile.slice(0, 4).map((e, i) => (
                                          <div key={e.error_type} className="student-profile-chip">
                                            <span className="student-profile-chip-rank">{i + 1}</span>
                                            <div>
                                              <div style={{ fontWeight: 700, fontSize: '0.82rem', color: 'var(--ink-900)' }}>{e.label}</div>
                                              <div style={{ fontSize: '0.72rem', color: 'var(--ink-400)' }}>{e.count}× &mdash; {e.percentage}%</div>
                                            </div>
                                          </div>
                                        ))}
                                      </div>
                                      {studentProfiles[s.id].top_mistake && (
                                        <div style={{ marginTop: 8, fontSize: '0.78rem', color: 'var(--ink-500)', fontStyle: 'italic' }}>
                                          Most common: "{studentProfiles[s.id].top_mistake.description}"
                                        </div>
                                      )}
                                    </div>
                                  )}
                                </div>
                              </td>
                            </tr>
                          )}
                        </Fragment>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </main>

            <aside>
              <div className="solve-panel" style={{ position: 'sticky', top: 88 }}>
                <div className="solve-panel-header">
                  <span className="solve-panel-title">Recent Submissions</span>
                  <span className="solve-panel-meta">{dashboard.recent_submissions.length}</span>
                </div>
                <div className="dash-recent-list">
                  {!dashboard.recent_submissions.length && (
                    <div className="dash-empty">
                      <p>Student scores will appear here after the first submission.</p>
                    </div>
                  )}
                  {dashboard.recent_submissions.slice(0, 15).map(s => (
                    <div key={s.id} className="dash-sub-card">
                      <div className="dash-sub-top">
                        <span className="dash-sub-title">{s.student}</span>
                        <span className="dash-sub-score" style={{ color: s.score == null ? 'var(--color-warning)' : s.score >= 60 ? 'var(--color-success)' : 'var(--color-danger)' }}>
                          {s.score == null ? 'Pending' : Math.round(s.score) + '%'}
                        </span>
                      </div>
                      <p style={{ fontSize: '0.78rem', color: 'var(--ink-400)', margin: '0 0 6px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {s.question}
                      </p>
                      {s.score != null && <div className="dash-sub-bar">
                        <div className="dash-sub-bar-fill" style={{ width: `${s.score}%`, background: s.score >= 60 ? 'var(--color-success)' : 'var(--color-danger)' }} />
                      </div>}
                    </div>
                  ))}
                </div>
              </div>
            </aside>
          </div>
        )}

        {/* CREATE */}
        {tab === 'create' && (
          <div className="tchr-create-layout">

            {/* Form */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">Question Builder</span>
              </div>
              <div style={{ padding: 24 }}>
                <form onSubmit={handleCreate}>
                  {formError   && <div role="alert" className="auth-error" style={{ marginBottom: 16 }}>{formError}</div>}
                  {formSuccess && <div role="status" className="tchr-success">{formSuccess}</div>}

                  {/* Natural language */}
                  <div className="form-group">
                    <label htmlFor="field-natural-language-input">Natural Language Input</label>
                    <textarea id="field-natural-language-input"
                      value={naturalQuestion}
                      onChange={e => setNaturalQuestion(e.target.value)}
                      placeholder="e.g. A coin is tossed once. What is the probability of getting heads?"
                      rows={3}
                      style={{ resize: 'vertical' }}
                    />
                    <button
                      type="button" className="btn btn-secondary btn-sm"
                      style={{ marginTop: 8 }}
                      onClick={handleFormatNatural} disabled={formattingNatural}
                    >
                      {formattingNatural ? 'Formatting...' : 'Format with AI'}
                    </button>
                  </div>

                  {/* Title */}
                  <div className="form-group">
                    <label htmlFor="field-title">Title</label>
                    <input id="field-title" value={form.title} onChange={e => updateField('title', e.target.value)} placeholder="Question title" required />
                  </div>

                  {/* Drag & drop builder */}
                  <div className="form-group">
                    <label>Expression Builder</label>
                    <div className="tchr-builder-tokens">
                      {BUILDER_LIBRARY.map(block => (
                        <button
                          key={block.id} type="button"
                          className="tchr-token-chip"
                          draggable onDragStart={e => handleDragStart(e, block)}
                          onClick={() => addBuilderBlock(block)}
                        >
                          {block.label}
                        </button>
                      ))}
                    </div>
                    <div
                      className="tchr-drop-zone"
                      onDragOver={e => e.preventDefault()}
                      onDrop={handleDrop}
                    >
                      {builderItems.length === 0 ? (
                        <span className="tchr-drop-hint">Drag tokens here or click them above</span>
                      ) : (
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                          {builderItems.map(item => (
                            <button key={item.uid} type="button" className="tchr-active-token" onClick={() => removeBuilderItem(item.uid)}>
                              {item.label} ×
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                    <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                      <input aria-label="Custom expression token" value={customToken} onChange={e => setCustomToken(e.target.value)} placeholder="Custom token…" style={{ flex: 1 }} />
                      <button type="button" className="btn btn-outline btn-sm" onClick={addCustomToken}>Add</button>
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setBuilderItems([]); updateField('problem_expr', ''); }}>Clear</button>
                    </div>
                  </div>

                  {/* Math field */}
                  <div className="form-group">
                    <label>Expression (SymPy compatible)</label>
                    <math-field
                      aria-label="Question expression"
                      ref={mathFieldRef}
                      style={{
                        width: '100%', display: 'block',
                        background: 'var(--surface-white)',
                        border: '1.5px solid var(--border-medium)',
                        borderRadius: 'var(--radius-md)',
                        padding: '10px 14px', fontSize: '1.05rem',
                        color: 'var(--ink-900)', minHeight: 56,
                        '--caret-color': 'var(--color-primary)',
                        '--selection-background-color': '#dbeafe',
                      }}
                    />
                    <div style={{ marginTop: 10, border: '1px solid var(--border-light)', borderRadius: 'var(--radius-md)', overflow: 'hidden' }}>
                      <MathKeyboard onInsert={handleInsertSymbol} />
                    </div>
                  </div>

                  {/* Image upload */}
                  <div className="form-group">
                    <label>Expression Image (optional)</label>
                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                      <input ref={imageInputRef} type="file" aria-label="Expression image" accept="image/*" style={{ display: 'none' }} onChange={handleImageUpload} />
                      <button type="button" className="btn btn-outline btn-sm" onClick={() => imageInputRef.current?.click()}>Upload Image</button>
                      {form.problem_image && (
                        <>
                          <button type="button" className="btn btn-secondary btn-sm" onClick={handleParseImage} disabled={imageParseLoading}>
                            {imageParseLoading ? 'Parsing...' : 'Parse Expression'}
                          </button>
                          <button type="button" className="btn btn-ghost btn-sm" onClick={() => updateField('problem_image', null)}>Remove</button>
                        </>
                      )}
                    </div>
                    {form.problem_image && (
                      <img src={form.problem_image} alt="Expression" style={{ marginTop: 10, maxWidth: '100%', maxHeight: 160, borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-light)', objectFit: 'contain' }} />
                    )}
                  </div>

                  {/* Topic + Difficulty */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                    <div className="form-group">
                      <label htmlFor="field-topic">Topic</label>
                      <input id="field-topic" value={form.topic} onChange={e => updateField('topic', e.target.value)} placeholder="Auto-detected" />
                    </div>
                    <div className="form-group">
                      <label htmlFor="field-difficulty">Difficulty</label>
                      <select id="field-difficulty" value={form.difficulty} onChange={e => updateField('difficulty', e.target.value)}>
                        <option value="">Auto (AI)</option>
                        <option value="easy">Easy</option>
                        <option value="medium">Medium</option>
                        <option value="hard">Hard</option>
                      </select>
                    </div>
                  </div>

                  <div className="form-group">
                    <label htmlFor="question-domain">Solution method</label>
                    <select id="question-domain" value={form.problem_type} onChange={e => updateField('problem_type', e.target.value)}>
                      <option value="">Auto-detect</option>
                      {['stats','algebra','integral','ode','matrix','transform','manual'].includes(form.problem_type) || !form.problem_type
                        ? null : <option value={form.problem_type}>{form.problem_type}</option>}
                      <option value="stats">Probability or mean</option>
                      <option value="algebra">Equation in x</option>
                      <option value="integral">Integral</option>
                      <option value="ode">Differential equation</option>
                      <option value="matrix">Matrix</option>
                      <option value="transform">Transform</option>
                      <option value="manual">Teacher grading</option>
                    </select>
                  </div>
                  {reference && <ReferencePreview reference={reference}/>}
                  <button type="submit" className="btn btn-primary" style={{ width: '100%', justifyContent: 'center', marginTop: 8 }} disabled={submitting}>
                    {submitting ? 'Working…' : reference ? 'Create Question' : 'Preview solution'}
                  </button>
                </form>
              </div>
            </div>

            {/* Analysis preview */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div className="solve-panel">
                <div className="solve-panel-header">
                  <span className="solve-panel-title">AI Analysis</span>
                  <span className={`badge ${analyzing ? 'badge-yellow' : 'badge-green'}`}>{analyzing ? 'Analyzing…' : 'Ready'}</span>
                </div>
                <div style={{ padding: 16 }}>
                  {analysis ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                      <div className="tchr-analysis-row">
                        <span className="solve-telem-label">Strategy</span>
                        <span className="tchr-analysis-value">{analysis.strategy}</span>
                      </div>
                      <div className="tchr-analysis-row">
                        <span className="solve-telem-label">Confidence</span>
                        <span className="tchr-analysis-value" style={{ color: 'var(--color-primary)' }}>{Math.round((analysis.confidence || 0) * 100)}%</span>
                      </div>
                      {(analysis.concept_tags || []).length > 0 && (
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 4 }}>
                          {analysis.concept_tags.map(tag => (
                            <span key={tag} className="badge badge-teal" style={{ fontSize: '0.72rem' }}>{tag}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  ) : (
                    <p style={{ fontSize: '0.85rem', color: 'var(--ink-400)', margin: 0 }}>
                      Fill in the title and expression to see AI analysis.
                    </p>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* QUESTIONS */}
        {tab === 'questions' && (
          <div>
            <input className="bank-filter" type="search" aria-label="Search question bank" placeholder="Search by ID, title, topic or expression" value={questionSearch} onChange={e => setQuestionSearch(e.target.value)}/>
            {questions.length > 0 && !findQuestions(questionSearch).length && <p role="status">No matching questions.</p>}
            {questions.length === 0 ? (
              <div className="dash-empty" style={{ minHeight: 280 }}>
                <div className="dash-empty-icon">&#x222B;</div>
                <p>No questions yet. Add one from the builder.</p>
                <button className="btn btn-primary btn-sm" onClick={() => setTab('create')}>Add Question</button>
              </div>
            ) : (
              <div className="q-grid">
                {findQuestions(questionSearch).map((q, i) => (
                  <div key={q.id} className="q-card" style={{ animationDelay: `${i * 0.03}s` }}>
                    <div className="q-card-top">
                      <div>
                        <h3 className="q-card-title">{q.title}</h3>
                        <span className="q-card-subject">{q.subject} · {q.topic}</span>
                      </div>
                      <span className={`badge badge-${q.difficulty === 'easy' ? 'green' : q.difficulty === 'hard' ? 'red' : 'yellow'}`}>
                        {q.difficulty || 'auto'}
                      </span>
                    </div>

                    <div className="q-problem-block"><ProblemStatement value={q.problem_expr}/></div>

                    {q.problem_image && (
                      <img src={q.problem_image} alt="Expression" className="q-problem-img" />
                    )}

                    <div className="q-actions teacher-actions">
                      <button
                        className={`btn btn-sm${revealedAnswers[q.id] ? ' btn-secondary' : ' btn-outline'}`}
                        style={{ flex: 1, justifyContent: 'center' }}
                        onClick={() => handleReveal(q.id)}
                        disabled={loadingAnswer === q.id}
                      >
                        {loadingAnswer === q.id ? 'Computing...' : revealedAnswers[q.id] ? 'Hide Answer' : 'Reveal Answer'}
                      </button>
                      <button
                        className={`btn btn-sm${openHeatmapId === q.id ? ' btn-secondary' : ' btn-outline'}`}
                        style={{ flex: 1, justifyContent: 'center' }}
                        onClick={() => handleToggleHeatmap(q.id)}
                      >
                        {openHeatmapId === q.id ? 'Hide Analysis' : 'Step Analysis'}
                      </button>
                      <button
                        className="btn btn-sm"
                        style={{ color: 'var(--color-danger)', borderColor: 'var(--color-danger)', background: 'transparent' }}
                        onClick={() => handleDelete(q.id)}
                      >
                        Delete
                      </button>
                    </div>

                    {revealedAnswers[q.id] && (
                      <div className="q-answer-reveal">
                        <span className="q-answer-label">Answer</span>
                        <div className="q-answer-value"><ProblemStatement value={revealedAnswers[q.id]}/></div>
                      </div>
                    )}

                    {/* Step Failure Heatmap */}
                    {openHeatmapId === q.id && (
                      <div className="heatmap-panel">
                        <div className="heatmap-panel-header">
                          <span className="solve-telem-label">Step Failure Heatmap</span>
                          <span style={{ fontSize: '0.75rem', color: 'var(--ink-400)' }}>
                            Which step does the class fail at most?
                          </span>
                        </div>
                        {stepAnalysis[q.id] === 'loading' ? (
                          <div style={{ display: 'flex', justifyContent: 'center', padding: 16 }}>
                            <div className="solve-spinner" style={{ width: 24, height: 24 }} />
                          </div>
                        ) : (
                          <StepHeatmap data={stepAnalysis[q.id]} />
                        )}
                      </div>
                    )}

                    <div style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid var(--border-light)' }}>
                      <span style={{ fontSize: '0.72rem', color: 'var(--ink-300)' }}>ID #{q.id}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* CLASSES */}
        {tab === 'classes' && (
          <div className="tchr-create-layout">

            {/* Create class form */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">Create a Class</span>
              </div>
              <div style={{ padding: 20 }}>
                {classError   && <div role="alert" className="auth-error" style={{ marginBottom: 12 }}>{classError}</div>}
                {classSuccess && <div role="status" className="tchr-success">{classSuccess}</div>}
                <form onSubmit={handleCreateClass} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label htmlFor="field-class-name">Class Name</label>
                    <input id="field-class-name"
                      value={newClassName}
                      onChange={e => setNewClassName(e.target.value)}
                      placeholder="e.g. Section A — 2026 Batch"
                      required
                    />
                  </div>
                  <button type="submit" className="btn btn-primary btn-sm" style={{ alignSelf: 'flex-start' }}>
                    Create Class
                  </button>
                </form>
              </div>

              {/* Existing classes */}
              <div className="solve-panel-header" style={{ borderTop: '1px solid var(--border-light)', borderBottom: '1px solid var(--border-light)' }}>
                <span className="solve-panel-title">Your Classes</span>
                <span className="solve-panel-meta">{classes.length}</span>
              </div>
              <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
                {classLoading ? (
                  <p style={{ fontSize: '0.88rem', color: 'var(--ink-400)' }}>Loading...</p>
                ) : classes.length === 0 ? (
                  <div className="dash-empty"><p>No classes yet. Create your first one above.</p></div>
                ) : classes.map(cls => (
                  <div key={cls.id} className="tchr-class-card">
                    <div className="tchr-class-info">
                      <span className="tchr-class-name">{cls.name}</span>
                      <span className="tchr-class-meta">{cls.member_count} student{cls.member_count !== 1 ? 's' : ''}</span>
                    </div>
                    <div className="tchr-class-right">
                      <div className="tchr-join-code">
                        <span className="tchr-join-label">Join code</span>
                        <code className="tchr-join-value">{cls.join_code}</code>
                        <button className="btn btn-ghost btn-sm" onClick={async () => {
                          try { await navigator.clipboard.writeText(cls.join_code); notify("Join code copied."); }
                          catch { notify("Select the join code to copy it manually."); }
                        }}>Copy</button>
                      </div>
                      <button className="btn btn-outline btn-sm" aria-expanded={openClassId === cls.id}
                        aria-controls={`class-members-${cls.id}`}
                        onClick={() => setOpenClassId(current => current === cls.id ? null : cls.id)}>
                        {openClassId === cls.id ? 'Hide students' : 'View students'}
                      </button>
                      <button
                        className="btn btn-ghost btn-sm"
                        style={{ color: 'var(--color-danger)', padding: '4px 10px' }}
                        onClick={() => handleDeleteClass(cls.id)}
                      >
                        Delete
                      </button>
                    </div>
                    <div id={`class-members-${cls.id}`} className="tchr-class-members-container" hidden={openClassId !== cls.id}>
                      {openClassId === cls.id && <ClassMembers classId={cls.id} className={cls.name}
                        onMemberRemoved={id => setClasses(current => current.map(item =>
                          item.id === id ? { ...item, member_count: item.member_count - 1 } : item))}/>}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Info panel */}
            <div className="solve-panel" style={{ padding: 20, alignSelf: 'start' }}>
              <div className="solve-panel-header">
                <span className="solve-panel-title">How Classes Work</span>
              </div>
              <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
                {[
                  { n: '1', text: 'Create a class and give it a meaningful name (e.g. your section and year).' },
                  { n: '2', text: 'Share the 6-character join code with your students. They enter it on their dashboard.' },
                  { n: '3', text: 'Create assignments scoped to this class with optional deadlines.' },
                  { n: '4', text: 'Students in the class only see their assigned questions during the active window.' },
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

        {/* ASSIGNMENTS */}
        {tab === 'assignments' && (
          <div className="tchr-create-layout">

            {/* Create assignment form */}
            <div className="solve-panel">
              <div className="solve-panel-header">
                <span className="solve-panel-title">Create Assignment</span>
              </div>
              <div style={{ padding: 20 }}>
                {assignError   && <div role="alert" className="auth-error" style={{ marginBottom: 12 }}>{assignError}</div>}
                {assignSuccess && <div role="status" className="tchr-success">{assignSuccess}</div>}

                <form onSubmit={handleCreateAssignment} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label htmlFor="field-assignment-title">Assignment Title</label>
                    <input id="field-assignment-title"
                      value={aForm.title}
                      onChange={e => setAForm(f => ({ ...f, title: e.target.value }))}
                      placeholder="e.g. Week 3 — Fourier Series Practice"
                      required
                    />
                  </div>

                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label htmlFor="field-assign-to-class">Assign to Class</label>
                    <select id="field-assign-to-class"
                      value={aForm.class_id}
                      onChange={e => setAForm(f => ({ ...f, class_id: e.target.value }))}
                      required
                    >
                      <option value="">Select a class…</option>
                      {classes.map(c => (
                        <option key={c.id} value={c.id}>{c.name}</option>
                      ))}
                    </select>
                    {classes.length === 0 && (
                      <p style={{ fontSize: '0.78rem', color: 'var(--ink-400)', marginTop: 4 }}>
                        No classes yet.{' '}
                        <button type="button" className="btn btn-ghost btn-sm" style={{ padding: 0, color: 'var(--color-primary)' }} onClick={() => setTab('classes')}>
                          Create one first →
                        </button>
                      </p>
                    )}
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                    <div className="form-group" style={{ marginBottom: 0 }}>
                      <label htmlFor="field-start-date-optional">Start Date (optional)</label>
                      <input id="field-start-date-optional"
                        type="datetime-local"
                        value={aForm.start_date}
                        onChange={e => setAForm(f => ({ ...f, start_date: e.target.value }))}
                      />
                    </div>
                    <div className="form-group" style={{ marginBottom: 0 }}>
                      <label htmlFor="field-due-date-optional">Due Date (optional)</label>
                      <input id="field-due-date-optional"
                        type="datetime-local"
                        value={aForm.due_date}
                        onChange={e => setAForm(f => ({ ...f, due_date: e.target.value }))}
                      />
                    </div>
                  </div>

                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px 20px' }}>
                    <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.88rem', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={aForm.allow_late}
                        onChange={e => setAForm(f => ({ ...f, allow_late: e.target.checked }))}
                      />
                      Allow late submissions
                    </label>
                    <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.88rem', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={aForm.leaderboard_enabled}
                        onChange={e => setAForm(f => ({ ...f, leaderboard_enabled: e.target.checked }))}
                      />
                      Show leaderboard
                    </label>
                  </div>

                  {/* Question picker */}
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label>Select Questions ({aForm.question_ids.length} selected)</label>
                    <input type="search" className="bank-filter" aria-label="Find questions to assign" placeholder="Find a question by ID, title or topic" value={assignmentSearch} onChange={e => setAssignmentSearch(e.target.value)}/>
                    <div className="tchr-question-picker">
                      {questions.length === 0 ? (
                        <p style={{ fontSize: '0.85rem', color: 'var(--ink-400)', padding: 12 }}>No questions in bank yet.</p>
                      ) : !findQuestions(assignmentSearch).length ? <p role="status">No matching questions.</p> : findQuestions(assignmentSearch).map(q => (
                        <label key={q.id} className={`tchr-question-pick-row${aForm.question_ids.includes(q.id) ? ' selected' : ''}`}>
                          <input
                            type="checkbox"
                            checked={aForm.question_ids.includes(q.id)}
                            onChange={() => toggleQuestionId(q.id)}
                          />
                          <div style={{ flex: 1, minWidth: 0 }}>
                            <div style={{ fontWeight: 600, fontSize: '0.88rem', color: 'var(--ink-900)', overflowWrap: 'anywhere' }}>{q.title}</div>
                            <div style={{ fontSize: '0.75rem', color: 'var(--ink-400)' }}>#{q.id} · {q.topic}</div>
                          </div>
                          <span className={`badge badge-${q.difficulty === 'easy' ? 'green' : q.difficulty === 'hard' ? 'red' : 'yellow'}`} style={{ fontSize: '0.68rem', flexShrink: 0 }}>
                            {q.difficulty || 'auto'}
                          </span>
                        </label>
                      ))}
                    </div>
                  </div>

                  <button type="submit" className="btn btn-primary" style={{ justifyContent: 'center' }}>
                    Create Assignment
                  </button>
                </form>
              </div>
            </div>

            {/* Existing assignments */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div className="solve-panel">
                <div className="solve-panel-header">
                  <span className="solve-panel-title">Existing Assignments</span>
                  {classes.length > 0 && <select aria-label="Filter assignments by class" className="topic-filter" disabled={assignLoading} value={selectedClassId} onChange={e => { setSelectedClassId(e.target.value); loadAssignments(e.target.value); }}><option value="">All classes</option>{classes.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}
                </div>
                <div style={{ padding: 12, display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {assignLoading ? (
                    <p style={{ fontSize: '0.88rem', color: 'var(--ink-400)', padding: 8 }}>Loading...</p>
                  ) : assignments.length === 0 ? (
                    <div className="dash-empty" style={{ minHeight: 100 }}><p>No assignments yet.</p></div>
                  ) : assignments.map(a => (
                    <div key={a.id} className="tchr-assign-card">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.92rem', color: 'var(--ink-900)' }}>{a.title}</div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--ink-400)', marginTop: 2 }}>
                            {a.question_count} question{a.question_count !== 1 ? 's' : ''}
                            {a.due_date ? ` · Due ${new Date(a.due_date).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}` : ' · No deadline'}
                          </div>
                        </div>
                        <span className={`badge ${a.status === 'active' ? 'badge-green' : a.status === 'upcoming' ? 'badge-yellow' : 'badge-gray'}`}>
                          {a.status}
                        </span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 8 }}>
                        <button
                          className="btn btn-ghost btn-sm"
                          style={{ color: 'var(--color-danger)', padding: '4px 10px', fontSize: '0.78rem' }}
                          onClick={() => handleDeleteAssignment(a.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ════════════ TAB: INTEGRITY FLAGS ════════════ */}
        {tab === 'integrity' && (
          <div>
            {/* Legend */}
            <div className="integrity-legend">
              <div className="integrity-legend-item">
                <span className="badge badge-red" style={{ fontSize: '0.72rem' }}>Single Step Answer</span>
                <span>Only one step submitted and marked correct</span>
              </div>
              <div className="integrity-legend-item">
                <span className="badge badge-yellow" style={{ fontSize: '0.72rem' }}>Submitted Too Fast</span>
                <span>Completed in under 20 seconds</span>
              </div>
              <div className="integrity-legend-item">
                <span className="badge badge-navy" style={{ fontSize: '0.72rem' }}>Perfect First Attempt</span>
                <span>First attempt with 100% score</span>
              </div>
            </div>

            {flagLoading ? (
              <div className="solve-loading" style={{ minHeight: 160 }}><div className="solve-spinner" /></div>
            ) : flagged.length === 0 ? (
              <div className="dash-empty" style={{ minHeight: 200, background: 'var(--surface-white)', border: '1px solid var(--border-light)', borderRadius: 'var(--radius-lg)' }}>
                <div className="dash-empty-icon" style={{ fontSize: '2rem' }}>&#x2714;</div>
                <p style={{ fontWeight: 600, color: 'var(--ink-700)' }}>No flagged submissions</p>
                <p>All submissions look clean so far.</p>
              </div>
            ) : (
              <div className="solve-panel">
                <div className="solve-panel-header">
                  <span className="solve-panel-title">Needs Review</span>
                  <span className="solve-panel-meta">{flagged.length} submission{flagged.length !== 1 ? 's' : ''}</span>
                </div>
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Question</th>
                        <th>Flag</th>
                        <th>Reason</th>
                        <th>Score</th>
                        <th>Time</th>
                        <th>Submitted</th>
                      </tr>
                    </thead>
                    <tbody>
                      {flagged.map(f => (
                        <tr key={f.id} className="integrity-row">
                          <td style={{ fontWeight: 600, color: 'var(--ink-900)' }}>{f.student}</td>
                          <td style={{ maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: 'var(--ink-700)' }}>
                            {f.question}
                          </td>
                          <td>
                            <span className={`badge ${
                              f.flag === 'single_step'           ? 'badge-red'    :
                              f.flag === 'too_fast'              ? 'badge-yellow' :
                              f.flag === 'perfect_first_attempt' ? 'badge-navy'   : 'badge-gray'
                            }`} style={{ fontSize: '0.72rem', whiteSpace: 'nowrap' }}>
                              {f.flag_label}
                            </span>
                          </td>
                          <td style={{ fontSize: '0.82rem', color: 'var(--ink-400)', maxWidth: 240, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            {f.flag_reason}
                          </td>
                          <td style={{ fontWeight: 700, color: f.is_correct ? 'var(--color-success)' : 'var(--color-danger)' }}>
                            {f.score == null ? 'Pending' : f.score + '%'}
                          </td>
                          <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem', color: 'var(--ink-400)' }}>
                            {f.time_taken > 0 ? `${f.time_taken}s` : '—'}
                          </td>
                          <td style={{ fontSize: '0.78rem', color: 'var(--ink-400)', whiteSpace: 'nowrap' }}>
                            {new Date(f.submitted_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ════════════ TAB: UNLOCK REQUESTS ════════════ */}
        {tab === 'unlocks' && (
          <div>
            {unlockLoading ? (
              <div className="solve-loading" style={{ minHeight: 160 }}><div className="solve-spinner" /></div>
            ) : unlockReqs.length === 0 ? (
              <div className="dash-empty" style={{ minHeight: 200, background: 'var(--surface-white)', border: '1px solid var(--border-light)', borderRadius: 'var(--radius-lg)' }}>
                <div className="dash-empty-icon"><Icon name="unlocks" size={32}/></div>
                <p style={{ fontWeight: 600, color: 'var(--ink-700)' }}>No unlock requests</p>
                <p>When a student requests a worked solution, you can approve or dismiss it here.</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {/* Pending first */}
                {['pending', 'approved', 'dismissed'].map(statusGroup => {
                  const group = unlockReqs.filter(r => r.status === statusGroup);
                  if (group.length === 0) return null;
                  return (
                    <div key={statusGroup}>
                      <div style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em', color: 'var(--ink-400)', marginBottom: 8 }}>
                        {statusGroup === 'pending' ? 'Awaiting Review' : statusGroup === 'approved' ? 'Approved' : 'Dismissed'}
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                        {group.map(r => (
                          <div key={r.id} className={`unlock-req-card unlock-req-${r.status}`}>
                            <div className="unlock-req-top">
                              <div style={{ flex: 1, minWidth: 0 }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                                  <div className="navbar-avatar" style={{ width: 28, height: 28, fontSize: '0.72rem', flexShrink: 0 }}>
                                    {r.student_name.slice(0, 2).toUpperCase()}
                                  </div>
                                  <span style={{ fontWeight: 700, fontSize: '0.92rem', color: 'var(--ink-900)' }}>{r.student_name}</span>
                                  <span className={`badge ${r.status === 'pending' ? 'badge-yellow' : r.status === 'approved' ? 'badge-green' : 'badge-gray'}`} style={{ fontSize: '0.68rem' }}>
                                    {r.status}
                                  </span>
                                </div>
                                <div style={{ fontSize: '0.82rem', color: 'var(--ink-600)', marginBottom: r.note ? 8 : 0 }}>
                                  Requesting unlock for: <strong>{r.question_title}</strong>
                                </div>
                                {r.note && (
                                  <div className="unlock-req-note">
                                    <span style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--ink-400)' }}>Student note</span>
                                    <p style={{ margin: '3px 0 0', fontSize: '0.85rem', color: 'var(--ink-700)', fontStyle: 'italic' }}>"{r.note}"</p>
                                  </div>
                                )}
                                <div style={{ fontSize: '0.72rem', color: 'var(--ink-400)', marginTop: 6 }}>
                                  Requested {new Date(r.created_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
                                  {r.resolved_at && ` · Resolved ${new Date(r.resolved_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })}`}
                                </div>
                              </div>

                              {r.status === 'pending' && (
                                <div style={{ display: 'flex', gap: 8, flexShrink: 0, alignSelf: 'flex-start' }}>
                                  <button
                                    className="btn btn-primary btn-sm"
                                    onClick={() => handleDecide(r.id, 'approve')}
                                    disabled={decidingId === r.id}
                                  >
                                    {decidingId === r.id ? '...' : 'Approve'}
                                  </button>
                                  <button
                                    className="btn btn-ghost btn-sm"
                                    style={{ color: 'var(--ink-400)' }}
                                    onClick={() => handleDecide(r.id, 'dismiss')}
                                    disabled={decidingId === r.id}
                                  >
                                    Dismiss
                                  </button>
                                </div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
