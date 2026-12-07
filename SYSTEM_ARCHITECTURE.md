# SAGE — System Architecture

**Symbolic AI for Guided Education**

---

## Figure 3.1: System Architecture Diagram

The diagram below shows SAGE as a 5-layer component architecture — from client portals at the top, through the API gateway and backend services, down to external providers and the database at the bottom.

```
╔══════════════════════════════════════════════════════════════════════════════════╗
║  CLIENT LAYER                                                                   ║
║                                                                                 ║
║   ┌─────────────────────────────┐         ┌─────────────────────────────┐       ║
║   │       Student Portal        │         │       Teacher Portal         │       ║
║   │         (React 19)          │         │         (React 19)           │       ║
║   │                             │         │                              │       ║
║   │  ⌨  MathLive Step Editor    │         │  ✏  Question Creator         │       ║
║   │  🎤  Voice Input (STT)      │         │  📷  Image OCR Upload        │       ║
║   │  📊  Progress Dashboard     │         │  📈  Analytics Dashboard     │       ║
║   │  🔊  TTS Narration          │         │  📁  CSV Export              │       ║
║   └──────────────┬──────────────┘         └───────────────┬──────────────┘       ║
║                  │  JWT Bearer Token                       │  JWT Bearer Token   ║
╚══════════════════╪═════════════════════════════════════════╪════════════════════╝
                   │                                         │
╔══════════════════╪═════════════════════════════════════════╪════════════════════╗
║  API LAYER       └──────────────────┬──────────────────────┘                    ║
║                                     ▼                                           ║
║           ┌─────────────────────────────────────────────────┐                  ║
║           │       FastAPI Backend  ·  Uvicorn ASGI           │                  ║
║           │       Python 3.11  ·  Render.com                 │                  ║
║           │                                                  │                  ║
║           │  /api/auth/*    /api/questions/*   /api/validate  │                  ║
║           │  /api/hint      /api/step-hint     /api/voice/*   │                  ║
║           │  /api/dashboard/*                 /api/health     │                  ║
║           └─────────────────────────────────────────────────┘                  ║
╚══════════════════════════════════════════════════════════════════════════════════╝
                                      │
╔═════════════════════════════════════╪════════════════════════════════════════════╗
║  SERVICES LAYER                     ▼                                           ║
║                                                                                 ║
║  ┌───────────────┐ ┌───────────────┐ ┌──────────────────┐ ┌──────────────────┐ ║
║  │ Auth Service  │ │Syllabus Engine│ │ Validation Engine│ │    AI Engine     │ ║
║  │               │ │               │ │                  │ │                  │ ║
║  │ JWT HS256     │ │ Keyword       │ │ SymPy symbolic   │ │ NVIDIA NIM       │ ║
║  │ bcrypt        │ │ classifier    │ │ 9 dispatchers:   │◄►│ (primary)        │ ║
║  │ 7-day tokens  │ │ → topic       │ │  integral        │ │ Cerebras         │ ║
║  │ student /     │ │ → strategy    │ │  matrix · ODE    │ │ (fallback)       │ ║
║  │ teacher roles │ │ → concept tags│ │  laplace         │ │                  │ ║
║  │               │ │               │ │  fourier         │ │ evaluate_solution│ ║
║  │ auth.py       │ │syllabus_engine│ │  probability     │ │ analyze_step     │ ║
║  └───────────────┘ └───────────────┘ │  vector          │ │ expert_critic    │ ║
║                                      │                  │ │                  │ ║
║  ┌───────────────────────────────┐   │ 3-mode hybrid:   │ └──────────────────┘ ║
║  │        Voice Proxy            │   │ Symbolic → AI    │                      ║
║  │                               │   │ vs template      │                      ║
║  │  Sarvam AI TTS / STT          │   │ vs SymPy ref     │                      ║
║  │  8 Indian languages           │   │                  │                      ║
║  │  16 accent voices             │   │validation_engine │                      ║
║  │  voice_routes.py              │   │  (~3100 lines)   │                      ║
║  └───────────────────────────────┘   └──────────────────┘                      ║
╚══════════════════════════════════════════════════════════════════════════════════╝
                                      │
╔═════════════════════════════════════╪════════════════════════════════════════════╗
║  EXTERNAL SERVICES                  ▼                                           ║
║                                                                                 ║
║  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────────────┐  ║
║  │   NVIDIA NIM     │  │    Cerebras      │  │        Sarvam AI             │  ║
║  │                  │  │                  │  │                              │  ║
║  │nemotron-3-nano   │  │ Qwen-3 235B      │  │  api.sarvam.ai               │  ║
║  │  -30B            │  │                  │  │  TTS: text → audio           │  ║
║  │integrate.api.    │  │ api.cerebras.ai  │  │  STT: audio → transcript     │  ║
║  │ nvidia.com/v1    │  │                  │  │  en-IN · hi-IN · ta-IN       │  ║
║  │ OpenAI-compat.   │  │ OpenAI-compat.   │  │  te-IN · kn-IN · ml-IN       │  ║
║  │ Streaming        │  │ REST             │  │  mr-IN · bn-IN               │  ║
║  └──────────────────┘  └──────────────────┘  └──────────────────────────────┘  ║
╚══════════════════════════════════════════════════════════════════════════════════╝
                                      │
╔═════════════════════════════════════╪════════════════════════════════════════════╗
║  DATA LAYER                         ▼                                           ║
║                                                                                 ║
║           ┌──────────────────────────────────────────────────┐                 ║
║           │              TiDB Cloud                          │                 ║
║           │      Distributed SQL · MySQL-compatible           │                 ║
║           │                                                  │                 ║
║           │  ┌──────────┐ ┌───────────┐ ┌───────────────┐   │                 ║
║           │  │  users   │ │ questions │ │  submissions  │   │                 ║
║           │  │          │ │           │ │               │   │                 ║
║           │  │id        │ │id         │ │id             │   │                 ║
║           │  │username  │ │title      │ │user_id        │   │                 ║
║           │  │email     │ │problem_   │ │question_id    │   │                 ║
║           │  │role      │ │ expr      │ │steps_json     │   │                 ║
║           │  │xp        │ │difficulty │ │is_correct     │   │                 ║
║           │  │level     │ │topic      │ │score          │   │                 ║
║           │  └──────────┘ │problem_   │ │time_taken     │   │                 ║
║           │               │ type      │ └───────┬───────┘   │                 ║
║           │               │strategy   │         │           │                 ║
║           │               └───────────┘  ┌──────┴──────┐   │                 ║
║           │                              │  step_logs  │   │                 ║
║           │                              │             │   │                 ║
║           │                              │step_number  │   │                 ║
║           │                              │expression   │   │                 ║
║           │                              │is_valid     │   │                 ║
║           │                              │error_message│   │                 ║
║           │                              └─────────────┘   │                 ║
║           │  SQLAlchemy ORM · Auto-migrate on startup       │                 ║
║           └──────────────────────────────────────────────────┘                 ║
╚══════════════════════════════════════════════════════════════════════════════════╝
```

