# SAGE — Platform Workflow

> Symbolic AI for Guided Education

This document describes the end-to-end workflow of the SAGE platform for both user roles. For system internals and technology choices see [ARCHITECTURE.md](./ARCHITECTURE.md).

---

## Workflow Overview

```
                              ┌─────────┐
                              │  START  │
                              └────┬────┘
                                   │
              ┌────────────────────┴────────────────────┐
              │                                         │
              ▼                                         ▼
     STUDENT PATH                               TEACHER PATH
```

---

## Student Workflow

```
Student Registration
        │
        ▼
Browse Questions
(filter by topic / difficulty)
        │
        ▼
Select a Problem
        │
        ▼
  ┌─────┴──────┐
  │ Input Mode?│
  └─────┬──────┘
  Voice │            │ Keyboard
        │            │
        ▼            ▼
  Sarvam AI STT   MathLive Editor
  (speech → text) (LaTeX input)
        │            │
        └─────┬──────┘
              │
              ▼
      Enter Solution Steps
      (step by step)
         │
         │ ← ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─[need hint?]─ ─ ─► Hint Engine
         │                                             (AI + SymPy)
         ▼
     Submit Solution
              │
              ▼
   ┌──────────────────────┐
   │  Validation Engine   │
   │  (SymPy symbolic     │◄──── AI Engine (NVIDIA / Cerebras)
   │   + AI hybrid)       │      (escalated if SymPy inconclusive)
   └──────────┬───────────┘
              │
       ┌──────┴──────┐
       │ All Steps   │
       │  Correct?   │
       └──────┬──────┘
      YES ◄───┴───► NO
       │              │
       ▼              ▼
  ✓ Correct      ✗ Incorrect
  XP + Level Up  Feedback Shown
       │              │
       └──────┬────── ┘
              │
              ▼
  View Results + Feedback
  (per-step ✓ / ✗)
         │
         │ ─ ─ ─ ─ ─ ─ ─[Explain button]─ ─ ─► Sarvam AI TTS
         │                                      (audio narration)
         ▼
  Update Student Dashboard
  (XP · Level · Topic Mastery)
         │
         ▼
  Save to TiDB
  (Submission + StepLogs)
         │
         ▼
       END
```

---

## Teacher Workflow

```
Teacher Registration
        │
        ▼
Create Question
(title, expression, difficulty, topic)
        │
        ▼
  ┌──────────────┐
  │ Input Method?│
  └──────┬───────┘
Natural  │            │  Image Upload
Language │            │
         ▼            ▼
   format-natural   parse-image
   AI → LaTeX       AI OCR → LaTeX
         │            │
         └─────┬──────┘
               │  (or direct LaTeX)
               ▼
     AI Auto-Analyze Question
     (syllabus_engine → topic · strategy · concept tags)
               │
               ▼
     Save Question to TiDB
               │
               ▼
     View Teacher Dashboard
     (student list sorted: weakest first)
               │
               ▼
      ┌────────────────┐
      │ Weak Students? │
      └────────┬───────┘
      YES ◄────┴────► NO
       │               │
       ▼               ▼
  Flag for Review   All Good ✓
       │               │
       └──────┬────────┘
              │
              ▼
    Export CSV Report
    (/api/dashboard/teacher/report)
              │
              ▼
            END
```

---

## Key Decision Points

| Decision Point | Conditions | Outcome |
|---|---|---|
| Voice or Keyboard? | Student preference | Sarvam AI STT transcript → LaTeX, or MathLive direct input |
| Validation mode | `compute_correct_answer()` returns `None` | MODE A: AI vs template |
| Validation mode | SymPy gives definitive answer | MODE B: Symbolic only |
| Validation mode | SymPy result inconclusive | MODE C: AI vs SymPy reference |
| All Steps Correct? | `verdict == "Correct"` | +100 XP bonus + level check |
| All Steps Correct? | `verdict == "Incorrect"` | Partial XP (10 × valid steps) + feedback |
| Weak Students? | Accuracy below class average | Flagged at top of teacher dashboard |
| Input Method (Teacher) | Natural language text | `POST /api/questions/format-natural` |
| Input Method (Teacher) | Uploaded image | `POST /api/questions/parse-image` (AI OCR) |

---

## XP & Leveling

```
After each submission:

  xp_gained = (number of valid steps × 10)
             + (100 if verdict == "Correct")

  level = 1 + floor(total_xp ÷ 1000)

  ┌──────────┬──────────────┐
  │  Level   │   XP Range   │
  ├──────────┼──────────────┤
  │    1     │    0 – 999   │
  │    2     │ 1000 – 1999  │
  │    3     │ 2000 – 2999  │
  │   ...    │    ...       │
  └──────────┴──────────────┘
```

---

## Data Written Per Submission

```
POST /api/validate
  │
  ├── submissions table
  │     user_id, question_id, steps_json,
  │     is_correct, score, time_taken
  │
  ├── step_logs table  (one row per step)
  │     submission_id, step_number,
  │     expression, is_valid, error_message
  │
  └── users table  (XP + level updated)
        xp += xp_gained
        level = 1 + floor(xp ÷ 1000)
```

---

## Voice Feature Flow

```
Student holds mic button
        │
        ▼
Browser captures audio
        │
        ▼
POST /api/voice/stt  (Sarvam AI proxy)
  audio bytes + language code
        │
        ▼
Sarvam AI STT
  → transcript text
        │
        ▼
Text inserted into MathLive step editor
        │
        ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ (after submit & results)
        │
Student clicks "Explain"
        │
        ▼
POST /api/voice/tts  (Sarvam AI proxy)
  feedback text + voice config
        │
        ▼
Audio blob streamed back → plays in browser

Supported languages:
  en-IN · hi-IN · ta-IN · te-IN
  kn-IN · ml-IN · mr-IN · bn-IN
```

---

## Hint Flow

```
During solving — student requests hint
        │
        ├── POST /api/hint  (question-level)
        │     validation_engine.get_hint()
        │   + AI formula suggestions
        │     → returns: hint text, formulas[], approach
        │
        └── POST /api/step-hint  (per step)
              AI analyses all steps entered so far
              → returns: targeted hint for failing step
```

---

*See [ARCHITECTURE.md](./ARCHITECTURE.md) for system components, tech stack, data models, and deployment details.*
