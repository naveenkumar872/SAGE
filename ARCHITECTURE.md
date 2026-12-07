# SAGE — System Architecture
### Symbolic AI for Guided Education

> Engineering Mathematics Practice Platform — Step-by-step solver with hybrid AI + symbolic validation, gamification, and voice support.

---

## Table of Contents

- [High-Level Architecture Diagram](#high-level-architecture-diagram)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Data Models](#data-models)
- [Application Flow](#application-flow)
  - [Authentication Flow](#1-authentication-flow)
  - [Student — Solving a Problem](#2-student--solving-a-problem)
  - [Validation Pipeline](#3-validation-pipeline-the-core-engine)
  - [Hint System](#4-hint-system)
  - [Voice Input / TTS](#5-voice-input--tts)
  - [Teacher Flow](#6-teacher-flow)
  - [Gamification](#7-gamification)
- [API Reference](#api-reference)
- [AI Engine](#ai-engine)
- [Deployment](#deployment)
- [Local Development](#local-development)

---

## High-Level Architecture Diagram

```
┌─────────────────────────────┐                        ┌─────────────────────────────┐
│       Student Portal        │                        │       Teacher Portal        │
│         (React 19)          │                        │         (React 19)          │
│                             │                        │                             │
│  ┌─────────────────────┐    │                        │  ┌─────────────────────┐    │
│  │   Voice Input       │    │                        │  │   Question Creator  │    │
│  │   Sarvam AI STT     │    │                        │  │   Natural lang /    │    │
│  │   Hindi · Tamil     │    │                        │  │   Image OCR (AI)    │    │
│  │   Telugu · English  │    │                        │  └─────────────────────┘    │
│  └─────────────────────┘    │                        │  ┌─────────────────────┐    │
│  ┌─────────────────────┐    │                        │  │  Analytics Dashboard│    │
│  │   Math Step Editor  │    │                        │  │  Student performance│    │
│  │   MathLive · LaTeX  │    │                        │  │  CSV export         │    │
│  │   Rich keyboard     │    │                        │  └─────────────────────┘    │
│  └─────────────────────┘    │                        └──────────────┬──────────────┘
└──────────────┬──────────────┘                                       │
               │  JWT Bearer token  ◄──── src/api.js ────►           │
               └──────────────────────────┬───────────────────────────┘
                                          │  HTTPS  /api/*
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                          FastAPI Backend Services                                   │
│                       Uvicorn · Python 3.11 · Render.com                            │
│                                                                                     │
│  ┌───────────────────┐   ┌──────────────────────┐   ┌──────────────────────────┐   │
│  │   Auth Service    │   │   Syllabus Engine    │   │      Voice Proxy         │   │
│  │                   │   │                      │   │                          │   │
│  │  JWT HS256        │   │  Keyword classifier  │   │  Sarvam AI TTS / STT     │   │
│  │  bcrypt           │   │  → topic             │   │  8 Indian languages      │   │
│  │  7-day tokens     │   │  → strategy          │   │  16 accent voices        │   │
│  │  Student/Teacher  │   │  → concept tags      │   │  en-IN · hi-IN · ta-IN   │   │
│  └───────────────────┘   └──────────────────────┘   └──────────────────────────┘   │
│                                                                                     │
│  ┌────────────────────────────────────┐  ┌──────────────────────────────────────┐  │
│  │        Validation Engine           │  │             AI Engine                │  │
│  │        (~3100 lines · SymPy)       │  │       Hybrid LLM Evaluation          │  │
│  │                                    │◄─►│                                      │  │
│  │  ● Integral Calculus               │  │  ┌──────────────────────────────┐    │  │
│  │  ● Matrices & Linear Algebra       │  │  │ ① NVIDIA NIM  (primary)      │    │  │
│  │  ● Laplace / Inverse Laplace       │  │  │   nemotron-3-nano-30B         │    │  │
│  │  ● Fourier Series (a₀, aₙ, bₙ)    │  │  └──────────────┬───────────────┘    │  │
│  │  ● ODE                             │  │        fallback ▼                    │  │
│  │  ● Vector / Multivariable          │  │  ┌──────────────────────────────┐    │  │
│  │  ● Probability & Statistics        │  │  │ ② Cerebras  (fallback)       │    │  │
│  │                                    │  │  │   Qwen-3 235B                │    │  │
│  │  3-Mode Hybrid Strategy:           │  │  └──────────────────────────────┘    │  │
│  │  A. SymPy symbolic (default)       │  │                                      │  │
│  │  B. AI vs template                 │  │  Tasks:                              │  │
│  │  C. AI vs SymPy reference          │  │  • Evaluate student solutions        │  │
│  │                                    │  │  • Per-step contextual hints         │  │
│  │  SymPy answer always wins          │  │  • Expert critic check               │  │
│  └────────────────────────────────────┘  │  • Question OCR (image → LaTeX)      │  │
│                                          │  • Natural language formatting       │  │
│  ⭐ Gamification                          │  • Formula suggestions               │  │
│     10 XP / valid step                   └──────────────────────────────────────┘  │
│    +100 XP if fully correct                                                         │
│     Level = 1 + ⌊total_xp ÷ 1000⌋                                                 │
└──────────────────────────────────────────┬──────────────────────────────────────────┘
                                           │  SQLAlchemy ORM · MySQL-compatible wire protocol
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              TiDB (Cloud)                                           │
│               Distributed SQL · MySQL-compatible · Auto-sharding                    │
│                                                                                     │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  ┌─────────────┐ │
│  │     users        │  │    questions     │  │   submissions    │  │  step_logs  │ │
│  │                  │  │                  │  │                  │  │             │ │
│  │  id              │  │  id              │  │  id              │  │  id         │ │
│  │  username        │  │  title           │  │  user_id         │  │  sub_id     │ │
│  │  email           │  │  problem_expr    │  │  question_id     │  │  step_num   │ │
│  │  role            │  │  difficulty      │  │  steps_json      │  │  expr       │ │
│  │  xp              │  │  topic           │  │  is_correct      │  │  is_valid   │ │
│  │  level           │  │  problem_type    │  │  score           │  │  error      │ │
│  │                  │  │  validation_     │  │  time_taken      │  │             │ │
│  │                  │  │  strategy        │  │                  │  │             │ │
│  │                  │  │  hints (JSON)    │  │                  │  │             │ │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
nexstep/
├── frontend/                      # React 19 SPA (Vite)
│   ├── src/
│   │   ├── App.jsx                # Root router + auth state
│   │   ├── api.js                 # All API calls + JWT injection
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx      # Login form
│   │   │   ├── SignupPage.jsx     # Registration
│   │   │   ├── QuestionsPage.jsx  # Browse + filter questions
│   │   │   ├── SolvePage.jsx      # Core problem-solving UI ★
│   │   │   ├── SolutionPage.jsx   # View worked solution
│   │   │   ├── StudentDashboard.jsx # XP, level, topic mastery
│   │   │   ├── TeacherDashboard.jsx # Student analytics + question creation
│   │   │   └── SubmissionReportPage.jsx
│   │   ├── components/
│   │   │   ├── MathStepEditor.jsx # MathLive LaTeX input per step
│   │   │   ├── MathKeyboard.jsx   # On-screen math symbol keyboard
│   │   │   ├── MathGraph.jsx      # function-plot visualizer
│   │   │   ├── FlowControl.jsx    # Add/remove step controls
│   │   │   └── NeuralHUD.jsx      # XP / level overlay
│   │   └── utils/
│   │       └── mathSpeech.js      # TTS narration helper
│   └── public/assets/
│       ├── fonts/                 # KaTeX math fonts
│       └── sounds/                # Keyboard sound effects
│
├── backend/                       # FastAPI + Python
│   ├── main.py                    # App factory + static file serving
│   ├── database.py                # SQLAlchemy engine + startup migrations
│   ├── models.py                  # ORM: User, Question, Submission, StepLog
│   ├── auth.py                    # JWT + bcrypt
│   ├── ai_engine.py               # NVIDIA NIM / Cerebras abstraction
│   ├── validation_engine.py       # SymPy symbolic validator (~3100 lines)
│   ├── syllabus_engine.py         # Keyword-based question classifier
│   └── routes/
│       ├── auth_routes.py         # POST /api/auth/signup|login
│       ├── question_routes.py     # CRUD + AI-assist for questions
│       ├── validation_routes.py   # POST /api/validate + hints
│       ├── dashboard_routes.py    # GET /api/dashboard/teacher|student
│       └── voice_routes.py        # Sarvam TTS/STT proxy
│
├── render.yaml                    # Render.com deployment config
└── ARCHITECTURE.md
```

---

## Tech Stack

| Layer | Technology | Version |
|---|---|---|
| Frontend framework | React + React Router | 19 / 7 |
| Frontend build tool | Vite | 8 |
| Math input editor | MathLive | 0.109 |
| Function graphing | function-plot | 1.25 |
| Backend framework | FastAPI | 0.115 |
| ASGI server | Uvicorn | 0.30 |
| ORM | SQLAlchemy | 2.0 |
| **Database** | **TiDB Cloud (MySQL-compatible)** | — |
| Symbolic math | SymPy + SymEngine + mpmath | 1.13 / 0.14 / 1.3 |
| Authentication | PyJWT + bcrypt (passlib) | 2.9 / 4.0 |
| AI — primary | NVIDIA NIM (Nemotron-3-nano-30B) | — |
| AI — fallback | Cerebras (Qwen-3 235B) | — |
| Voice | Sarvam AI (TTS + STT) | — |
| HTTP client | httpx | 0.28 |
| Deployment | Render.com | — |

---

## Data Models

```
┌─────────────────────────────────────────────────────────────────────┐
│  users                          questions                            │
│  ──────                         ─────────                           │
│  id            PK               id              PK                  │
│  username      unique           title                               │
│  email         unique           problem_expr    (e.g. "sin(x)**2")  │
│  password_hash                  difficulty      easy|medium|hard     │
│  role          student|teacher  subject                             │
│  xp            INT default 0    topic                               │
│  level         INT default 1    unit_name                           │
│  created_at                     concept_tags    JSON []             │
│                │                problem_type    integral|matrix|ode │
│                │                validation_strategy                 │
│                │                analysis_confidence  FLOAT          │
│                │                hints           JSON []             │
│                │                allow_copy_paste BOOL               │
│                │                problem_image   TEXT (base64)       │
│                │                created_by ──────────────────┐      │
│                │                created_at                   │      │
│                │                                             │      │
│                └─────────────────────────────────────────────┘      │
│                │                         │                          │
│           submissions              step_logs                        │
│           ──────────               ─────────                        │
│           id          PK           id           PK                  │
│           user_id ────┘            submission_id ──────┐            │
│           question_id ─────────────────────────────────┘            │
│           steps_json  JSON []      step_number                      │
│           is_correct  BOOL         expression                       │
│           score       FLOAT 0–100  is_valid     BOOL                │
│           time_taken  INT (secs)   error_message                    │
│           submitted_at                                              │
└─────────────────────────────────────────────────────────────────────┘

All tables stored in TiDB Cloud — distributed SQL with MySQL-compatible wire
protocol. SQLAlchemy connects via mysql+pymysql:// DSN. ensure_schema() runs
ALTER TABLE statements at startup to backfill columns added after initial deploy.
```

---

## Application Flow

### 1. Authentication Flow

```
Browser                          FastAPI                           TiDB
  │                                 │                               │
  │── POST /api/auth/signup ────────►│                               │
  │   {username, email, password,   │── hash password (bcrypt) ────►│
  │    role}                        │── INSERT users ───────────────►│
  │                                 │◄─ user record ─────────────────│
  │◄─ {token (JWT), user} ──────────│                               │
  │                                 │                               │
  │  store token in localStorage    │                               │
  │                                 │                               │
  │── All subsequent requests ─────►│                               │
  │   Authorization: Bearer <token> │── decode JWT ─────────────────│
  │                                 │   verify sub/role/exp         │
  │                                 │                               │
  │  On 401: clear storage          │                               │
  │  redirect → /login              │                               │
```

Role-based routing after login:
- `teacher` → `/teacher` (TeacherDashboard)
- `student` → `/questions` (QuestionsPage)

---

### 2. Student — Solving a Problem

```
Student                   SolvePage.jsx               Backend API
  │                            │                           │
  │── opens /solve/:id ───────►│                           │
  │                            │── GET /api/questions/:id ►│
  │                            │◄─ question details ───────│
  │                            │                           │
  │  displays problem          │                           │
  │  (LaTeX rendered by MathLive)                          │
  │                            │                           │
  │── types Step 1 ───────────►│  (MathStepEditor)         │
  │   (LaTeX via MathLive)     │                           │
  │── types Step 2 ───────────►│                           │
  │   ...                      │                           │
  │                            │                           │
  │── requests hint ──────────►│── POST /api/hint ─────────►│
  │                            │◄─ {hint, formulas,        │
  │                            │    approach} ─────────────│
  │                            │                           │
  │── requests step hint ─────►│── POST /api/step-hint ────►│
  │                            │◄─ {hint for that step} ───│
  │                            │                           │
  │── clicks Submit ──────────►│── POST /api/validate ─────►│
  │                            │   {question_id,           │  ┌──────────────────┐
  │                            │    steps (SymPy),         │  │ Validation        │
  │                            │    latex_steps,           │  │ Pipeline          │
  │                            │    time_taken}            │  │ (see section 3)   │
  │                            │◄─ {steps[], verdict,      │  └──────────────────┘
  │                            │    score, feedback,       │
  │                            │    correct_answer,        │
  │                            │    solution_steps,        │
  │                            │    gamification{xp,level}}│
  │                            │                           │
  │  displays per-step results │                           │
  │  green ✓ / red ✗ per step  │                           │
  │  XP gained + level badge   │                           │
  │── clicks Explain ─────────►│── POST /api/voice/tts ────►│ Sarvam AI
  │                            │◄─ audio blob ─────────────│
  │  audio plays in browser    │                           │
```

---

### 3. Validation Pipeline (the Core Engine)

```
POST /api/validate
        │
        ▼
┌───────────────────────────────────────────────────────────────────┐
│  validation_routes.py                                             │
│                                                                   │
│  1. Resolve JWT → User (TiDB lookup)                              │
│  2. Load Question from TiDB                                       │
│  3. Convert latex_steps → SymPy strings (_latex_to_sympy_str)     │
│                                                                   │
│  4. syllabus_engine.analyze_question_text()                       │
│     → determines problem_type + evaluation_strategy              │
│                                                                   │
│  5. validation_engine.generate_solution_steps()  → reference     │
│     validation_engine.compute_correct_answer()   → correct_answer│
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │  HYBRID EVALUATION DECISION                                 │  │
│  │                                                             │  │
│  │  correct_answer == None?          ─Yes─► MODE A            │  │
│  │  (template_only_reference)                                  │  │
│  │         │                                                   │  │
│  │         No                                                  │  │
│  │         ▼                                                   │  │
│  │  validate_steps() (SymPy)        ──────► MODE B (default)  │  │
│  │         │                                                   │  │
│  │  _needs_ai_evaluation(result)?   ─Yes─► MODE C             │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                   │
│  MODE A — ai_against_template                                     │
│    ai_engine.evaluate_student_solution(student_latex_steps, ...)  │
│                                                                   │
│  MODE B — symbolic_fallback                                       │
│    validation_engine.validate_steps() dispatches to:             │
│    ┌──────────────────────────────────────────────────────────┐  │
│    │ problem_type       → validator function                  │  │
│    │ integral           → validate_integral_steps()           │  │
│    │ matrix             → validate_matrix_steps()             │  │
│    │ laplace            → validate_laplace_family_steps()     │  │
│    │ fourier_series     → validate_fourier_series_steps()     │  │
│    │ fourier_a0/an/bn   → validate_fourier_a0/an/bn_steps()   │  │
│    │ ode                → validate_ode_steps()                │  │
│    │ vector             → validate_vector_multivariable_steps()│  │
│    │ probability/stats  → validate_probability_stats_steps()  │  │
│    │ (default)          → validate_general_steps()            │  │
│    └──────────────────────────────────────────────────────────┘  │
│    Each validator uses SymPy to check steps symbolically          │
│    e.g. d/dx(antiderivative) == integrand for integrals           │
│                                                                   │
│  MODE C — ai_against_sympy_reference                              │
│    ai_engine.evaluate_student_solution(student_latex_steps, ...)  │
│    (SymPy correct_answer always overrides AI's answer)            │
│                                                                   │
│  6. _probability_postcheck() — sanity checks (deck=52, etc.)     │
│  7. Save Submission + StepLogs → TiDB                             │
│  8. Award XP + recalculate level → UPDATE users in TiDB           │
│  9. build_learning_feedback() → structured pedagogical feedback   │
│                                                                   │
│  Return full JSON response                                        │
└───────────────────────────────────────────────────────────────────┘
```

**XP / Scoring Formula:**
- `score = (valid_steps / total_steps) × 100`
- `xp_gained = valid_steps × 10` + `100 bonus` if fully correct
- `level = 1 + floor(total_xp / 1000)`

---

### 4. Hint System

```
POST /api/hint  (question-level hint)
  ├── validation_engine.get_hint(problem_expr, step_number)
  └── ai_engine.get_ai_response()
      └── returns {hint text, formulas[], approach}

POST /api/step-hint  (per-step contextual hint)
  └── ai_engine.get_ai_response()
      └── analyses student's steps so far
      └── returns targeted hint for the specific failing step
```

---

### 5. Voice Input / TTS

```
Student (microphone)               Backend                   Sarvam AI
  │                                   │                          │
  │── hold mic button ───────────────►│                          │
  │   audio captured (browser)        │── POST /api/voice/stt ──►│
  │                                   │   audio bytes + lang     │
  │                                   │◄─ transcript text ────────│
  │◄─ text inserted into step editor ─│                          │
  │                                   │                          │
  │── clicks Explain (after submit) ──│                          │
  │                                   │── POST /api/voice/tts ──►│
  │                                   │   text + voice config    │
  │                                   │◄─ audio blob ─────────────│
  │◄─ audio plays back ───────────────│                          │

Supported languages: en-IN, hi-IN, ta-IN, te-IN, kn-IN, ml-IN, mr-IN, bn-IN
```

---

### 6. Teacher Flow

```
Teacher                 TeacherDashboard.jsx              Backend
  │                             │                            │
  │── opens /teacher ──────────►│── GET /api/dashboard/teacher►│
  │                             │◄─ {students sorted by      │
  │                             │    accuracy (weakest first),│
  │                             │    recent submissions,      │
  │                             │    overall accuracy}        │
  │                             │                            │
  │── types question ──────────►│── POST /api/questions/     │
  │   (natural language)        │        format-natural ─────►│
  │                             │◄─ structured LaTeX form ───│
  │                             │                            │
  │── uploads image ───────────►│── POST /api/questions/     │
  │   (of math expression)      │        parse-image ────────►│ (AI OCR)
  │                             │◄─ extracted LaTeX ─────────│
  │                             │                            │
  │── saves question ──────────►│── POST /api/questions ─────►│
  │                             │   AI auto-analyzes:         │
  │                             │   syllabus_engine classifies│
  │                             │   → topic, strategy, tags  │
  │                             │                            │
  │── downloads report ────────►│── GET /api/dashboard/      │
  │                             │       teacher/report ──────►│
  │                             │◄─ CSV blob ────────────────│
  │  browser saves CSV          │                            │
```

---

### 7. Gamification

```
Each POST /api/validate response includes:

{
  "gamification": {
    "xp_gained": 130,       // valid_steps×10 + 100 if correct
    "total_xp": 1350,
    "level": 2,             // 1 + floor(total_xp / 1000)
    "leveled_up": true      // true if level increased this submission
  }
}

Level thresholds:
  Level 1:    0 –  999 XP
  Level 2: 1000 – 1999 XP
  Level 3: 2000 – 2999 XP
  ... and so on
```

---

## API Reference

### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/signup` | Register — `{username, email, password, role}` |
| POST | `/api/auth/login` | Login — `{email, password}` → `{token, user}` |

### Questions
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/questions` | List (paginated, filter by difficulty/topic) |
| GET | `/api/questions/:id` | Get single question |
| POST | `/api/questions` | Create question (teacher only) |
| DELETE | `/api/questions/:id` | Delete question |
| GET | `/api/questions/:id/solution` | Get worked solution |
| GET | `/api/questions/:id/answer` | Get correct answer |
| POST | `/api/questions/analyze` | AI-analyze a question expression |
| POST | `/api/questions/format-natural` | Convert natural language to structured form |
| POST | `/api/questions/parse-image` | OCR base64 image → LaTeX |
| GET | `/api/questions/meta/syllabus` | Get syllabus topics list |

### Validation
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/validate` | Validate student solution steps |
| POST | `/api/hint` | Get a question-level hint |
| POST | `/api/step-hint` | Get a contextual per-step hint |
| POST | `/api/vision-parse` | Parse handwritten math image |

### Dashboard
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/dashboard/student` | Student analytics (XP, accuracy, topic mastery) |
| GET | `/api/dashboard/teacher` | Teacher analytics (student performance table) |
| GET | `/api/dashboard/teacher/report` | Download CSV report |

### Submissions
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/submissions` | List own submissions |
| GET | `/api/submissions/:id` | Get submission detail |
| DELETE | `/api/submissions/:id` | Delete a submission |

### Voice
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/voice/tts` | Text → Speech (Sarvam AI proxy) |
| POST | `/api/voice/stt` | Speech → Text (Sarvam AI proxy) |

### Health
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Returns `{"status": "healthy"}` |

---

## AI Engine

The AI engine (`backend/ai_engine.py`) abstracts two LLM providers behind a single `get_ai_response(prompt, system_instruction)` function:

```
get_ai_response()
  ├── 1. NVIDIA NIM (primary)
  │       model: nvidia/nemotron-3-nano-30b-a3b
  │       endpoint: https://integrate.api.nvidia.com/v1
  │       mode: streaming, OpenAI-compatible SDK
  │       env: NVIDIA_API_KEY or NVIDIA_API_KEYS (comma-separated list)
  │
  └── 2. Cerebras (fallback, if NVIDIA fails)
          model: qwen-3-235b-a22b-instruct-2507
          endpoint: https://api.cerebras.ai/v1
          env: CEREBRAS_API_KEY

          Both fail → returns "" → SymPy symbolic fallback runs instead
```

Key AI tasks:
- **`evaluate_student_solution()`** — full solution evaluation (returns same shape as SymPy validators)
- **`analyze_math_step()`** — per-step AI feedback + parsed expression
- **`expert_critic_check()`** — holistic solution quality review (expert verdict, mastery rating)

---

## Deployment

Hosted on **Render.com** as a single web service:

```
Build:  cd frontend && npm install && npm run build
        cd ../backend && pip install -r requirements.txt

Start:  cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```

FastAPI serves the built React `dist/` as static files with a SPA catch-all (`/{full_path:path}` → `index.html`).

**Required environment variables** (set in Render dashboard):

| Variable | Description |
|---|---|
| `DATABASE_URL` | TiDB Cloud connection string (`mysql+pymysql://user:pass@host:4000/db?ssl_ca=...`) |
| `NVIDIA_API_KEY` | NVIDIA NIM API key |
| `CEREBRAS_API_KEY` | Cerebras API key (fallback LLM) |
| `SARVAM_API_KEY` | Sarvam AI key (voice features) |

> **TiDB note:** TiDB Cloud uses the MySQL wire protocol on port `4000` with TLS required. The `DATABASE_URL` must use the `mysql+pymysql://` scheme. SQLAlchemy connects to it exactly like a standard MySQL database.

---

## Local Development

### Backend
```bash
cd backend
python -m venv ../.venv
../.venv/Scripts/activate      # Windows
pip install -r requirements.txt

# Create backend/.env with:
# DATABASE_URL=mysql+pymysql://user:pass@gateway01.region.prod.aws.tidbcloud.com:4000/sage?ssl_ca=/path/to/isrgrootx1.pem
# NVIDIA_API_KEY=...
# CEREBRAS_API_KEY=...
# SARVAM_API_KEY=...

uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev    # starts Vite dev server on http://localhost:5173
```

Vite proxies `/api/*` to `http://localhost:8000` during development (configured in `vite.config.js`).

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| TiDB Cloud as database | Distributed SQL with MySQL compatibility — scales horizontally, no manual sharding, HTAP workloads supported. SQLAlchemy connects via the standard MySQL driver with no code changes. |
| SymPy-first validation | Mathematical correctness is ground truth. AI is only escalated when SymPy can't give a definitive answer. SymPy's `correct_answer` always overrides the AI. |
| Dual step format (LaTeX + SymPy) | MathLive produces LaTeX for display; validation engine needs SymPy strings. Both are preserved — LaTeX is sent to AI (readable), SymPy strings to the symbolic engine. |
| Startup column migrations | `ensure_schema()` runs `ALTER TABLE` at startup instead of Alembic migrations, keeping deployment simple on Render. Manual SQL files in `manual_migrations/` track history. |
| Single-process deployment | FastAPI serves both the API and the React SPA. No Nginx/CDN layer needed for the basic setup. |
| AI provider fallback chain | NVIDIA NIM → Cerebras. If both fail, an empty string sentinel propagates, allowing the SymPy symbolic fallback to run instead of crashing. |
| Role-based access | Two roles (`student`, `teacher`) enforced at both the React route level (ProtectedRoute) and FastAPI dependency level. |
