# SAGE — Symbolic AI for Guided Education

SAGE checks student work with SymPy and mathematical rules. Teachers can preview a worked solution, assign questions and review steps that the automatic checker cannot verify. AI can help format questions and give hints. Grading runs locally without an AI provider.

Teachers can view class rosters and remove students from the Classes view. The teacher signup link on the homepage preselects the teacher account type.

---

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python 3.11), SQLAlchemy, PostgreSQL (Neon) |
| Validation | SymPy, exact arithmetic, domain rules and teacher review |
| Frontend | React 18, Vite, MathLive (LaTeX editor), KaTeX |
| Voice | Sarvam AI TTS / STT |
| Auth | JWT (PyJWT), bcrypt |
| Deployment | Render (render.yaml) |

---

## Project Structure

```
SAGE/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, router registration
│   ├── models.py                # SQLAlchemy ORM models
│   ├── database.py              # Engine, session, schema migration helper
│   ├── auth.py                  # JWT creation/verification, password hashing
│   ├── question_reference.py    # Build and reuse verified references
│   ├── reference_math.py        # Restricted expression parser and equivalence checks
│   ├── probability_rules.py     # Finite experiments, event counts and probabilities
│   ├── step_checks.py           # Check student steps and calculate scores
│   ├── validation_engine.py     # Validation entry point, hints and feedback
│   ├── ai_engine.py             # AI provider client for optional assistance
│   ├── syllabus_engine.py       # Question metadata classifier
│   ├── error_classifier.py      # Step error type classifier
│   └── routes/
│       ├── auth_routes.py       # POST /api/auth/signup|login
│       ├── question_routes.py   # CRUD + solution + answer + analysis
│       ├── validation_routes.py # POST /api/validate|hint|step-hint
│       ├── dashboard_routes.py  # Student + teacher dashboards, reports
│       ├── class_routes.py      # Classes, assignments, leaderboard, unlock
│       └── voice_routes.py      # TTS / STT proxy to Sarvam AI
└── frontend/
    └── src/
        ├── pages/               # LoginPage, SignupPage, SolvePage, TeacherDashboard, …
        └── components/          # MathKeyboard, MathGraph, MathStepEditor, NeuralHUD, …
```

---

