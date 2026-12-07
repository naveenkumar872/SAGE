# SAGE — Features To Be Included

> This document lists all features that need to be integrated into the current SAGE platform
> to make it a unique, classroom-grade tool that is structurally different from ChatGPT or Gemini.
>
> Current state: SAGE validates student math steps using SymPy + LLM and monitors students.
> Target state: SAGE is classroom infrastructure — teachers assign, students attempt, the system analyses reasoning at the step level.

---

## Priority Legend

| Symbol | Meaning |
|---|---|
| 🔴 | Critical — without these SAGE is not a classroom tool |
| 🟠 | High Value — makes SAGE demonstrably better than ChatGPT for a teacher |
| 🟡 | Product Depth — makes SAGE a complete platform |
| 🟢 | Demo Value — impresses an external audience |
| 🔵 | Technical Integrity — makes the platform trustworthy |

---

## 🔴 Critical Features

### 1. Assignment System
**What:** Teacher creates an assignment, selects questions from the bank, sets a due date, and assigns it to a class or group. Students only see the assigned questions during the active window. The solve page is locked before the start date and after the deadline.

**Why it matters:** This is the single feature that separates SAGE from a practice website. Without it, there is no structured relationship between teacher and student — just a shared question bank.

**What needs to be built:**
- `assignments` table: id, teacher_id, class_id, title, start_date, due_date, status
- `assignment_questions` join table: assignment_id, question_id, order
- Teacher UI: create assignment, pick questions, set dates, assign to class
- Student UI: "My Assignments" view showing active, upcoming, and past assignments
- Backend: enforce window lock on `/api/validate` and `/solve/:id`

---

### 2. Solution Page Gate
**What:** Students cannot access `/solution/:id` unless they have at least one recorded submission attempt on that question. Currently any student can navigate directly to the solution without attempting the problem.

**Why it matters:** This is a core product principle. SAGE is a learning tool, not a homework answer service. Gating the solution enforces that students must attempt before they can see the worked answer.

**What needs to be built:**
- Backend: `GET /api/questions/:id/solution` checks for an existing submission by the requesting user
- If no submission exists: return 403 with message "Attempt this question first"
- Frontend: solution page shows a locked state with a "Solve this first" CTA if the gate blocks it

---

### 3. Deadline / Exam Window Lock
**What:** When an assignment has a start and end time, the solve page is inaccessible outside that window. Submissions after the deadline are either blocked or recorded as late and flagged for the teacher.

**Why it matters:** Exam and assignment integrity depends on controlled time windows. No chatbot can enforce this.

**What needs to be built:**
- Assignment model: `start_date`, `due_date`, `allow_late` fields
- Backend middleware on `/api/validate`: check if the question belongs to an active assignment and whether the window is open
- Teacher UI: toggle to allow or block late submissions
- Student UI: countdown timer on the assignment page; locked state shown after deadline

---

### 4. Student Groups / Classes
**What:** Teachers create a named class (e.g. "Section A — 2026 Batch"). Students join using a class code. Questions, assignments, and analytics are scoped to a class. A teacher can manage multiple classes independently.

**Why it matters:** Without classes, the teacher dashboard shows all students globally. This does not scale and makes SAGE unusable for real institutions where a teacher has 60–120 students across multiple sections.

**What needs to be built:**
- `classes` table: id, name, teacher_id, join_code, created_at
- `class_members` join table: class_id, student_id, joined_at
- Teacher UI: create class, copy join code, view member list, remove students
- Student UI: "Join a class" input on dashboard
- Scope all teacher dashboard queries to selected class

---

## 🟠 High Value Features

### 5. Step Failure Heatmap per Question
**What:** On the teacher dashboard, clicking any question shows a bar chart or heatmap: for each step number, what percentage of the class got it right. Step 1: 94% valid. Step 2: 91%. Step 3: 38%. The teacher immediately knows where the class fell apart.

**Why it matters:** This is structurally impossible in ChatGPT because there is no shared classroom record. It tells a teacher exactly what to reteach without reviewing 60 submissions manually.

**What needs to be built:**
- Backend: `GET /api/dashboard/teacher/question/:id/step-analysis` — aggregates `step_logs` by step_number, computes % valid across all submissions for that question
- Teacher UI: bar chart component on question detail view in teacher dashboard

---

### 6. Academic Integrity Flags
**What:** Automatically flag submissions that look like copied or AI-generated answers:
- Submission with only one step containing the final answer (no working shown)
- Submission completed in under 20 seconds
- First attempt that is symbolically perfect with no prior attempts on the same question
Flag these as "Needs Review" on the teacher dashboard with the specific reason.

