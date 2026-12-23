import ProblemStatement from './ProblemStatement';

export default function ReferencePreview({ reference }) {
  if (reference.status !== 'verified') {
    return (
      <section className="reference-preview" aria-label="Teacher solution">
        <strong>Teacher review required</strong>
        <p>Automatic checking is unavailable for this question. Add the solution students can see after an attempt. You’ll grade their work in your dashboard.</p>
        <div className="form-group">
          <label htmlFor="worked-solution">Worked solution, one step per line</label>
          <textarea id="worked-solution" name="teacherSteps" required rows={4} />
        </div>
        <div className="form-group">
          <label htmlFor="teacher-answer">Final answer</label>
          <input id="teacher-answer" name="teacherAnswer" required maxLength={500} />
        </div>
        <label><input type="checkbox" name="confirmManual" required /> I checked the steps and final answer.</label>
      </section>
    );
  }
  return (
    <section className="reference-preview" aria-label="Solution preview">
      <strong>Solution preview</strong>
      <p>Check that the assumptions and steps match your question before saving.</p>
      {reference.facts.experiment && <p>{reference.facts.experiment} · {reference.facts.event}</p>}
      <ol>
        {reference.solution_steps.map(row => <li key={row.step}>
          <span>{row.title}</span>
          <ProblemStatement value={row.detail}/>
        </li>)}
      </ol>
      <strong>Final answer</strong>
      <ProblemStatement value={reference.correct_answer}/>
      <p>{reference.rules.join(' · ')}</p>
    </section>
  );
}
