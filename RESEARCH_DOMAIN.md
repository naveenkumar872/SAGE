# Figure 2.1: SAGE Research Domain

> **SAGE — Symbolic AI for Guided Education**
> Interdisciplinary Research Landscape

---

## Overview

SAGE sits at the intersection of three established research domains. Each domain contributes a distinct body of knowledge, and the overlaps between them define the specific research problems SAGE addresses.

---

## The Three Core Domains

### 1. AI & Machine Learning
Research in large language models, neural reasoning, and symbolic AI. SAGE draws on this domain for its AI evaluation engine (NVIDIA NIM, Cerebras), natural language understanding (question formatting), and AI-generated hints and feedback.

**Key sub-fields used:**
- Large Language Models (LLMs)
- Symbolic AI & knowledge representation
- Neural reasoning and inference
- Voice & NLP — multilingual STT/TTS (Sarvam AI)

---

### 2. Mathematics Education
Research in pedagogy, curriculum design, formative assessment, and step-by-step learning theory. SAGE draws on this domain for its problem structure, hint scaffolding, per-step feedback philosophy, and teacher-facing analytics.

**Key sub-fields used:**
- Engineering Mathematics curriculum (calculus, linear algebra, transforms, ODEs)
- Step-by-step problem solving pedagogy
- Formative assessment design
- Gamification in learning (XP, levels, progress tracking)

---

### 3. Computational Mathematics
Research in computer algebra systems (CAS), symbolic computation, and formal proof verification. SAGE draws on this domain for its SymPy-based validation engine — the core that checks each student step for mathematical correctness.

**Key sub-fields used:**
- Computer Algebra Systems (SymPy, SymEngine, mpmath)
- Symbolic differentiation, integration, and transformation
- Multi-domain problem solving (integrals, ODEs, matrices, Fourier, Laplace, probability)
- Real-time feedback and step verification

---

## The Three Intersection Zones

### AI ∩ Mathematics Education → Intelligent Tutoring Systems
The overlap of AI and pedagogy produces adaptive learning and intelligent tutoring. SAGE's hint engine and AI feedback system live here — AI that understands not just whether an answer is correct, but *why* a student made a mistake and *how* to guide them forward.

### AI ∩ Computational Mathematics → Neural-Symbolic Integration
The overlap of neural AI and formal symbolic systems is the most novel aspect of SAGE's architecture. Rather than choosing one or the other, SAGE uses a hybrid strategy: SymPy validates symbolically first; the LLM is only escalated when symbolic methods are inconclusive. This neural-symbolic integration is an active research frontier.

### Mathematics Education ∩ Computational Mathematics → Computer-Aided Assessment
The overlap of pedagogy and CAS produces automated assessment tools. SAGE's validation engine sits here — it applies CAS-grade symbolic checking to evaluate student work in the same way a human examiner would check a derivation, step by step.

---

## SAGE at the Centre

SAGE occupies the centre — the intersection of all three domains. Its hybrid validation engine combines:
- **SymPy** (computational mathematics) for rigorous symbolic checking
- **LLMs** (AI & ML) for natural language understanding and context-aware feedback
- **Step-by-step pedagogy** (mathematics education) for scaffolded guidance

This three-way intersection is what makes SAGE distinct from a plain CAS tool (no pedagogy, no AI), a plain AI tutor (no symbolic rigor), or a plain e-learning platform (no CAS validation).

---

## Research Domain Map

```
         ┌────────────────────────┐         ┌────────────────────────┐
         │    AI & Machine        │         │    Mathematics         │
         │    Learning            │         │    Education           │
         │                        │         │                        │
         │  LLMs · Symbolic AI    │         │  Pedagogy · Curriculum │
         │  Neural Reasoning      │         │  Step-by-Step Learning │
         └──────────┬─────────────┘         └──────────┬─────────────┘
                    │                                   │
         ┌──────────┴───────────────────────────────────┴─────────────┐
         │            Voice & NLP             Intelligent Tutoring     │
         │                                    Adaptive Learning        │
         │                        ┌─────────────────┐                 │
         │                        │      SAGE        │                 │
         │  Neural-Symbolic  ◄────│  Hybrid Valid.  │────►  Computer  │
         │  Integration           │  Engine          │      Aided     │
         │                        └─────────────────┘      Assessment │
         └──────────┬───────────────────────────────────────┬─────────┘
                    │                                        │
         ┌──────────┴─────────────┐         ┌──────────────┴──────────┐
         │    Computational       │         │   Multi-domain CAS       │
         │    Mathematics         │         │   Real-time Feedback     │
         │                        │         │   & Hints                │
         │  SymPy · CAS           │         │                          │
         │  Symbolic Computation  │         │                          │
         │  Formal Proofs         │         │                          │
         └────────────────────────┘         └──────────────────────────┘
```

---

## Research Gaps SAGE Addresses

| Gap | How SAGE Addresses It |
|---|---|
| CAS tools give answers, not guidance | SAGE validates each step individually with pedagogical feedback |
| AI tutors lack mathematical rigor | SymPy symbolic engine provides ground-truth validation; AI is only a fallback |
| E-learning platforms ignore procedural reasoning | Step-by-step submission model forces students to show working |
| Generic feedback ignores topic context | Syllabus engine classifies each question; feedback is domain-specific |
| Voice barriers for regional students | Sarvam AI TTS/STT supports 8 Indian language variants |
| Teachers lack fine-grained class insight | Dashboard ranks students by accuracy, flags weakest learners first |

---

*See [ARCHITECTURE.md](./ARCHITECTURE.md) for system design and [WORKFLOW.md](./WORKFLOW.md) for the platform's user flows.*
