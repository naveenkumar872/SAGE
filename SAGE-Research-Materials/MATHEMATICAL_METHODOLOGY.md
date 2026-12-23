# Mathematical methodology

[Project documentation and results](PROJECT_DOCUMENTATION.md) · [Review and references](REVIEW_AND_REFERENCES.md) · [Implementation used in the experiment](Evidence/checker)

## 1. Reference construction

Write a teacher's question as $q=(p,d,t)$, where $p$ is the problem expression, $d$ is the selected domain and $t$ is the title. The title matters because it can carry an initial condition. Let $B_d$ denote the local builder for the recognized operation. The private reference is

$$
R_q=(k,F,\mathcal R,W,a,\sigma,v).
$$

Here $k$ is the checker type, $F$ contains problem facts, $\mathcal R$ describes the applicable rules, $W$ contains the worked lines, $a$ is the computed answer, $\sigma$ is the reference status and $v$ is the version. The stored record also preserves the source fields. The executable checks reside in domain functions. The text in $\mathcal R$ describes these checks.

For the automatic route, let $G_R(S)$ denote the verdict on an ordered list of lines $S$ using reference $R$. The consistency test is

$$
\operatorname{verified}(q)=
\mathbf{1}\{B_d(q)\text{ succeeds and }G_{R_q}(W)=\mathrm{Correct}\}.
$$

A failed construction or replay requires teacher input. A confirmed manual solution supplies an explanation while leaving the grading decision to the teacher. The test reuses the same checker as submission grading. It cannot independently certify that the interpretation or rule implementation is correct.

### Algorithm 1. Prepare and store a reference

```text
Input   Teacher's problem, domain and title
Output  A versioned reference or a request for teacher confirmation

1. If formatting assistance is requested, obtain a named operation and input.
2. Validate the request. Preserve the original text for probability and mean.
3. Parse the teacher's chosen problem and dispatch to a supported builder.
4. Compute facts, an answer and worked lines using local mathematical rules.
5. Apply the builder's checks and replay the worked lines through the checker.
6. If replay succeeds, show the preview and use the server reference on save.
7. Otherwise request a teacher-confirmed answer and steps for manual review.
8. Save source fields and reference metadata with the question.
```

The language model can propose an operation. It cannot mark a generated answer as verified. A proposed input may preserve the digits while reversing an integral's bounds. The teacher's comparison with the original remains important.

## 2. A line is a claim

Let $S=(s_1,\ldots,s_n)$ contain the nonblank lines, with $n\geq1$. Normalization $N$ converts supported mathematical notation to a representation the checker can parse. The function $C_k$ depends on the reference and on previously accepted state $H_{i-1}$.

$$
(v_i,f_i,\widehat H_i,m_i)=C_k(N(s_i),R_q,H_{i-1}).
$$

- $v_i$ is **true**, **false** or **unknown**. A false line contradicts a recognized check. Unsupported input, a caught parsing error or an undecidable check can lead to unknown.
- $f_i$ indicates a terminal claim, such as an evaluated probability or the particular solution of an initial-value problem.
- $\widehat H_i$ is candidate state, which can hold a substitution or antiderivative. $m_i$ is feedback for the line.

Start with the mathematical facts in $R_q$, any required parsed answer and a false completion flag $b_0$. Update by

$$
H_i=\begin{cases}
\widehat H_i & v_i=\mathrm{true},\\
H_{i-1} & \text{otherwise},
\end{cases}
\qquad
b_i=b_{i-1}\lor[(v_i=\mathrm{true})\land f_i].
$$

An error cannot overwrite a previously accepted substitution. The checker still evaluates later lines so it can tell the student which claims were valid. Completion can occur before the last line. Every line still contributes to the verdict.

### Algorithm 2. Evaluate an attempt

```text
Input   Ordered lines S and private reference R
Output  Line decisions, verdict, score and XP

1. Load the reference. Rebuild a missing or stale entry when required.
2. Initialize state, an empty decision list and complete = false.
3. For each nonblank line in order
       Normalize notation.
       Copy the current state and apply the rule for the recognized claim.
       On a supported exception, mark the line unknown.
       If true, keep the candidate state and update the completion flag.
       Record the decision and any feedback.
4. If any line is unknown, return Needs Review with a pending score and zero XP.
5. If any line is false, set the verdict to Incorrect.
6. Otherwise, if completion is false, set it to Incomplete.
7. Otherwise set it to Correct.
8. Calculate the score and XP and store the result.
```