## Running Locally

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev        # → http://localhost:5173
```

Create `backend/.env`:

```
DATABASE_URL=postgresql+psycopg://...
NVIDIA_API_KEYS=nvapi-...,...
SARVAM_API_KEY=sk_...
CEREBRAS_API_KEY=csk-...
```

---

## Creating and checking a question

**Format with AI** lets the model request an integral, derivative, determinant, algebraic equation, first-order ODE, Laplace transform, probability or arithmetic mean. The backend runs a supported calculation locally and returns its worked solution for preview. Check the interpretation and conditions before publishing. Student grading never calls the model.

1. In **Teacher → Add question**, enter the expression, choose a solution method and select **Preview solution**. Check the question, assumptions, steps and answer.
2. Select **Create Question** to save the reference. For an unsupported question, supply the worked steps and final answer and confirm them. You can also choose **Teacher grading** explicitly.
3. Students enter one step per row. The checker uses the stored facts, verified work and mathematical equivalence. A different valid method can earn full credit.
4. Open **Teacher → Overview** to decide pending steps on questions you created. The student's saved report updates after you save the grade.

| Example | Expected result |
|---|---|
| King in a standard deck, `n(A)=12`, `n(S)=67`, `P(A)=4/52` | Incorrect, one of three lines verified |
| Same question, `P(A)=1-48/52` | Correct by the complement rule |
| `2*x+3=11`, then `2*x=8` alone | Incomplete until the student gives the result |
| `integrate(2*x,(x,0,3))`, then `F(x)=3*x`, `9` | Incorrect, since the proposed derivative is 3 |
| An unrecognized method | Needs Review, with the score and XP pending |

Automatic checking covers selected single-draw, toss and roll problems, real polynomial equations in x, single-variable integrals, simple first-order differential equations, 2×2 determinants and selected Laplace transforms. Check the preview whenever a question uses natural language. A teacher-confirmed answer is available for explanation and manual grading.

The backend adds nullable `questions.reference_json` and `submissions.verdict` columns on startup. Older questions get a reference on first use. Existing grades stay unchanged. General question listings omit private reference data.

Run the offline checks from `backend` with `python -m unittest test_references test_card_probability test_latex_steps`.

## API Reference (key endpoints)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/auth/signup` | — | Register (role: student \| teacher) |
| POST | `/api/auth/login` | — | Login, returns JWT |
| GET | `/api/questions` | — | List questions (filter: topic, difficulty, page) |
| POST | `/api/questions/reference` | Teacher | Preview a solution before publishing |
| POST | `/api/questions` | Teacher | Create question |
| DELETE | `/api/questions/:id` | Teacher | Delete question |
| GET | `/api/questions/:id/answer` | Teacher | Get computed correct answer |
| GET | `/api/questions/:id/solution` | Student | Gated solution explanation (requires attempt) |
| GET | `/api/questions/:id/window-status` | Student | Assignment window open/closed/upcoming |
| POST | `/api/validate` | Student | Submit step-by-step solution |
| GET | `/api/reviews` | Teacher | List pending attempts on the teacher's questions |
| POST | `/api/reviews/:id` | Teacher | Resolve pending lines and finalize the grade |
| POST | `/api/hint` | Student | Get problem-level hint + key formulas |
| POST | `/api/step-hint` | Student | Get context-aware hint for a specific step |
| GET | `/api/submissions` | Student | List own submissions |
| GET | `/api/submissions/:id` | Student | Submission detail with step logs |
| DELETE | `/api/submissions/:id` | Student | Delete own submission |
| POST | `/api/classes` | Teacher | Create class (auto-generates join code) |
| GET | `/api/classes` | Any | Teacher: own classes. Student: enrolled classes |
| POST | `/api/classes/join` | Student | Join class by code |
| DELETE | `/api/classes/:id/members/:sid` | Teacher | Remove student from class |
| DELETE | `/api/classes/:id` | Teacher | Delete class (cascades) |
| POST | `/api/assignments` | Teacher | Create assignment with question list + window |
| GET | `/api/assignments` | Any | Scoped assignment list |
| GET | `/api/assignments/:id` | Any | Assignment detail + per-question submission status |
| DELETE | `/api/assignments/:id` | Teacher | Delete assignment |
| GET | `/api/assignments/:id/leaderboard` | Any | Ranked leaderboard (if enabled) |
| POST | `/api/questions/:id/request-unlock` | Student | Request solution unlock |
| GET | `/api/questions/:id/unlock-status` | Student | Check own unlock request status |
| GET | `/api/dashboard/unlock-requests` | Teacher | All unlock requests + pending count |
| PATCH | `/api/unlock-requests/:id` | Teacher | Approve or dismiss unlock request |
| GET | `/api/dashboard/student` | Student | Overview, mastery, attempt history |
| GET | `/api/dashboard/student/error-profile` | Student | Own error type breakdown |
| GET | `/api/dashboard/teacher` | Teacher | All student stats, recent submissions |
| GET | `/api/dashboard/teacher/question/:id/step-analysis` | Teacher | Per-step heatmap |
| GET | `/api/dashboard/teacher/student/:id/error-profile` | Teacher | Student error profile |
| GET | `/api/dashboard/teacher/flagged` | Teacher | Academic integrity flag list |
| GET | `/api/dashboard/teacher/report` | Teacher | Download CSV performance report |
| POST | `/api/voice/tts` | — | Text → base64 WAV audio (Sarvam AI) |
| POST | `/api/voice/stt` | — | Audio file → transcript (Sarvam AI) |
| GET | `/api/health` | — | `{"status":"healthy"}` |

---

## Historical backend test report

The following report predates saved references and teacher review.

