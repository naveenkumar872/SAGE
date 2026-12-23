const API_BASE = '/api';

function getToken() {
  return localStorage.getItem('token');
}

function authHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(url, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}${url}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
        ...options.headers,
      },
    });
  } catch {
    throw new Error('Unable to connect to the server. Please try again.');
  }
  if (res.status === 401 && !url.startsWith('/auth/')) {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/login';
    throw new Error('Session expired. Please log in again.');
  }
  let data;
  try {
    data = await res.json();
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    if (!res.ok) throw new Error(`Server unavailable or returned an invalid response (HTTP ${res.status}). Please try again.`);
    throw new Error('The server returned an invalid response.');
  }
  if (!res.ok) {
    const detail = Array.isArray(data?.detail) ? data.detail.map(item => item.msg).join(' - ') : data?.detail;
    throw new Error(detail || `Request failed (HTTP ${res.status}).`);
  }
  return data;
}

// Auth
export const signup = (body) => request('/auth/signup', { method: 'POST', body: JSON.stringify(body) });
export const login = (body) => request('/auth/login', { method: 'POST', body: JSON.stringify(body) });

// Questions
export const getQuestions = (difficulty, topic, page = 1, limit = 20) => {
  const params = new URLSearchParams();
  if (difficulty) params.append('difficulty', difficulty);
  if (topic && topic !== 'All') params.append('topic', topic);
  params.append('page', page);
  params.append('limit', limit);
  return request(`/questions?${params.toString()}`);
};
// Use the existing paginated API so filters and assignment selection cover the full bank.
export async function getQuestionBank() {
  const first = await getQuestions('', '', 1, 100);
  const questions = [...first.questions];
  for (let page = 2; page <= first.pages; page++) {
    const next = await getQuestions('', '', page, 100);
    questions.push(...next.questions);
  }
  return questions;
}
export const getQuestion = (id) => request(`/questions/${id}`);
export const getQuestionSolution = (id) => request(`/questions/${id}/solution`);
export const createQuestion = (body) => request('/questions', { method: 'POST', body: JSON.stringify(body) });
export const previewReference = body => request('/questions/reference', { method: 'POST', body: JSON.stringify(body) });
export const getReviews = () => request('/reviews');
export const resolveReview = (id, body) => request(`/reviews/${id}`, { method: 'POST', body: JSON.stringify(body) });
export const deleteQuestion = (id) => request(`/questions/${id}`, { method: 'DELETE' });
export const getQuestionAnswer = (id) => request(`/questions/${id}/answer`);
export const analyzeQuestion = (body) => request('/questions/analyze', { method: 'POST', body: JSON.stringify(body) });
export const formatNaturalQuestion = (question) => request('/questions/format-natural', { method: 'POST', body: JSON.stringify({ question }) });
export const parseExpressionImage = (image_b64) => request('/questions/parse-image', { method: 'POST', body: JSON.stringify({ image_b64 }) });
export const getSyllabusMeta = () => request('/questions/meta/syllabus');

// Validation
export const validateSteps = (body) => request('/validate', { method: 'POST', body: JSON.stringify(body) });
export const getHint = (body) => request('/hint', { method: 'POST', body: JSON.stringify(body) });
export const getStepHint = (body) => request('/step-hint', { method: 'POST', body: JSON.stringify(body) });
export const visionParse = (body) => request('/vision-parse', { method: 'POST', body: JSON.stringify(body) });

// Submissions
export const getSubmissions = () => request('/submissions');
export const getSubmission = (id) => request(`/submissions/${id}`);
export const deleteSubmission = (id) => request(`/submissions/${id}`, { method: 'DELETE' });
// Dashboard
export const getTeacherDashboard = (class_id) => request(`/dashboard/teacher${class_id ? `?class_id=${class_id}` : ''}`);
export const getStudentDashboard = () => request('/dashboard/student');

export const downloadTeacherReport = () => {
  const token = getToken();
  return fetch(`${API_BASE}/dashboard/teacher/report`, {
    headers: { Authorization: `Bearer ${token}` }
  }).then(res => {
    if (!res.ok) throw new Error("Failed to download report");
    return res.blob();
  }).then(blob => {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'student_performance_report.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
  });
};

// ── Classes ──────────────────────────────────────────────────────────────────
export const getClasses          = ()        => request('/classes');
export const getClass            = (id)      => request(`/classes/${id}`);
export const createClass         = (body)    => request('/classes', { method: 'POST', body: JSON.stringify(body) });
export const deleteClass         = (id)      => request(`/classes/${id}`, { method: 'DELETE' });
export const joinClass           = (body)    => request('/classes/join', { method: 'POST', body: JSON.stringify(body) });
export const removeMember        = (cid, sid)=> request(`/classes/${cid}/members/${sid}`, { method: 'DELETE' });

// ── Assignments ───────────────────────────────────────────────────────────────
export const getAssignments      = (class_id) => request(`/assignments${class_id ? `?class_id=${class_id}` : ''}`);
export const getAssignment       = (id)        => request(`/assignments/${id}`);
export const createAssignment    = (body)       => request('/assignments', { method: 'POST', body: JSON.stringify(body) });
export const deleteAssignment    = (id)         => request(`/assignments/${id}`, { method: 'DELETE' });
export const getQuestionWindowStatus = (id) => request(`/questions/${id}/window-status`);
export const getFlaggedSubmissions = () => request('/dashboard/teacher/flagged');
export const getQuestionStepAnalysis = (id) => request(`/dashboard/teacher/question/${id}/step-analysis`);

// ── Solution Unlock Requests ─────────────────────────────────────────────────
export const requestSolutionUnlock  = (questionId, body) => request(`/questions/${questionId}/request-unlock`, { method: 'POST', body: JSON.stringify(body) });
export const getUnlockStatus        = (questionId)       => request(`/questions/${questionId}/unlock-status`);
export const getUnlockRequests      = ()                  => request('/dashboard/unlock-requests');
export const decideUnlockRequest    = (requestId, action) => request(`/unlock-requests/${requestId}`, { method: 'PATCH', body: JSON.stringify({ action }) });

// ── Error profile ────────────────────────────────────────────────────────────
export const getStudentErrorProfile  = ()         => request('/dashboard/student/error-profile');
export const getStudentErrorProfileTeacher = (sid) => request(`/dashboard/teacher/student/${sid}/error-profile`);
export const getAssignmentLeaderboard = (id) => request(`/assignments/${id}/leaderboard`);