**Why it matters:** Teachers cannot currently tell if a student is genuinely working or pasting from ChatGPT. This gives teachers a signal without accusing students outright.

**What needs to be built:**
- Backend: integrity check function runs after each submission is saved
- `submissions` table: add `integrity_flag` (string, nullable) and `flag_reason` fields
- Teacher dashboard: "Flagged Submissions" section with reason shown per flag

---

### 7. Per-Student Error Profile
**What:** Classify every failed step by error type: sign error, missing constant of integration, wrong formula applied, wrong limit substitution, IBP assignment error, skipped step, etc. Store the classification per step_log. Surface this on the student dashboard ("Your most common mistake: sign errors in Fourier series") and on the teacher dashboard per student.

**Why it matters:** Generic "incorrect" feedback doesn't help students fix their misconceptions. Knowing *which type* of error they repeatedly make is actionable. The step_logs table already stores the data — this is an analysis and classification layer on top of it.

**What needs to be built:**
- Error classification function: maps error message text → error category enum
- `step_logs` table: add `error_type` column
- Student dashboard: "Common Mistakes" section with top 3 error types
- Teacher dashboard: per-student error type breakdown

---

### 8. Prerequisite Skill Mapping
**What:** When a student fails a step because of a missing foundational skill (e.g. failing Laplace step because they cannot do IBP), SAGE surfaces: "Before retrying this, review Integration by Parts" and links to relevant questions in the bank that target that prerequisite.

**Why it matters:** Failing a hard question is often caused by a gap in an easier topic. SAGE can close that loop automatically — no teacher needs to diagnose it manually.

**What needs to be built:**
- Prerequisite map: a static or AI-generated JSON mapping (topic, error_type) → prerequisite topic
- Backend: after a failed submission, resolve prerequisites and return them in the response
- Frontend: "Before you retry, strengthen these first" section on the submission report page with linked questions

---

## 🟡 Product Depth Features

### 9. Timed Practice Mode
**What:** Student starts a self-timed session: picks a topic, sets a duration (e.g. 30 or 45 minutes), and gets a set of questions to solve within the time limit. The timer counts down. Submission is locked when time expires. Time taken per question is recorded.

**Why it matters:** Exam preparation requires practising under time pressure. This directly simulates exam conditions — something a chatbot conversation cannot replicate.

**What needs to be built:**
- Frontend: "Timed Practice" mode in the questions page — select topic, select duration, start session
- Timer component that locks submission on expiry
- Backend: record time_taken per submission; flag as "timed practice" mode

---

### 10. Re-attempt Tracking and Improvement View
**What:** Distinguish between a student's first attempt, second attempt, and subsequent retries on the same question. Show students a view of their improvement over attempts: "Attempt 1: 40%. Attempt 2: 70%. Attempt 3: Correct." Show teachers how many attempts on average their class needed per question.

**Why it matters:** Learning is iterative. The current system treats every submission equally. Tracking attempts shows growth — which is motivating for students and informative for teachers.

**What needs to be built:**
- Backend: `attempt_number` field on submissions (count prior submissions for same user+question)
- Student dashboard: attempt history chart per question
- Teacher dashboard: average attempts per question across the class

---

### 11. Personal Difficulty Scoring
**What:** The question bank has a fixed difficulty tag (easy/medium/hard) set by the teacher. SAGE computes a personal difficulty score for each student per question based on their submission history. A "medium" question becomes "easy for you" after three correct attempts. Shown in the question browser as a personal badge.

**Why it matters:** Global difficulty tags don't reflect where an individual student actually is. Personalised difficulty makes the question browser act like a learning map rather than a flat list.

