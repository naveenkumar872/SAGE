# SAGE | Project documentation

**Symbolic AI for Guided Education** · Implementation and evaluation snapshot · 21 December 2026

[Mathematical methodology](MATHEMATICAL_METHODOLOGY.md) · [Review and verified references](REVIEW_AND_REFERENCES.md) · [Black and white PNG figures](Figures/PNG) · [Vector PDF figures](Figures/PDF)

## What changed

SAGE prepares a worked reference when a teacher creates a question. The reference includes the answer, the mathematical facts that make it true and the rules used to check student work. On submission, the checker asks what each line claims. It can accept different solution paths and flag an incorrect premise even when the final answer is right.

An optional language model can help a teacher express a problem in a supported format. It can also reason about a student's work to suggest a next step on request. **The local checker assigns automatic grades. A teacher resolves uncertain steps.** A model suggestion can still misinterpret a problem, so the teacher should compare the preview with the original.

### A case that distinguishes the two approaches

For a uniformly drawn card from a standard 52-card deck, let A mean drawing a king.

| Submitted line | What the checker compares | Decision |
|---|---|---|
| `n(A) = 12` | There are four kings. Twelve counts all face cards. | False |
| `n(S) = 67` | The sample space contains 52 cards. | False |
| `P(A) = 4/52` | The probability equals 1/13. | True, final |

The attempt is **Incorrect**, with one of three lines valid and a score of **33.33/100**. Checking only the last line would accept it. A student may instead write `n(A') = 48` and `P(A) = 1 - 48/52 = 1/13`. Both lines are valid. The checker uses the complement rule without requiring the teacher's sequence of steps.

## Architecture

[![Figure 1. Teacher and student workspaces connect to the API, optional language model, local mathematical services and SQL storage.](Figures/PNG/01-architecture.png)](Figures/PDF/01-architecture.pdf)

*Figure 1. Components and responsibilities. The dashed arrow denotes optional language-model requests. The mathematical services share local rules.*

| Component | Responsibility | Implementation location |
|---|---|---|
| React and Vite interface | Teacher authoring, MathLive input, KaTeX rendering, attempts and feedback | `frontend/` |
| FastAPI | Access checks, question persistence, validation and review endpoints | `backend/routes/question_routes.py` and `backend/routes/validation_routes.py` |
| Language-model service | Suggest a structured operation, format a question or generate a hint when requested | `backend/ai_engine.py` and request handlers |
| Reference builder | Compute mathematical facts and a worked solution, then test the generated lines | `backend/question_reference.py` |
| Mathematical checker | Normalize notation, parse restricted expressions and apply rules to claims | `backend/latex_steps.py`, `reference_math.py`, `probability_rules.py` and `step_checks.py` |
| Feedback and persistence | Summarize checks, store the reference and submission history, and record review decisions | `backend/validation_engine.py` and SQLAlchemy models |

### Authoring and storage

1. The teacher enters a title, question and topic. The optional `/api/questions/format-natural` route lets the language model propose an operation and input. The server accepts a fixed list of operations covering integration, differentiation, equations, introductory differential equations, determinants, Laplace transforms, probabilities and means.
2. For probability and mean questions, the operation uses the original question text. Other proposed inputs must preserve numerical tokens and meet syntax checks. The server guards against dropping an explicit initial condition. These checks cannot detect every change of sign, grouping, variable meaning or order of bounds.
3. The server computes a candidate with SymPy and domain rules. It grades its own worked steps and requires a **Correct** result for automatic verification. This checks consistency. A mistake shared by the builder and checker can survive the test.
4. The teacher previews the result through `/api/questions/reference`. The creation route uses a server-generated reference. If construction fails, the teacher can explicitly confirm a manual answer and worked steps. Submissions for those manual items go to review.
5. The question stores `reference_json` with the version, source problem, domain, source title when available, status, kind, facts, rules, worked steps and answer. A process-local cache holds up to 128 computed entries. A missing or stale reference can be rebuilt on first use. Matching teacher-confirmed items can survive a version change.

### Submission and review

[![Figure 2. Each normalized claim yields true, false or unknown. The final verdict observes review, error and completion conditions in that order.](Figures/PNG/02-validation.png)](Figures/PDF/02-validation.pdf)

*Figure 2. Validation loop. An accepted step can update mathematical state. A false or unrecognized line remains in the record and cannot change that state.*

