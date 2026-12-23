# Research review and verified references

**Scope** · 21 December 2026 · [Project documentation](PROJECT_DOCUMENTATION.md) · [Mathematical methodology](MATHEMATICAL_METHODOLOGY.md)

This review covers the implementation description, the reported measurements, six figures and the sources used below. It also records what a future double-blind submission would need. No manuscript was prepared.

## 1. Findings and wording

| Topic | Wording supported by the evidence | Qualification |
|---|---|---|
| Reference generation | The teacher can request language-model assistance. Local routines compute the answer for supported operations and replay the worked steps. | A successful replay establishes internal consistency. Interpretation errors and shared implementation faults remain possible. |
| Step validation | The checker compares recognized claims against reference facts and accepted state. A correct answer cannot erase a recognized false line. | A single terminal claim can pass. The checker cannot establish the logical necessity of each transition. |
| Alternative approaches | The checker accepted all 24 constructed alternative methods. | The cases cover four families and selected equivalent forms. They do not establish general proof verification. |
| Invalid work | With all lines visible, the checker accepted 12 of 96 invalid traces. With only the last line visible, it accepted 72. | Of the 60 avoided acceptances, 30 were explicit rejections and 30 were referrals. |
| Teacher workload | The checker referred 54 of 192 traces, including 24 valid solutions with prose. | A referral requires a teacher decision. Total review time was not measured. |
| Unresolved mathematics | Twelve invalid calculus traces passed after a denominator restriction disappeared. | The implementation needs to preserve domain restrictions before simplification. |
| Reference availability | The bank contains 83 worked answers for 86 entries. Automatic step grading is enabled for 67. | The preparation process included human interpretation. Coverage cannot be presented as automatic solver accuracy. |
| Historical performance | Account-weighted scores changed by +13.80 points across 55 repeated account–question pairs. The matched-log subset changed by −5.56 points. | The observed changes depend on who retried and which logs survived. Learning gains remain unmeasured. |
| Latency | The median local grading time was 1.13 ms across the constructed traces using all lines. | This excludes authoring, normalization, network traffic, persistence, hints and teacher review. |

### Claims to avoid

- “Hallucination-free solution generation.” The formatting step can change the problem's meaning.
- “91.30% accurate on students.” The denominator is 138 automatically decided, constructed traces. Overall agreement was 126 of 192.
- “Students improved by 13.80%.” The calculation uses score points from selected repeated attempts. It cannot establish a change in knowledge.
- “Faster or more accurate than an LLM tutor.” The experiment changed which lines a single local checker received. No external tutor was benchmarked.
- “First system to combine AI and symbolic checking.” Prior work includes stepwise feedback, formal equivalence checks and tools for model-generated mathematics [2, 3, 7, 9].

## 2. Comparison with prior work

The supplied `SurveyPaper.docx` informed the selection of studies on tutoring, mathematical tools and learning evaluation. The sources below were checked individually for the claims used here. The original survey bibliography as a whole has not been audited.

| Research question | Relevant literature | Implication for this project |
|---|---|---|
| What is the unit of feedback? | VanLehn [1] discusses tutoring at different levels of interaction. Heeren and Jeuring [2] describe services for stepwise exercises. | Report line decisions separately from whole-attempt verdicts. An accepted answer alone cannot establish valid intermediate reasoning. |
| What does equivalence preserve? | STACK's documentation [3] addresses equivalence and domain handling. SymPy [4] supplies symbolic operations. | Compare domains and solution sets where relevant. A simplified zero residual can hide a lost restriction. |
| How should model behavior be constrained? | AutoTutor with language models [5] and the rule-integrated tutoring study [6] examine ways to structure model assistance. SymCode [7] connects language models with executable mathematical reasoning. | Document which component interprets the prompt, computes mathematics, assigns a grade and supplies hints. No cross-system performance ranking follows. |
| Is feedback educationally useful? | MathTutorBench [8] and KMP-Bench [9] evaluate teaching capabilities beyond solving a problem. | A separate evaluation should score correctness, diagnostic relevance, usefulness and answer leakage in hints. |
| Did learners acquire a skill? | Pardos and Bhandari [10] and Bastani et al. [11] investigate learning with different forms of assistance. | Use independent, unaided assessments on new problems. Repeated attempts at the same question cannot isolate learning. |

## 3. Citation verification

Bibliographic fields were checked against publisher or proceedings records and DOI metadata. Links lead to the cited work or its official documentation. DOI spaces introduced by line wrapping in the survey have been removed. The correction attached to [11] is included. External sources provide research context. The measured SAGE values come from [the controlled experiment](Evidence/results.json) and [the historical audit](Evidence/history.json).