For a manual question, the lack of an automatic rule makes the lines pending. At resolution the teacher supplies decisions only for pending rows and explicitly indicates completion. The server summarizes the recorded rows. It does not rerun the symbolic reasoning with new intermediate state.

## 3. Mathematical tests

### Expression equivalence and its limit

For two parsed expressions $u$ and $w$, the shared helper first computes $z=\operatorname{simplify}(u-w)$. A zero result passes. A demonstrably nonzero expression or a residual polynomial after the zero test fails. When symbolic equality remains unresolved, the helper can return unknown. Individual domain handlers decide how to handle an inconclusive comparison. Some require an explicit true result and treat any other result as failure.

The desired test for two expressions required to be valid throughout a domain $D$ is stronger.

$$
E_D(u,w)=\mathbf{1}\{D\subseteq\operatorname{dom}(u)\cap\operatorname{dom}(w)
\ \land\ \forall x\in D,\ u(x)=w(x)\}.
$$

**Known gap.** The current calculus parser can simplify $x^2+0/(x-1)$ to $x^2$ before the domain is inspected. The submitted expression has no value at $x=1$. A derivative check after cancellation can still pass. A proposed correction is to retain restrictions from the original expression tree, test required points and intervals, and refer unresolved restrictions to the teacher. This stronger test was not part of the measured implementation.

### Probability

For a finite uniform sample space $\Omega$, event $A$, $m=|\Omega|$ and $c=|A|$, the checker has distinct targets.

$$
n(S)=m,\qquad n(A)=c,\qquad n(A^c)=m-c,
$$
$$
P(A)=\frac{c}{m}=1-P(A^c),\qquad P(A^c)=\frac{m-c}{m}.
$$

The rule stays the same across supported experiments. The question supplies the counts. For a deck the program enumerates rank and suit pairs and applies recognized filters, including intersection and union. A red king has $c=2$, a king has $c=4$ and a face card has $c=12$. One fair toss uses $m=2$ and a fair six-sided die uses $m=6$. Multiple draws, conditional sampling and weighted experiments fall outside this model.

The probability routine uses exact fractions. It also accepts a correctly rounded decimal for the target probability with at least three decimal places in the supported syntax. A count may be a valid intermediate step even when it differs from the probability. A symbolic rule such as `P(A)=n(A)/n(S)` alone does not supply a numeric final claim.

### Equations

For a supported univariate equation $L(x)=U(x)$ let $Z(L,U)=\{x\in\mathbb R:L(x)-U(x)=0\}$. The checker compares the proposed set to the original real solution set. For example, $2x+6=10$, $2x=4$ and $x=2$ have the same set. For $x^2=4$, the line $x=2$ alone loses $-2$. A complete set can be written as `x ∈ {-2,2}`.

The automatic builder requires a nonempty, finite, representable real solution set. The implemented equation parser restricts the polynomial degree to at most four and rejects several division and negative-power forms. This can refer a mathematically sound transformation to review. Branch-by-branch proofs are outside the current set comparison.

### Integration and initial conditions

For an integrand $h$, a candidate primitive $F$ is checked by $F'(x)=h(x)$. For definite integrals the terminal value is $F(b)-F(a)$. An individual endpoint such as $F(b)$ remains intermediate even when $F(a)=0$. A constant shift in a primitive leaves the definite integral unchanged.

For the substitution $u=g(x)$ and submitted integrand $j(u)$, the local check compares $j(g(x))g'(x)$ with $h(x)$. When limits are present it also compares the proposed ordered pair with $(g(a),g(b))$. These checks rely on the supported syntax and do not prove every analytic condition for a change of variables.

For $y'=h(x)$ and $y(x_0)=y_0$, a candidate particular solution $Y$ must satisfy both $Y'=h$ and $Y(x_0)=y_0$. For $y'=2x+1$, $y(1)=3$, the expression $x^2+x+C$ passes as intermediate work. Substituting the initial value gives $C=1$ and $y=x^2+x+1$ completes the solution. Without an initial condition, checking the derivative alone may accept a particular primitive without demanding an explicit arbitrary constant.

### Other supported checks