- `POST /api/validate` checks access and assignment conditions, keeps ordered nonblank lines, rejects lines over 500 characters and normalizes mathematical notation. It uses the saved reference and calls the local checker.
- A recognized step can establish a fact, introduce a valid substitution or express a result. A correct terminal line cannot cancel a previous error. An unsupported claim receives **Needs Review**, even if a different line is false.
- Pending work has no released score and earns no experience points (XP) until review. The question's teacher decides exactly the pending rows and indicates whether the solution is complete. The server recalculates the result and guards against a second resolution.
- A student can request help through the hint endpoints. The step-hint request can include the student's working. Routine grading does not require an external model call. Sharing work with a provider for hints requires a separate privacy assessment.
- Solution visibility depends on the access route, attempts and any applicable unlock approval. Exposure to a worked answer can affect a later attempt.

[![Figure 3. A teacher authors, checks and publishes a question. The student attempts it, receives a decision or review, and may retry.](Figures/PNG/03-assessment.png)](Figures/PDF/03-assessment.pdf)

*Figure 3. Assessment workflow. A question can have a complete worked solution while still requiring a teacher to assess student steps.*

## What the project data establish

### Question inventory

The local research export contains **86 questions**. Of these, **83** have a worked answer. Five ambiguous readings were confirmed during preparation. The inventory includes assisted preparation and manual decisions, so the count of answers measures availability.

| Current grading route | Items | Share of all 86 |
|---|---:|---:|
| Automatic step checking | 67 | 77.91% |
| Worked reference with teacher review | 16 | 18.60% |
| Missing a usable question or answer | 3 | 3.49% |

The automatic group comprises 50 integrals, six probability questions, four Laplace transforms, two determinants, two initial-value problems, two means and one derivative. Items 29, 30 and 42 remain excluded from solved counts because the source material was incomplete or unrelated. None of these counts measures mathematical accuracy.

### Controlled software experiment

**Question.** How often does checking all submitted lines catch a flawed solution that ends with the right answer?

The experiment used 24 constructed problems and eight separate submissions per problem. Each submission is called a *trace*. The same checker ran twice on each trace, once with all lines and once with the last line alone. The comparison isolates which lines the checker sees. It does not reconstruct an older deployment or measure an LLM grader. The expected labels were set by the designs in [the experiment script](Evidence/benchmark.py).

| Constructed trace type | Expected | All lines | Last line only |
|---|---|---|---|
| Direct solution | Correct | 24 correct | 24 correct |
| Equivalent method | Correct | 24 correct | 24 correct |
| Wrong setup, right answer | Incorrect | 24 incorrect | 24 correct |
| Wrong final result | Incorrect | 24 incorrect | 24 incorrect |
| Valid work stops early | Incomplete | 24 incomplete | 24 incomplete |
| True prose with valid work | Correct | 24 reviews | 24 correct |
| True prose, false setup, right answer | Incorrect | 24 reviews | 24 correct |
| Undefined expression, right answer | Incorrect | 6 incorrect, 6 reviews, 12 correct | 24 correct |

[![Figure 4. Of 96 invalid traces, all-line checking accepts 12, decides against 54 and refers 30. Last-line checking accepts 72 and decides against 24.](Figures/PNG/04-benchmark.png)](Figures/PDF/04-benchmark.pdf)

*Figure 4. Decisions grouped by the expected class. The open segment combines Incorrect and Incomplete. Hatching indicates pending review. Counts appear inside bars. Each bar sums to its class size.*

| Metric | All lines | Last line only |
|---|---:|---:|
| Automatic decisions / all traces | 138/192 (71.88%) | 192/192 (100%) |
| Sent to review / all traces | 54/192 (28.13%) | 0/192 (0%) |
| Exact matches / all traces | 126/192 (65.63%) | 120/192 (62.50%) |
| Exact matches / automatic decisions | 126/138 (91.30%) | 120/192 (62.50%) |
| Invalid traces accepted / invalid traces | 12/96 (12.50%) | 72/96 (75.00%) |
| Valid traces accepted / valid traces | 48/72 (66.67%) | 72/72 (100%) |
| Valid traces / all accepted traces | 48/60 (80.00%) | 72/144 (50.00%) |