1. K. VanLehn, [“The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems,”](https://doi.org/10.1080/00461520.2011.611369) *Educational Psychologist*, vol. 46, no. 4, pp. 197–221, 2011.
2. B. Heeren and J. Jeuring, [“Feedback services for stepwise exercises,”](https://doi.org/10.1016/j.scico.2014.02.021) *Science of Computer Programming*, vol. 88, pp. 110–129, 2014.
3. STACK Project, [“Equivalence reasoning assessment,”](https://stack-demo.maths.ed.ac.uk/demo/question/type/stack/doc/doc.php/Specialist_tools/Equivalence_reasoning/Equivalence_assessment.md) *STACK documentation*, University of Edinburgh demonstration site, accessed 21 December 2026.
4. A. Meurer et al., [“SymPy: symbolic computing in Python,”](https://doi.org/10.7717/peerj-cs.103) *PeerJ Computer Science*, vol. 3, e103, 2017.
5. S. Pal Chowdhury, V. Zouhar and M. Sachan, [“AutoTutor meets Large Language Models: A Language Model Tutor with Rich Pedagogy and Guardrails,”](https://doi.org/10.1145/3657604.3662041) in *Proceedings of the Eleventh ACM Conference on Learning @ Scale*, pp. 5–15, 2024. [Open author version](https://arxiv.org/abs/2402.09216).
6. C.-K. Looi, Z. Liu and D. Sun, [“Taming the black box: Design principles for rule-integrated LLM tutoring systems in primary school mathematical problem solving,”](https://doi.org/10.1016/j.caeai.2026.100586) *Computers and Education: Artificial Intelligence*, vol. 10, 100586, 2026.
7. S. Bagheri Nezhad, Y. Li and A. Agrawal, [“SymCode: A Neurosymbolic Approach to Mathematical Reasoning via Verifiable Code Generation,”](https://aclanthology.org/2026.findings-eacl.76/) in *Findings of the Association for Computational Linguistics: EACL 2026*, pp. 1489–1503, 2026. [DOI record](https://doi.org/10.18653/v1/2026.findings-eacl.76).
8. J. Macina, N. Daheim, I. Hakimi, M. Kapur, I. Gurevych and M. Sachan, [“MathTutorBench: A Benchmark for Measuring Open-ended Pedagogical Capabilities of LLM Tutors,”](https://aclanthology.org/2025.emnlp-main.11/) in *Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing*, pp. 204–221, 2025. [DOI record](https://doi.org/10.18653/v1/2025.emnlp-main.11).
9. W. Shi et al., [“From Solver to Tutor: Evaluating the Pedagogical Intelligence of LLMs with KMP-Bench,”](https://doi.org/10.1609/aaai.v40i39.40578) *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 40, no. 39, pp. 32965–32973, 2026.
10. Z. A. Pardos and S. Bhandari, [“ChatGPT-generated help produces learning gains equivalent to human tutor-authored help on mathematics skills,”](https://doi.org/10.1371/journal.pone.0304013) *PLOS ONE*, vol. 19, no. 5, e0304013, 2024.
11. H. Bastani, O. Bastani, A. Sungu, H. Ge, Ö. Kabakcı and R. Mariman, [“Generative AI without guardrails can harm learning: Evidence from high school mathematics,”](https://doi.org/10.1073/pnas.2422633122) *Proceedings of the National Academy of Sciences*, vol. 122, no. 26, e2422633122, 2025. See the [published correction](https://doi.org/10.1073/pnas.2518204122), vol. 122, no. 34, e2518204122, 2025.

## 4. Data quality and study design

The local export records a database snapshot taken on 21 December 2026. The project reports software tests against a live database on 7 December. The student-role subset includes 65 submissions on that day and 17 on the following day. A date flag alone cannot identify every test record. The project also documents profile replacement while retaining account identifiers. Historical work cannot reliably be assigned to the people associated with those accounts today.

No raw account rows, names, email addresses, original student expressions or database credentials are needed for these figures. The supporting experiment contains constructed mathematical traces. Historical values are aggregate summaries. Because some subgroups contain very few accounts, assess disclosure risks before public release.

### Evidence still needed for stronger conclusions

1. **Grading validity.** Sample new submissions across topics, notation, solution paths and difficulty. Have two independent mathematics reviewers label each step and the whole solution before seeing the checker output. Resolve disagreements, document exclusions and report agreement between reviewers.
2. **Generalization.** Keep related question variants in the same split. Freeze the reference and checker version before the held-out evaluation. Report coverage, invalid acceptance, valid acceptance, completion errors and referrals by topic. Include uncertainty estimates that account for repeated learners and problems.
3. **Hint quality.** Record the model and configuration with permission. Have blinded reviewers score whether a hint diagnoses the actual error, gives sound guidance and preserves the opportunity to solve.
4. **Learning.** Establish consent and appropriate institutional oversight. Separate development accounts from participants. Use comparable pretests, unseen unaided post-tests and delayed assessments. Track exposure to hints and worked answers. Define a comparison condition before collecting data.
5. **Operational cost.** Record end-to-end timing, tool failures, model calls, teacher minutes per review and queue delay. Local Python timings cannot estimate total service cost.

## 5. Figures and double-blind review

| Check | Status |
|---|---|
| Architecture, validation and assessment diagrams | Checked against the authoring and validation routes. Optional model calls and teacher review are distinguished. |
| Experimental graphs | Constructed trace results, historical score sensitivity and local runtime have separate captions and evidence sources. |
| Typography and monochrome output | All six vector PDFs embed Times New Roman. All six PNGs use black and white pixels at 600 dpi. Hatching, outlines and numeric labels distinguish groups. |
| Identifying details in figures | No author names, affiliations, student identifiers, institutional logos or personal file paths appear in the figures. The PDF author fields are empty. |
| Research materials | These are working documents. The project name, repository structure and source files may identify a development team. Review and anonymize those details before distributing any supplementary files for double-blind review. |
| Manuscript anonymity | Pending a manuscript. Inspect text, self-citations, acknowledgments, funding information, links, file names and PDF metadata together. |
| Page count | The requested target is 6–8 pages. There is no manuscript to paginate. Confirm how the selected venue counts references and appendices before checking a final PDF. |

The supplied [IEEE Signal Processing Society template](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj) describes a 10-point US-letter layout with line numbers in double-anonymous review mode. Earlier project notes mention A4. A future submission should follow the selected venue's current instructions. The page target comes from the project brief. This review does not certify conference compliance.