| Family | Facts or intermediate claim | Computed target and scope |
|---|---|---|
| Arithmetic mean | Sum and count of a list of at most 50 numeric terms | $\bar x=\sum_i x_i/n$ |
| Derivative | Original polynomial in $x$ | $f'(x)$ for degree at most 20 |
| Determinant | Entries of a two-by-two integer matrix | $ad-bc$, cross-checked during construction with the matrix determinant |
| Laplace transform | Input function and stored convergence information | The builder tests inverse recovery for supported transforms. The grading rule compares the transform expression and does not require the student to state its convergence region. |

## 4. Verdict and partial credit

Let $T$ count true lines, $F_-$ count false lines and $U$ count unknown lines. The first matching case prevails.

$$
V=\begin{cases}
\mathrm{Needs\ Review} & U>0,\\
\mathrm{Incorrect} & U=0,\ F_->0,\\
\mathrm{Incomplete} & U=F_-=0,\ b_n=0,\\
\mathrm{Correct} & U=F_-=0,\ b_n=1.
\end{cases}
$$

For a resolved attempt the score and experience award are

$$
\operatorname{score}=100\,\frac{T}{n+\mathbf{1}\{V=\mathrm{Incomplete}\}},
\qquad
\operatorname{XP}=10T+100\mathbf{1}\{V=\mathrm{Correct}\}.
$$

| Line outcomes | Completion | Verdict | Score | XP |
|---|---|---|---:|---:|
| False, false, true | Yes | Incorrect | 33.33 | 10 |
| True, true | No | Incomplete | 66.67 | 20 |
| True, true | Yes | Correct | 100.00 | 120 |
| Unknown, false, true | Yes | Needs Review | Pending | 0 pending review |

Line counts affect both rewards and partial credit. Splitting work into extra correct lines can change a score. A single correct terminal claim can receive full marks. These rules do not measure proof completeness or independent mastery.

## 5. Computational cost

Let $L_i$ be the length of line $i$, $h_i$ the number of stored state entries, $P_i$ the normalization and parsing cost, $M_i$ the mathematical work, and $J(R)$ the cost of loading and decoding a saved reference. The checker makes one pass over the lines.

$$
T_{\rm attempt}=J(R)+\sum_{i=1}^{n}\bigl(P_i+M_i+O(1+h_i)\bigr)+O(n).
$$

The state copy is shallow. The last term covers summarization. The line count determines the number of dispatches. Symbolic solving, expansion, differentiation, simplification and expression size determine the cost of a dispatch. A 500-character limit on each submitted line does not imply a linear bound on symbolic work.

| Operation | Dominant work |
|---|---|
| Finite probability model | Enumerating $m$ outcomes for a bounded set of filters costs $O(m)$ time and space. The supported $m$ values are 2, 6 and 52. Rational arithmetic also depends on integer size. |
| Reference construction | Parsing, domain-specific solving, builder checks, replay of the worked lines and serialization. An optional external formatting request adds separate latency. |
| Grading | For bounded state and fixed per-line mathematical work, traversal is linear in $n$. Intermediate symbolic expressions can grow, so this simplification does not give a general worst-case bound. |
| Space and persistence | In-memory storage includes $R$, input and result text, state and peak symbolic workspace. Persisted attempts require a submission record plus line records. |
| Teacher review | If $U$ lines are pending, exactly $U$ decisions are requested. Human reading time, context switching and queue delay were not measured. |

For $r$ attempts on an unchanged question, let $B(q)$ be the cost of one reference build including replay. Ignoring optional hints and database writes, reuse costs approximately $B(q)+\sum_{j=1}^r T_{{\rm attempt},j}$. Rebuilding for every attempt would incur $r B(q)$ in construction cost under the same assumptions. The average build contribution under reuse is $B(q)/r$. Actual savings depend on cache hits, edits, stale keys and request overhead. This is an accounting model, not a measured production speedup.

## 6. Experiment and metrics

### Controlled mathematical probes

The experiment generated six tasks from each of four families. Each task received the eight trace types shown in the [project results](PROJECT_DOCUMENTATION.md). For the last three families $k$ runs from 1 through 6.

| Family | Construction | Reference result |
|---|---|---|
| One card | King, red king, king or queen, heart, face card, black card | $c/52$ for $c\in\{4,2,8,13,12,26\}$ in that order |
| Equation | $a x+3=a k+3$, $a=k+1$ | $x=k$ |
| Definite integral | $\int_0^{k+1}2kx\,dx$ | $k(k+1)^2$ |
| Initial-value problem | $y'=2kx+1$, $y(1)=2k+1$ | $y=kx^2+x+k$ |