**Interpretation.** Checking all lines prevented 60 invalid acceptances in these probes. Of those 60, the checker rejected 30 and referred 30. It also sent 24 valid solutions containing prose to review. Comparing agreement only among automatic decisions hides the work deferred to teachers. The remaining 12 false acceptances expose a loss of domain information during simplification. The [methodology](MATHEMATICAL_METHODOLOGY.md) gives the examples and denominators.

### Historical repeat attempts

The historical export contains 529 submissions. Excluding 11 teacher-role rows gives 518 scored student-role submissions from 21 account codes. One account contributed 311 of 518 attempts (60.04%). The attempt-weighted mean was 65.13. Giving each account equal weight yielded 61.01. An account code does not establish a distinct learner.

Across all 529 records, 527 lacked the newer verdict field. Of 582 step-log rows, 415 lacked an expression. Only 90 submissions had exactly aligned logs, 420 had partial or uncertain alignment and 19 had no logs. Historical scores cannot be used as independent labels for today's checker.

[![Figure 5. Account-weighted score changes range from negative 5.6 points with matched logs to positive 43.0 outside the test window.](Figures/PNG/05-sensitivity.png)](Figures/PDF/05-sensitivity.pdf)

*Figure 5. Changes in recorded scores under different inclusion rules. Each row gives the number of accounts. Subgroups overlap. The horizontal segments run from zero to the observed change and do not represent confidence intervals.*

| Inclusion rule | Accounts | Repeated account–question pairs | Earlier | Later | Change in points |
|---|---:|---:|---:|---:|---:|
| First to last attempt | 15 | 55 | 44.31 | 58.11 | +13.80 |
| First to second attempt | 15 | 55 | 44.31 | 54.63 | +10.32 |
| Exactly aligned logs at both endpoints | 9 | 11 | 50.00 | 44.44 | −5.56 |
| Exclude the busiest account | 14 | 29 | 43.61 | 56.20 | +12.59 |
| Exclude pairs touching the test window | 6 | 43 | 35.46 | 78.50 | +43.04 |
| Same-day endpoints | 14 | 40 | 47.42 | 59.55 | +12.14 |
| Different-day endpoints | 2 | 15 | 27.35 | 61.01 | +33.66 |

Eight accounts had a higher average on the last attempt, four were unchanged and three were lower. The direction reverses for the small group with matched endpoint logs. Removing the test window also changes the account mix. The figures describe retry behavior. They cannot establish learning, retention or a causal effect of feedback. No additional participants or scores were generated for this analysis.

### Computational measurements

[![Figure 6. The median local grading times are 0.53 milliseconds for last-line and 1.13 milliseconds for all-line checking.](Figures/PNG/06-runtime.png)](Figures/PDF/06-runtime.pdf)

*Figure 6. Local grading time for 192 constructed traces. Each trace contributes the median of three timed calls for each policy. The 95th percentile uses the nearest rank.*

| Measurement | All lines | Last line only |
|---|---:|---:|
| Median grading time | 1.1294 ms | 0.5289 ms |
| 95th percentile | 7.5381 ms | 3.7531 ms |

The median first reference build across 24 tasks was 26.79 ms after clearing the outer cache. These timings cover one local Windows environment. The grade measurements exclude normalization, reference construction, database access, network requests, model calls and human review. Production response time remains unmeasured.

## Limits and priorities

1. **Preserve mathematical domains.** Store exclusions from the original syntax before simplifying. Require review if equivalence on the requested domain cannot be established. Add regression cases for removable singularities and undefined initial values.
2. **Check problem interpretation.** Keep the original text, the interpreted problem and teacher confirmation together. Replaying a generated solution alone cannot verify the teacher's intention.
3. **Assess explanations separately.** Unsupported prose can trigger review. A correct result alone may pass, and the checker does not prove every transition follows from the previous line. More valid lines can increase partial credit.
4. **Measure real use independently.** Obtain permission for research, distinguish testing from classroom activity and preserve checker versions. Use independent mathematical annotations for validation and separate assessments on previously unseen questions for learning outcomes. See [the research review](REVIEW_AND_REFERENCES.md).

## Supporting material

The [experiment records](Evidence/results.json) contain constructed problems, submitted lines, design labels, decisions and times. The [history summary](Evidence/history.json) contains aggregates only. [The methodology](MATHEMATICAL_METHODOLOGY.md) explains how to regenerate the results and figures. The PNG versions are 600 dpi black and white images. The PDF versions contain vector lines and embedded Times New Roman.