---

## Layer Breakdown

### Layer 1 — Client (React 19 SPA)

Two role-based portals built in React 19, bundled with Vite 8, served from the same FastAPI process.

| Portal | Key Components | Route |
|---|---|---|
| **Student** | MathLive editor, voice input, hint system, NeuralHUD (XP/level) | `/questions`, `/solve/:id`, `/progress` |
| **Teacher** | Question creator, image OCR, analytics table, CSV export | `/teacher` |

All API calls go through `src/api.js` which attaches the JWT token automatically. On 401 it clears localStorage and redirects to `/login`.

---

### Layer 2 — API Gateway (FastAPI)

`backend/main.py` creates the FastAPI app, mounts all routers, and in production also serves the built React `dist/` folder as static files — making the entire application a **single process**.

| Router | Prefix | Responsibility |
|---|---|---|
| `auth_routes.py` | `/api/auth` | Signup, login, JWT issue |
| `question_routes.py` | `/api/questions` | CRUD, AI-assist, image OCR |
| `validation_routes.py` | `/api` | Validate, hint, step-hint, vision-parse |
| `dashboard_routes.py` | `/api/dashboard` | Student & teacher analytics, CSV |
| `voice_routes.py` | `/api/voice` | Sarvam AI TTS/STT proxy |

---

### Layer 3 — Backend Services

#### Auth Service (`auth.py`)
- Passwords hashed with **bcrypt** via `passlib`
- Tokens signed with **JWT HS256**, 7-day expiry
- `get_current_user` FastAPI dependency decodes the `Authorization: Bearer` header on every protected route

#### Syllabus Engine (`syllabus_engine.py`)
- Pure Python keyword classifier — no ML model, no external call
- Scores each question against a `SUBJECTS` table of Engineering Mathematics topics
- Returns: `topic`, `unit_name`, `strategy` (which validator to use), `concept_tags`, `confidence`

#### Validation Engine (`validation_engine.py`, ~3100 lines)
The heart of SAGE. Dispatches by `problem_type` to one of 9 domain-specific SymPy validators:

| problem_type | Validator |
|---|---|
| `integral` | `validate_integral_steps()` |
| `matrix` | `validate_matrix_steps()` |
| `laplace` / `inverse_laplace` | `validate_laplace_family_steps()` |
| `fourier_series` | `validate_fourier_series_steps()` |
| `fourier_a0` / `an` / `bn` | `validate_fourier_a0/an/bn_steps()` |
| `ode` | `validate_ode_steps()` |
| `vector` / `multivariable` | `validate_vector_multivariable_steps()` |
| `probability` / `stats` | `validate_probability_stats_steps()` |
| *(default)* | `validate_general_steps()` |

