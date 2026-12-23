# SAGE — Research Idea Document

**Title:**
SAGE: A Neuro-Symbolic Intelligent Tutoring System for Step-Level Validation and
Pedagogical Assessment in Engineering Mathematics

**Version:** 1.0 (Pre-experiment draft)
**Status:** Awaiting experimental results before paper submission

---

## 1. Problem Statement

### 1.1 The Core Gap

Engineering mathematics education faces a persistent challenge: students can produce
a correct final answer through incorrect or incomplete reasoning. Existing AI-based
tools — including large language models (LLMs) such as ChatGPT and Gemini — evaluate
mathematical correctness at the answer level, not at the derivation level. A student
who obtains the right answer by copying it, skipping steps, or applying a flawed
method receives the same feedback as a student who correctly derived every
intermediate step.

This is not merely a theoretical concern. In subjects such as Integral Calculus,
Differential Equations, Fourier Series, Laplace Transforms, and Matrix Algebra —
which form the core of engineering mathematics curricula — the derivation method
is the primary learning outcome. Verifying only the final answer assesses recall,
not procedural understanding.

### 1.2 Limitations of Standalone LLMs

Recent pedagogical benchmarks (KMP-Bench, MathTutorBench) demonstrate that models
which succeed on problem-solving tasks do not automatically succeed as tutors.
Specific limitations include:

1. **No symbolic grounding** — LLMs generate plausible explanations that may be
   mathematically incorrect. A fluent derivation carries no guarantee of correctness.

2. **No step-level verification** — ChatGPT, Gemini, and similar tools evaluate a
   submitted solution holistically. They cannot reliably identify which specific step
   in a multi-step derivation is wrong.

3. **No classroom infrastructure** — General-purpose LLMs have no concept of
   assignments, deadlines, teacher-student relationships, class-level analytics, or
   academic integrity. They are conversational tools, not educational platforms.

4. **Answer leakage** — LLMs readily provide full solutions when asked, undermining
   the pedagogical requirement that students attempt problems before seeing worked
   answers.

5. **No persistent learner modelling** — Each LLM conversation is stateless. The
   system has no memory of a student's history, recurring error patterns, or
   improvement trajectory.

### 1.3 The Research Problem

> **How can a system validate student mathematical reasoning at the step level,
> provide meaningful pedagogical feedback, and serve as structured classroom
> infrastructure — going beyond what general-purpose LLMs offer?**

---

## 2. Proposed Solution

### 2.1 SAGE — Overview

SAGE (Symbolic AI for Guided Education) is a neuro-symbolic intelligent tutoring
system designed specifically for engineering mathematics. It combines:

- **SymPy** — a Python computer algebra system — for deterministic, symbolic
  verification of each student step
- **Large Language Models** (NVIDIA NIM / Cerebras) — for natural language
  reasoning, hint generation, and handling problem types that SymPy cannot evaluate
  directly
- **A structured classroom layer** — assignments, deadlines, classes, teacher
  dashboards, integrity flags, and progress analytics

The key architectural principle is: **symbolic verification is primary; LLM
reasoning is a fallback, never the ground truth.**

### 2.2 What SAGE Does That LLMs Cannot

| Capability | ChatGPT/Gemini | SAGE |
|---|---|---|
| Step-level symbolic validation | No | Yes (SymPy) |
| Correct answer always verified | No | Yes (SymPy overrides AI) |
| Step failure heatmap per question | No | Yes |
| Academic integrity flags | No | Yes |
| Assignment deadlines enforced | No | Yes |
| Teacher class analytics | No | Yes |
| Per-student error profile | No | Yes |
| Solution gated until attempt | No | Yes |
| Multi-language voice (8 Indian) | No | Yes |
| Re-attempt improvement tracking | No | Yes |

---

## 3. System Architecture

### 3.1 High-Level Pipeline