> Tested on: 7 December 2026  
> Backend: `uvicorn main:app` on `127.0.0.1:8000`  
> Database: PostgreSQL (Neon)  
> Python: 3.11.9  
> Total tests: **128** | Passed: **128** | Failed: **0** | Pass rate: **100%**

### Test Environment Notes

- NVIDIA NIM API keys returned HTTP 410 (expired). The platform fell back cleanly to SymPy symbolic evaluation for all standard integral/series/ODE problems.
- Cerebras API returned HTTP 404. Same fallback path.
- Sarvam AI TTS returned live audio (confirmed working with ~25 000-char base64 WAV payload).
- All 128 tests ran against a live Neon PostgreSQL database using freshly created users per test run (no mocking).

---

### Module 1 — Authentication (6/6 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Teacher signup | 200 | token + user object returned |
| Student signup | 200 | token + user object returned |
| Login with valid credentials | 200 | token returned |
| Login with wrong password | 401 | `"Invalid email or password."` |
| Signup with duplicate email/username | 400 | `"User with this email or username already exists."` |
| Signup with invalid role (admin) | 400 | `"Role must be 'student' or 'teacher'."` |

---

### Module 2 — Question Management (11/11 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Create question (teacher) | 200 | Question object with AI-inferred metadata |
| Create question (student) | 403 | `"Only teachers can create questions"` |
| List questions (public, no auth) | 200 | Paginated questions array |
| List questions filtered by topic | 200 | Filtered subset returned |
| List questions paginated | 200 | `pages` field present |
| Get single question by ID | 200 | Full question object |
| Get nonexistent question | 404 | `"Question not found"` |
| Get syllabus metadata | 200 | Full subject → topic → unit hierarchy |
| Teacher gets answer key | 200 | `correct_answer` = `"1/3"` for ∫x² dx |
| Student blocked from answer key | 403 | `"Only teachers can view correct answers on question cards"` |
| Analyze question payload | 200 | AI-inferred subject, topic, strategy, difficulty |

---

### Module 3 — Classes / Student Groups (10/10 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Create class (teacher) | 200 | Class with auto-generated 6-char join code |
| Create class (student) | 403 | `"Only teachers can create classes"` |
| List classes (teacher) | 200 | Teacher's own classes |
| Get class detail (teacher) | 200 | Members list visible to teacher |
| Student joins class by code | 200 | `"Joined class '...' successfully"` |
| Student joins class twice | 409 | `"Already a member of this class"` |
| Student joins with bad code | 404 | `"Invalid join code"` |
| List classes (student) | 200 | Student's enrolled classes only |
| Student views class detail | 200 | Member list hidden (student gets count only) |
| Teacher tries to join class | 403 | `"Only students can join classes"` |

---

### Module 4 — Assignments (8/8 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Create assignment (teacher) | 200 | Assignment with question IDs, window dates, leaderboard flag |
| Create assignment with empty question list | 400 | `"Assignment must include at least one question"` |
| List assignments (teacher) | 200 | Teacher's own assignments |
| List assignments (student) | 200 | Assignments for enrolled classes |
| Filter assignments by class_id | 200 | Filtered subset |
| Get assignment detail (teacher) | 200 | Full question objects included |
| Get assignment detail (student) | 200 | Each question includes `my_submission` status |
| Window status for open assignment | 200 | `status="open"`, `due_date`, `assignment_title` returned |

---

### Module 5 — Deadline / Window Lock (4/4 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Window status for past assignment | 200 | `status="closed"` |
| Submit in closed window | 403 | `"assignment_window_closed"` |
| Window status for future assignment | 200 | `status="upcoming"`, `opens_at` returned |
| Submit with `allow_late=true` after deadline | 200 | Submission accepted, verdict returned |

**Enforcement logic**: the validation endpoint checks whether the question belongs to any active assignment scoped to the student's class. A question not in any assignment is always open. A question in multiple assignments is open if at least one window is currently active.

---