**3-mode hybrid strategy** (decided per submission):

```
Mode A  ai_against_template    — when SymPy has no reference answer
Mode B  symbolic_fallback      — SymPy gives definitive result
Mode C  ai_against_sympy_ref   — SymPy inconclusive, AI re-evaluates
                                  (SymPy correct_answer always wins)
```

#### AI Engine (`ai_engine.py`)
Single entry point `get_ai_response()` with automatic fallback:

```
NVIDIA NIM  →  Cerebras  →  "" (empty — SymPy fallback runs)
```

Key tasks: full solution evaluation, per-step feedback, expert critic check, formula suggestions for hints.

#### Voice Proxy (`voice_routes.py`)
Thin proxy to Sarvam AI — forwards audio to STT and text to TTS. Handles the 2500-char TTS limit by truncation. Supports 8 Indian language codes and 16 accent voices.

---

### Layer 4 — External Services

| Service | Purpose | Auth |
|---|---|---|
| **NVIDIA NIM** | Primary LLM — `nemotron-3-nano-30B`, streaming | `NVIDIA_API_KEY` |
| **Cerebras** | Fallback LLM — `Qwen-3 235B` | `CEREBRAS_API_KEY` |
| **Sarvam AI** | Indian-language TTS & STT | `SARVAM_API_KEY` |

---

### Layer 5 — Data (TiDB Cloud)

Distributed SQL database with MySQL-compatible wire protocol. SQLAlchemy connects via `mysql+pymysql://` DSN. Schema is auto-migrated at startup by `ensure_schema()` in `database.py`.

**Four tables:**

| Table | Key Columns |
|---|---|
| `users` | `id`, `username`, `email`, `role`, `xp`, `level` |
| `questions` | `id`, `title`, `problem_expr`, `difficulty`, `topic`, `problem_type`, `validation_strategy`, `hints` |
| `submissions` | `id`, `user_id`, `question_id`, `steps_json`, `is_correct`, `score`, `time_taken` |
| `step_logs` | `id`, `submission_id`, `step_number`, `expression`, `is_valid`, `error_message` |

---

## Request Flow — Validate Submission

```
Browser
  │  POST /api/validate
  │  { question_id, steps, latex_steps, time_taken }
  │  Authorization: Bearer <token>
  ▼
FastAPI  →  JWT decode  →  resolve User from TiDB
  │
  ▼
Load Question from TiDB
  │
  ▼
syllabus_engine  →  detect topic + strategy
  │
  ▼
validation_engine.compute_correct_answer()
  │                         │
  │ answer exists           │ answer == None
  ▼                         ▼
validate_steps()        MODE A: AI vs template
(SymPy symbolic)
  │
  │ inconclusive?
  ▼
MODE C: AI re-evaluates vs SymPy reference
  │
  ▼
SymPy correct_answer overrides AI answer
  │
  ▼
Save Submission + StepLogs to TiDB
Award XP  →  recalculate level  →  UPDATE users in TiDB
  │
  ▼
Return JSON
{ steps[], verdict, score, correct_answer,
  feedback, gamification, solution_steps }
```

---

## Deployment

```
Platform:  Render.com (single web service)

Build:
  cd frontend && npm install && npm run build
  cd ../backend && pip install -r requirements.txt

Start:
  cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT

Static:
  FastAPI serves frontend/dist/ with SPA catch-all
  No separate web server needed
```

**Environment variables required:**

| Variable | Value |
|---|---|
| `DATABASE_URL` | `mysql+pymysql://user:pass@host:4000/sage?ssl_ca=...` |
| `NVIDIA_API_KEY` | NVIDIA NIM API key |
| `CEREBRAS_API_KEY` | Cerebras API key |
| `SARVAM_API_KEY` | Sarvam AI API key |

---

## Tech Stack Summary

| Layer | Technology | Version |
|---|---|---|
| Frontend | React + React Router | 19 / 7 |
| Build | Vite | 8 |
| Math input | MathLive | 0.109 |
| Graphing | function-plot | 1.25 |
| Backend | FastAPI + Uvicorn | 0.115 / 0.30 |
| ORM | SQLAlchemy | 2.0 |
| Database | TiDB Cloud (MySQL-compatible) | — |
| Symbolic math | SymPy + SymEngine + mpmath | 1.13 / 0.14 / 1.3 |
| Auth | PyJWT + bcrypt | 2.9 / 4.0 |
| AI primary | NVIDIA NIM | — |
| AI fallback | Cerebras | — |
| Voice | Sarvam AI | — |
| HTTP client | httpx | 0.28 |
| Deployment | Render.com | — |

---

*See also: [WORKFLOW.md](./WORKFLOW.md) for user flows · [RESEARCH_DOMAIN.md](./RESEARCH_DOMAIN.md) for research context*