```
Student Input (LaTeX steps via MathLive editor)
        │
        ▼
LaTeX → SymPy string conversion (validation_routes.py)
        │
        ▼
Syllabus Engine → classify problem_type + strategy
        │
        ├─── compute_correct_answer()   ← SymPy reference answer
        └─── generate_solution_steps()  ← SymPy reference path
        │
        ▼
┌─────────────────────────────────────────┐
│  HYBRID VALIDATION DECISION             │
│                                         │
│  Mode A (ai_against_template)           │
│    SymPy has no answer → LLM evaluates  │
│                                         │
│  Mode B (symbolic_fallback) [DEFAULT]   │
│    SymPy validates each step directly   │
│    ↓ if inconclusive                    │
│  Mode C (ai_against_sympy_reference)    │
│    LLM evaluates against SymPy steps    │
│    SymPy correct_answer always wins     │
└─────────────────────────────────────────┘
        │
        ▼
Per-step results (valid/invalid + error classification)
        │
        ├── Save to DB (submissions + step_logs)
        ├── Award XP + recalculate level
        ├── Run integrity check (too_fast, single_step, perfect_first)
        └── Return verdict + feedback + gamification to student
```

### 3.2 SymPy Validation Coverage

The symbolic engine covers the full engineering mathematics syllabus:

| Topic | Validation Method |
|---|---|
| Integral Calculus | Antiderivative differentiation check |
| Matrices / Eigenvalues | Characteristic polynomial, eigenvalue set |
| Laplace / Inverse Laplace | Symbolic transform + L-notation parsing |
| Fourier Series (a₀, aₙ, bₙ) | Non-positional pattern + symbolic equality |
| Ordinary Differential Equations | Multi-branch: RHS match, antiderivative, IC |
| Vector / Multivariable | Gradient, divergence, curl verification |
| Probability & Statistics | Deterministic count checks + formula patterns |

### 3.3 Three-Layer System Design

```
Layer 1 — Symbolic Core (SymPy)
  Deterministic. Fast. Topic-specific validators.
  Provides ground-truth correct answer and reference solution path.

Layer 2 — LLM Reasoning (NVIDIA NIM / Cerebras)
  Called only when SymPy is inconclusive.
  Evaluates natural-language and LaTeX steps against SymPy reference.
  Cannot override SymPy's correct_answer.

Layer 3 — Pedagogical Infrastructure
  Classroom assignments with time windows.
  Teacher analytics and step failure heatmaps.
  Student error profiles and re-attempt tracking.
  Academic integrity detection.
  Multilingual voice walkthroughs (Sarvam AI, 8 Indian languages).
```

### 3.4 Tech Stack Summary

| Component | Technology |
|---|---|
| Frontend | React 19, Vite 8, MathLive 0.109 |
| Backend | FastAPI 0.115, Python 3.11, Uvicorn |
| Symbolic engine | SymPy 1.13, SymEngine 0.14, mpmath |
| Primary LLM | NVIDIA NIM (Nemotron-3-nano-30B) |
| Fallback LLM | Cerebras (Qwen-3-235B) |
| Voice | Sarvam AI (TTS + STT, 8 Indian languages) |
| Database | TiDB Cloud (distributed MySQL-compatible SQL) |
| Deployment | Render.com |

---

## 4. Research Objectives

**RO1.** Design and implement a step-level symbolic validation engine for
engineering mathematics that covers at least 10 topic domains (integrals, matrices,
Laplace, Fourier, ODEs, vector calculus, probability, etc.) and achieves higher
validation accuracy than standalone LLM evaluation.

**RO2.** Develop a hybrid neuro-symbolic evaluation pipeline that combines SymPy
deterministic verification with LLM reasoning as a fallback, ensuring the symbolic
engine's answer always takes precedence.

**RO3.** Build a full classroom infrastructure layer — assignments, deadlines,
classes, teacher analytics, integrity flags — that makes SAGE operable as an
institutional assessment tool, not just a practice assistant.

**RO4.** Evaluate SAGE against standalone LLM baselines (ChatGPT, Gemini) on
step-level validation accuracy, false positive/negative rates, and topic coverage,
using real student submissions from an engineering mathematics class.

**RO5.** Measure pedagogical outcomes through a student pilot study: improvement
across re-attempts, hint effectiveness, time-on-task correlation with score, and
user experience ratings.

---

## 5. Novelty Compared to Existing Approaches

### 5.1 Compared to Standalone LLMs (ChatGPT, Gemini)

Standalone LLMs generate answers and explanations. They do not:
- Verify steps symbolically
- Maintain a persistent learner record
- Enforce classroom structure (assignments, deadlines)
- Detect academic integrity signals
- Give teachers step-level class analytics

SAGE treats LLMs as one component of a larger pipeline, not as the pipeline itself.

### 5.2 Compared to SymCode (Bagheri Nezhad et al., EACL 2026)