**What needs to be built:**
- Backend: compute personal difficulty as a function of (global_difficulty, student's accuracy on similar questions, number of prior attempts)
- Frontend: question cards show "Easy for you / On your level / Challenge for you" badge alongside global difficulty

---

### 12. Step Comparison / Diff View
**What:** After submission, show a side-by-side view: student's steps on the left, SymPy reference path on the right. The first point of divergence is highlighted. "Your solution matched the reference up to Step 3. At Step 4 your method diverged here."

**Why it matters:** Students currently see only valid/invalid flags. They don't know *where* their reasoning separated from a correct path. The reference solution (`solution_steps`) is already generated — this is a UI layer on top of existing data.

**What needs to be built:**
- Frontend: diff component in submission report page — two columns, colour-coded match/diverge per step
- Backend: return a `divergence_point` field indicating the first step where student and reference diverge

---

### 13. Question Version History
**What:** When a teacher edits a question after students have already submitted answers, the old version is preserved. Submissions are linked to the version of the question they were answered against. Teachers can see which version each submission was for.

**Why it matters:** Editing a question silently invalidates old submissions. Without version history, a teacher who fixes a typo makes all previous scores meaningless.

**What needs to be built:**
- `question_versions` table: question_id, version_number, problem_expr, created_at
- `submissions` table: add `question_version` field
- Backend: on question edit, increment version and archive the old one

---

### 14. Bulk Question Import
**What:** Teachers upload a CSV file or paste a list of questions in a defined format. SAGE parses each row, runs AI analysis on each, and creates all questions in one operation. Useful for onboarding an entire semester's problem set at once.

**Why it matters:** Creating questions one by one in the builder is too slow for a teacher with 50+ problems to load. Bulk import makes SAGE practical for real course preparation.

**What needs to be built:**
- CSV format definition: columns for title, problem_expr, topic, difficulty, subject, unit_name
- Backend: `POST /api/questions/bulk-import` — parses CSV, runs analyze_question_text on each, inserts all
- Teacher UI: upload CSV button in the question builder tab

---

## 🟢 Demo Value Features

### 15. Class Performance Report PDF
**What:** One-click generates a formatted PDF report for a class showing: student names, accuracy per topic, questions attempted, correct vs incorrect counts, and trend over time. Something a teacher can hand directly to a department head or use in a parent meeting.

**Why it matters:** The CSV export already exists. A formatted PDF is what institutional stakeholders expect. It is also the most demonstrable output when showing SAGE to external audiences.

**What needs to be built:**
- Backend: `GET /api/dashboard/teacher/report/pdf` using a PDF generation library (e.g. `reportlab` or `weasyprint`)
- Teacher dashboard: "Export PDF Report" button alongside the existing CSV export

---

### 16. Question Difficulty Auto-Calibration
**What:** After a question has received 50 or more submissions, SAGE automatically recalculates its difficulty tag based on actual class performance: average score and percentage of students who got it correct on the first attempt. A question tagged "easy" that only 28% of students answer correctly on the first attempt gets promoted to "medium" automatically.

**Why it matters:** Teacher-assigned difficulty tags are guesses. Real difficulty should be data-driven. Auto-calibration makes the question bank self-improving over time.

**What needs to be built:**
- Backend: scheduled job or trigger that runs after each submission — if submission count crosses threshold, recalculate and update difficulty
- Teacher dashboard: show "Auto-calibrated" badge on questions where difficulty was changed by the system

---

### 17. Student Weakness Summary Digest
**What:** Weekly summary sent to the teacher (or shown on the dashboard on Monday): "3 students have not attempted any questions this week. 5 students failed more than 70% of their steps in Fourier Series. 2 students showed significant improvement in Matrices."

**Why it matters:** Teachers don't have time to monitor 60 student dashboards. A weekly digest brings the signal to them. No other tool produces this because no other tool has the per-student, per-step data to generate it.

**What needs to be built:**
- Backend: weekly aggregation query that computes inactivity, topic failure rate, and improvement signals per student
- Teacher dashboard: "Weekly Summary" card at the top of the dashboard (shown on login if summary is new)
- Optional: email delivery using SendGrid or similar

---

### 18. Assignment Leaderboard (Opt-in)
**What:** For a given assignment, the teacher can optionally enable a leaderboard showing the top students ranked by score, then by time taken. Students see their own rank and the top 10. Opt-in per assignment — not forced.

**Why it matters:** Competitive motivation increases engagement, particularly for high performers. Opt-in prevents it from being demotivating for struggling students.

**What needs to be built:**
- Assignment model: `leaderboard_enabled` boolean field
- Backend: `GET /api/assignments/:id/leaderboard` — returns top N submissions sorted by score desc, time_taken asc
- Frontend: leaderboard component on the assignment results page

---

## 🔵 Technical Integrity Features

### 19. LaTeX Rendering in Feedback Text
**What:** Feedback text from both SymPy and the AI currently returns plain strings containing raw mathematical expressions (e.g. "your answer should be 2*sin(x)*cos(x)"). These should render as proper LaTeX using KaTeX inline — not raw symbol strings.

**Why it matters:** A platform for mathematics education that shows raw SymPy string output in feedback is visually inconsistent and hard to read. Proper rendering is a baseline quality expectation.

**What needs to be built:**
- Frontend utility: a `renderMath(text)` function that detects and renders inline LaTeX within feedback strings
- Apply to: step error messages, overall feedback, hint text, solution explanations

---

### 20. Offline Step Auto-Save
**What:** As a student types steps, they are automatically saved to `localStorage` keyed by question ID. If the page refreshes, the network drops, or the browser closes accidentally, the steps are restored on next visit.

**Why it matters:** A student who spends 20 minutes on a problem and loses their work because of a network hiccup will not return to the platform. This is a basic reliability expectation.

**What needs to be built:**
- Frontend: `useEffect` on `steps` state in `SolvePage` that writes to `localStorage` on every change
- On mount: restore from `localStorage` if a saved draft exists for the current question ID
- Clear localStorage entry after a successful submission

---

### 21. Rate Limiting on Validate Endpoint
**What:** A student can currently submit as many times as they want in rapid succession, burning AI API credits. Add a per-user cooldown of 10 seconds between submissions and a daily limit of 50 AI-evaluated submissions per student.

**Why it matters:** Uncapped submissions make the platform expensive to run at scale. A 10-second cooldown also nudges students to review their steps before resubmitting rather than blindly retrying.

**What needs to be built:**
- Backend: in-memory or Redis-based rate limiter on `POST /api/validate` per user ID
- Return HTTP 429 with a message and retry-after seconds when the limit is hit
- Frontend: show a cooldown timer on the Submit button when a 429 is received

---

### 22. Student Question Flagging
**What:** Students can flag a question as "unclear", "broken expression", or "wrong answer key" with an optional note. The teacher sees flagged questions in the dashboard with the student's note. Prevents bad questions from silently degrading the question bank.

**Why it matters:** Teachers cannot catch every badly worded or incorrectly entered question. Student flags act as a lightweight quality control system.

**What needs to be built:**
- `question_flags` table: id, question_id, student_id, reason, note, created_at, resolved
- Backend: `POST /api/questions/:id/flag`
- Frontend: "Flag this question" link on the solve page (small, non-intrusive)
- Teacher dashboard: "Flagged Questions" section with resolve button

---

## Full Priority Summary

| # | Feature | Priority | Effort |
|---|---|---|---|
| 1 | Assignment System | 🔴 Critical | High |
| 2 | Solution Page Gate | 🔴 Critical | Very Low |
| 3 | Deadline / Exam Window Lock | 🔴 Critical | Medium |
| 4 | Student Groups / Classes | 🔴 Critical | High |
| 5 | Step Failure Heatmap | 🟠 High | Medium |
| 6 | Academic Integrity Flags | 🟠 High | Low |
| 7 | Per-Student Error Profile | 🟠 High | Medium |
| 8 | Prerequisite Skill Mapping | 🟠 High | High |
| 9 | Timed Practice Mode | 🟡 Medium | Medium |
| 10 | Re-attempt Tracking | 🟡 Medium | Low |
| 11 | Personal Difficulty Scoring | 🟡 Medium | Medium |
| 12 | Step Diff View | 🟡 Medium | Medium |
| 13 | Question Version History | 🟡 Medium | Medium |
| 14 | Bulk Question Import | 🟡 Medium | Low |
| 15 | Class Performance Report PDF | 🟢 Demo | Medium |
| 16 | Difficulty Auto-Calibration | 🟢 Demo | Low |
| 17 | Student Weakness Digest | 🟢 Demo | Medium |
| 18 | Assignment Leaderboard | 🟢 Demo | Low |
| 19 | LaTeX Rendering in Feedback | 🔵 Technical | Low |
| 20 | Offline Step Auto-Save | 🔵 Technical | Low |
| 21 | Rate Limiting on Validate | 🔵 Technical | Low |
| 22 | Student Question Flagging | 🔵 Technical | Very Low |

---

## Recommended Implementation Order

Start with the four 🔴 Critical features in this sequence:

```
Feature 2 (Solution Gate)     — 1–2 hours   — immediate product principle change
Feature 4 (Classes)           — 3–4 days    — foundation everything else depends on
Feature 1 (Assignments)       — 4–5 days    — built on top of classes
Feature 3 (Deadline Lock)     — 1 day       — built on top of assignments
```

Then move to 🟠 High Value:

```
Feature 6 (Integrity Flags)   — 1 day       — built on existing submissions data
Feature 5 (Step Heatmap)      — 2 days      — built on existing step_logs data
Feature 7 (Error Profile)     — 2–3 days    — built on existing step_logs data
Feature 8 (Prerequisites)     — 3–4 days    — depends on error profile
```

---

*Last updated: November 2026*
*See WORKFLOW.md for current platform flow and ARCHITECTURE.md for system components.*
