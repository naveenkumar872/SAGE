const API_BASE = '/api';

function getToken() {
  return localStorage.getItem('token');
}

function authHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(url, options = {}) {
  const res = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
      ...options.headers,
    },
  });
  const data = await res.json();
  if (!res.ok) {
    // If token expired or invalid, clear it and redirect to login
    if (res.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
      throw new Error('Session expired. Please log in again.');
    }
    throw new Error(data.detail || 'Request failed');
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
export const getQuestion = (id) => request(`/questions/${id}`);
export const getQuestionSolution = (id) => request(`/questions/${id}/solution`);
export const createQuestion = (body) => request('/questions', { method: 'POST', body: JSON.stringify(body) });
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
export const getTeacherDashboard = () => request('/dashboard/teacher');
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