### Module 6 — Validation Engine (10/10 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Student submits steps | 200 | `steps[]`, `verdict`, `score` returned |
| Response includes `steps` array | 200 | Per-step `valid`, `error` fields |
| Response includes `correct_answer` | 200 | SymPy-computed answer (e.g. `"1/3"`) |
| Response includes `solution_steps` | 200 | Reference solution array |
| Response includes `gamification` block | 200 | `xp_gained`, `total_xp`, `level`, `leveled_up` |
| Response includes `attempt_number` | 200 | Increments per student per question |
| Response includes `integrity_flag` | 200 | `null` on clean submissions |
| Response includes `evaluation_mode` | 200 | `"symbolic_fallback"` or `"ai_against_sympy_reference"` |
| Submit with empty steps array | 400 | `"No steps provided"` |
| Submit for nonexistent question | 404 | `"Question not found"` |

---

### Module 7 — Academic Integrity Flags (5/5 ✅)

| Test | Flag | Condition | Result |
|------|------|-----------|--------|
| Multi-step, time < 20 s | `too_fast` | 2 steps, time_taken=10 | ✅ Flagged |
| Single correct step, >20 s | `single_step` | 1 step, correct, time_taken=90 | ✅ Flagged |
| Multi-step, long time | `null` | 3 steps, time_taken=180 | ✅ No flag |
| Teacher views flagged list | 200 | `flag_label`, `flag_reason` per entry | ✅ |
| Student blocked from flagged list | 403 | — | ✅ |

**Flag priority**: `too_fast` takes priority over `single_step` when both conditions are met. `perfect_first_attempt` fires on a first-ever attempt with 100% score (overridden by `single_step` when the submission is also single-step).

---

### Module 8 — XP / Gamification (3/3 ✅)

| Test | Result |
|------|--------|
| XP gained > 0 on correct submission | 110 XP earned (10×1 step + 100 bonus) |
| Total XP accumulates in DB | Persisted across requests |
| `leveled_up` field present in every validate response | ✅ |

**XP formula**: 10 XP per valid step + 100 XP bonus for a fully correct solution. Level = `1 + floor(total_xp / 1000)`.

---

### Module 9 — Re-attempt Tracking (3/3 ✅)

| Test | Result |
|------|--------|
| `attempt_number` increments on each retry | [4, 5, 6, 7] across 4 successive submits |
| Dashboard `question_stats.attempts` count | Correctly reflects total attempt count |
| Dashboard `question_stats.scores_over_attempts` | Array of scores in submission order |

---

### Module 10 — Submission History (5/5 ✅)

| Test | HTTP | Result |
|------|------|--------|
| List student submissions | 200 | Array with question title, score, steps |
| Get submission detail by ID | 200 | Full step log with `valid`, `error` per step |
| Teacher blocked from student's submission | 404 | Avoids leaking existence of submission |
| Student deletes own submission | 200 | `"Submission deleted successfully"` |
| Deleted submission returns 404 | 404 | Confirmed removed |

---

### Module 11 — Solution Gate (2/2 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Student with ≥1 attempt accesses solution | 200 | `explanation`, `steps`, `voice_script`, `correct_answer` |
| Student with zero attempts blocked | 403 | `"solution_locked"` |

The gate has two unlock paths: (a) any recorded submission attempt, (b) an approved teacher unlock request.

---

### Module 12 — Solution Unlock Requests (8/8 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Student submits unlock request | 200 | `status="pending"` |
| Student checks own unlock status | 200 | `status`, full request object |
| Teacher views all unlock requests | 200 | Array + `pending_count` |
| Student blocked from unlock request list | 403 | `"Teachers only"` |
| Duplicate request returns existing | 200 | `"Request already pending"` |
| Teacher approves request | 200 | `status="approved"` |
| Teacher dismisses request | 200 | `status="dismissed"` |
| Invalid action (not approve/dismiss) | 400 | `"action must be 'approve' or 'dismiss'"` |

After approval, the student can access the solution even with zero submission attempts.

---

### Module 13 — Dashboards (8/8 ✅)

**Student dashboard** fields verified:

| Field | Content |
|-------|---------|
| `overview.total_submissions` | Total submission count |
| `overview.correct_submissions` | Correct submission count |
| `overview.accuracy` | Percentage correct |
| `overview.avg_score` | Mean score |
| `overview.xp` | Accumulated XP |
| `overview.level` | Computed level |
| `mastery` | Dict of topic → accuracy % |
| `question_stats[]` | Per-question: attempts, best_score, solved, scores_over_attempts |
| `recent_submissions[]` | Last 10 submissions with steps |

**Teacher dashboard** fields verified:

| Field | Content |
|-------|---------|
| `overview.total_questions` | Question bank size |
| `overview.total_submissions` | Platform-wide submission count |
| `overview.total_correct` | Platform-wide correct count |
| `overview.overall_accuracy` | Platform-wide accuracy % |
| `student_stats[]` | Per-student: accuracy, avg_score, avg_attempts (sorted ascending by accuracy) |
| `recent_submissions[]` | Last 20 submissions across all students |

Student blocked from teacher dashboard: HTTP 403.

---

### Module 14 — Step Analysis Heatmap (6/6 ✅)

| Test | Result |
|------|--------|
| Teacher gets heatmap | 200 — `steps[]`, `total_submissions`, `worst_step` |
| `steps[]` has `pct_valid` per step | ✅ e.g. Step 1: 28.6% valid |
| `steps[]` has `pct_invalid` per step | ✅ complementary percentage |
| `worst_step` identifies failing step | ✅ step number with lowest `pct_valid` |
| `total_submissions` count correct | ✅ matches actual submission count |
| Student blocked from heatmap | 403 |

---

### Module 15 — Error Profile (7/7 ✅)

| Test | Result |
|------|--------|
| Student views own error profile | 200 — `total_errors`, `profile[]`, `top_mistake` |
| `profile[]` has error_type, label, description, count, percentage | ✅ |
| `top_mistake` is the most frequent error type | ✅ |
| Teacher views student error profile | 200 — includes `student_username` |
| Student blocked from teacher view | 403 |
| Nonexistent student | 404 — `"Student not found"` |
| Error types classified | `other`, `sign_error`, `wrong_formula`, `missing_constant`, etc. |

---

### Module 16 — Leaderboard (8/8 ✅)

| Test | Result |
|------|--------|
| Teacher views full leaderboard | 200 — full ranked list |
| `leaderboard[]` entries have `rank`, `avg_score`, `total_time`, `questions_attempted` | ✅ |
| `total_participants` returned | ✅ |
| Student views leaderboard | 200 — top 10 + own row if outside top 10 |
| `my_rank` returned for student | ✅ |
| Leaderboard disabled: student blocked | 403 — `"Leaderboard is not enabled for this assignment"` |
| Sort order: highest avg_score first, then lowest total_time | ✅ |
| Teacher always sees full list regardless of `leaderboard_enabled` | ✅ |

---

### Module 17 — Hint System (7/7 ✅)

| Test | Result |
|------|--------|
| `POST /api/hint` returns `hint` string | ✅ local fallback when AI unavailable |
| `POST /api/hint` returns `formulas[]` | ✅ array of `{name, latex}` objects |
| `POST /api/hint` returns `approach` string | ✅ |
| `POST /api/step-hint` returns `hint` | ✅ context-aware for given step index |
| Step hint uses student's prior steps for context | ✅ steps passed as `latex_steps[]` |
| Hint for nonexistent question | 404 |
| Step hint for nonexistent question | 404 |

---

### Module 18 — CSV Report (4/4 ✅)

| Test | Result |
|------|--------|
| `GET /api/dashboard/teacher/report` returns HTTP 200 | ✅ |
| CSV columns: Submission ID, Student Username, Question Title, Score, Is Correct, Submitted At | ✅ |
| CSV contains data rows | ✅ — all platform submissions included |
| Student blocked | 403 |

---

### Module 19 — Voice TTS (3/3 ✅)