SymCode converts mathematical reasoning into verifiable code using SymPy as an
execution backend. It addresses *isolated reasoning tasks* — verifying whether a
mathematical claim is correct.

SAGE extends this to the **full tutoring loop**:
- Students submit step-by-step derivations (not just code)
- Each step is validated individually against topic-specific symbolic validators
- Results feed into a persistent learner model, teacher dashboard, and gamification
- The system operates as classroom infrastructure with assignments and deadlines

### 5.3 Compared to Classical ITS (AutoTutor, ASSISTments)

Classical ITS systems use rule-based pedagogical models with fixed dialogue trees.
They are limited to predefined problem structures and cannot handle the open-ended
mathematical derivations that engineering mathematics requires.

SAGE uses SymPy for deterministic correctness checking across a broad problem space,
and LLMs for natural language flexibility — combining the reliability of classical
ITS with the adaptability of generative AI.

### 5.4 Core Novelty Statement

> SAGE is the first open platform that combines:
> (1) topic-specific symbolic step validation using a CAS,
> (2) LLM-based fallback evaluation with symbolic answer override,
> (3) full pedagogical classroom infrastructure including assignments,
>     integrity detection, and per-student error profiling,
> for the domain of undergraduate engineering mathematics.

---

## 6. Research Questions

**RQ1.** How accurately does SAGE's hybrid neuro-symbolic pipeline validate
student derivation steps compared to standalone LLM evaluation?

**RQ2.** What is the topic-level coverage and failure rate of the SymPy symbolic
engine across the 15 engineering mathematics topics in the curriculum?

**RQ3.** Does step-level feedback improve student performance across re-attempts
compared to answer-only feedback?

**RQ4.** What error types (sign errors, missing constants, wrong formulas, etc.)
occur most frequently in student submissions, and can automated classification
support targeted remediation?

**RQ5.** How do students and teachers perceive SAGE as a classroom tool compared
to general-purpose AI assistants?

---

## 7. Scope and Limitations

**In scope:**
- Undergraduate engineering mathematics (Sem 1–4 level)
- 15 topic domains matching Indian university syllabus
- Step-by-step symbolic expression validation
- Classroom deployment with teacher-student workflow

**Out of scope (current version):**
- Proof-based mathematics (formal theorem proving)
- Programming or algorithm problems
- Primary or secondary school mathematics
- Real-time collaborative solving

**Known limitations:**
- SymPy cannot evaluate all problem types — approximately 30–40% of Fourier
  series variants and some complex ODE forms fall back to LLM evaluation
- LLM fallback introduces the risk of incorrect verdicts when SymPy is unavailable
- Voice features require Sarvam AI API availability
- No prerequisite skill mapping yet (planned)

---

## 8. Expected Contributions

1. **A working system** — SAGE is a fully implemented, deployable platform.
   The source code, architecture, and deployment configuration are available.

2. **A hybrid validation pipeline** — A three-mode neuro-symbolic evaluation
   engine for engineering mathematics that prioritises symbolic correctness.

3. **An error classification taxonomy** — 12 error categories derived from
   student submissions, with automated classification via regex-based rules
   applied to SymPy error messages.

4. **Empirical evaluation** — Step-level validation accuracy against LLM baselines,
   topic coverage matrix, and student pilot study results (to be added).

5. **Open classroom infrastructure** — Assignment system, integrity flags,
   step heatmap, error profiles — features unavailable in existing tools.

---

## 9. Relationship to Survey Paper

This research directly addresses three gaps identified in the survey
*"Human-Centric and Trustworthy Generative AI in Education"*:

- **Reliability gap** [Survey §8]: SAGE addresses LLM fluency ≠ correctness
  by using SymPy as the ground truth for mathematical verification.

- **Verification gap** [Survey §8]: The survey notes that SymCode verifies
  isolated tasks, not the full tutoring loop. SAGE extends verification to
  the complete student submission workflow.

- **Pedagogical gap** [Survey §8]: SAGE separates problem-solving evaluation
  from tutoring infrastructure, as the survey recommends, through its
  three-layer architecture (symbolic core + LLM reasoning + pedagogical layer).

The survey's recommended architecture — *"separate language generation from
learner-state estimation, retrieval, pedagogical control and deterministic
verification"* — is the design principle SAGE implements.

---

*Next document: `experimental_log.md` — to be populated after running
the experiments described above.*