The 192 traces share 24 problem templates and fixed transformations. Labels follow the formulas and design choices. They are not independent student observations or independent expert judgments. In the domain tests the design requires expressions to be defined on the required domain. The checker rejected six probability divisions by zero and referred six equations containing a variable denominator. It accepted six primitives and six initial-value expressions containing $0/(x-1)$.

For design label $y_j$ and observed verdict $\hat y_j$, write $D_j=\mathbf 1\{\hat y_j\ne\mathrm{Needs\ Review}\}$ and $A_j=\mathbf 1\{\hat y_j=\mathrm{Correct}\}$. Let $N=192$. All denominators below are nonzero in this experiment.

$$
\mathrm{coverage}=\frac{\sum_j D_j}{N},\qquad
\mathrm{review\ rate}=1-\mathrm{coverage}.
$$

$$
\mathrm{agreement}_{\rm all}=\frac{\sum_j\mathbf 1\{\hat y_j=y_j\}}{N},\qquad
\mathrm{agreement}_{\rm decided}=\frac{\sum_j D_j\mathbf 1\{\hat y_j=y_j\}}{\sum_jD_j}.
$$

For the invalid set $I=\{j:y_j=\mathrm{Incorrect}\}$ and valid set $C=\{j:y_j=\mathrm{Correct}\}$, we report

$$
\mathrm{invalid\ acceptance}=\frac{\sum_{j\in I} A_j}{|I|},\quad
\mathrm{valid\ acceptance}=\frac{\sum_{j\in C} A_j}{|C|},\quad
\mathrm{precision}=\frac{\sum_{j\in C} A_j}{\sum_j A_j}.
$$

The 24 unfinished traces form a separate class. Both policies marked all 24 incomplete. A review counts as unresolved in overall agreement and is excluded from decided agreement. No presumed teacher decision is substituted.

### Timing protocol

The recorded environment was Windows AMD64, Python 3.10.11 and SymPy 1.13.3. After clearing the reference builder's outer cache, the script built each task once. Internal caches could still be warm. For each trace it normalized the lines and called both policies once before timing. It then alternated the order of calls over three passes, using a monotonic high-resolution timer. The summary uses the median of three times per trace and the median and nearest-rank 95th percentile across traces. The 95th-percentile observation is at rank 183 of 192.

### Historical sensitivity analysis

Use scored student-role rows. For account $a$ and question $q$ with at least two attempts, order rows by the exported chronological attempt index. Let $Q_a$ contain the repeated questions and $\mathcal A$ the accounts remaining after applying a filter.

$$
\Delta=\frac{1}{|\mathcal A|}\sum_{a\in\mathcal A}
\frac{1}{|Q_a|}\sum_{q\in Q_a}
\left(s_{aq,\rm later}-s_{aq,\rm first}\right).
$$

By default, “later” means the last attempt. The one-retry comparison uses the second attempt. The log filter requires exact alignment at both endpoints. The test-window filter keeps a pair only when all its attempts fall outside the documented test day and the next day. The day filters compare the two endpoints. Every filter recomputes the eligible account and question sets. An account can appear in multiple views. No pairing across account codes, imputation or synthetic rebalancing was performed.

## 7. Reproduction

The [frozen results](Evidence/results.json) include all constructed inputs, outputs, labels, three raw timings per policy and SHA-256 hashes of the five [checker modules](Evidence/checker). The [historical summary](Evidence/history.json) contains aggregate counts and score changes. The original submission data are excluded.

From the `Evidence` directory, use a Python environment with SymPy 1.13.3. Figure generation used ReportLab 5.1.0, PyMuPDF 1.28.2 and Pillow 12.3.0. The renderer looks for the locally installed Times New Roman regular and bold files, `times.ttf` and `timesbd.ttf`. Set `TIMES_FONT_DIR` if these files are outside the Windows Fonts directory.

```text
python benchmark.py rerun.json
python figures.py
```

The first command creates a new result file. Compare decisions with `results.json` before comparing machine-dependent times. The second regenerates the six PDF and PNG figures from the frozen records. To recompute the historical summary with authorized local data, run `python audit_history.py PATH_TO_RESEARCH_EXPORT`. It reads `questions.csv`, `submissions.csv` and `step_logs.csv` and prints aggregates. The controlled experiment requires neither those CSVs nor a database, model endpoint or API key.