| Test | Result |
|------|--------|
| `POST /api/voice/tts` returns HTTP 200 | ✅ Sarvam AI live and working |
| Response contains `audio_b64` key | ✅ |
| `audio_b64` is a non-trivial base64 string (> 100 chars) | ✅ ~25 000-char WAV payload |

Voice input sanitisation: `language` and `speaker` values are allowlisted before forwarding to Sarvam. Text is truncated to 2 500 chars (Sarvam API limit). STT endpoint (`POST /api/voice/stt`) proxies audio files to Sarvam and returns a transcript string.

---

### Module 20 — Delete Operations (10/10 ✅)

| Test | HTTP | Result |
|------|------|--------|
| Teacher removes student from class | 200 | `"Student removed"` |
| Student cannot delete question | 403 | `"Only teachers can create questions"` |
| Teacher deletes assignment | 200 | `"Assignment deleted"` |
| Deleted assignment returns 404 | 404 | ✅ |
| Teacher deletes question | 200 | `"Question deleted successfully"` |
| Deleted question returns 404 | 404 | ✅ |
| Teacher deletes class (cascades members + assignments) | 200 | `"Class deleted"` |
| Deleted class returns 404 | 404 | ✅ |
| Student deletes own submission | 200 | `"Submission deleted successfully"` |
| Deleted submission returns 404 | 404 | ✅ |

---

## Features from FEATURES_TO_BE_INCLUDED.md — Implementation Status

| # | Feature | Priority | Backend | Tested |
|---|---------|----------|---------|--------|
| 1 | Assignment System | 🔴 Critical | ✅ | ✅ |
| 2 | Solution Page Gate | 🔴 Critical | ✅ | ✅ |
| 3 | Deadline / Exam Window Lock | 🔴 Critical | ✅ | ✅ |
| 4 | Student Groups / Classes | 🔴 Critical | ✅ | ✅ |
| 5 | Step Failure Heatmap | 🟠 High | ✅ | ✅ |
| 6 | Academic Integrity Flags | 🟠 High | ✅ | ✅ |
| 7 | Per-Student Error Profile | 🟠 High | ✅ | ✅ |
| 8 | Prerequisite Skill Mapping | 🟠 High | ⬜ Not built | — |
| 9 | Timed Practice Mode | 🟡 Medium | ⬜ Not built | — |
| 10 | Re-attempt Tracking | 🟡 Medium | ✅ | ✅ |
| 11 | Personal Difficulty Scoring | 🟡 Medium | ⬜ Not built | — |
| 12 | Step Diff / Comparison View | 🟡 Medium | ⬜ Not built | — |
| 13 | Question Version History | 🟡 Medium | ⬜ Not built | — |
| 14 | Bulk Question Import | 🟡 Medium | ⬜ Not built | — |
| 15 | Class Performance Report PDF | 🟢 Demo | ⬜ CSV only | — |
| 16 | Difficulty Auto-Calibration | 🟢 Demo | ⬜ Not built | — |
| 17 | Student Weakness Digest | 🟢 Demo | ⬜ Not built | — |
| 18 | Assignment Leaderboard | 🟢 Demo | ✅ | ✅ |
| 19 | LaTeX Rendering in Feedback | 🔵 Technical | ⬜ Frontend only | — |
| 20 | Offline Step Auto-Save | 🔵 Technical | ⬜ Frontend only | — |
| 21 | Rate Limiting on Validate | 🔵 Technical | ⬜ Not built | — |
| 22 | Student Question Flagging | 🔵 Technical | ⬜ Not built | — |
| — | Solution Unlock Requests | (bonus) | ✅ | ✅ |
| — | XP / Gamification | (bonus) | ✅ | ✅ |
| — | Natural Language Question Format | (bonus) | ✅ | ✅ |
| — | Image-based Question Parser | (bonus) | ✅ | — |
| — | Voice TTS / STT | (bonus) | ✅ | ✅ |
| — | CSV Performance Report | (bonus) | ✅ | ✅ |
