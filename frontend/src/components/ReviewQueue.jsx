import { useEffect, useState } from 'react';
import { getReviews, resolveReview } from '../api';
import ProblemStatement from './ProblemStatement';

export default function ReviewQueue({ onGraded }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    let active = true;
    getReviews().then(rows => { if (active) setItems(rows); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);

  async function gradeAttempt(event, item) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const decisions = {};
    for (const row of item.steps) {
      if (row.valid == null) decisions[row.step] = form.get(String(row.step)) === 'valid';
    }
    setSaving(true);
    setError('');
    try {
      await resolveReview(item.id, { decisions, complete: form.get('complete') === 'yes' });
      setItems(current => current.filter(row => row.id !== item.id));
      onGraded();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (!items.length && !error) return null;
  return (
    <section className="solve-panel review-queue">
      <div className="solve-panel-header">
        <h2 className="solve-panel-title">Your questions awaiting review</h2>
        <span className="badge badge-yellow">{items.length} pending</span>
      </div>
      {error && <p role="alert">{error}</p>}
      {items.map(item => <details key={item.id}>
        <summary>{item.student} · {item.question} · Attempt #{item.id}</summary>
        <ProblemStatement value={item.problem}/>
        {item.answer && <div>Reference answer <ProblemStatement value={item.answer}/></div>}
        <form onSubmit={e => gradeAttempt(e, item)}>
          {item.steps.map(row => <div key={row.step} className="review-line">
            <div>
              <small>Step {row.step}</small>
              <ProblemStatement value={row.expression}/>
              {row.valid === false && <p>{row.error}</p>}
            </div>
            {row.valid == null ? (
              <select required defaultValue="" name={String(row.step)} aria-label={'Grade step ' + row.step}>
                <option disabled value="">Review step</option>
                <option value="valid">Correct</option>
                <option value="invalid">Incorrect</option>
              </select>
            ) : <span className={row.valid ? 'badge badge-green' : 'badge badge-red'}>{row.valid ? 'Correct' : 'Incorrect'}</span>}
          </div>)}
          <div className="review-line">
            <label>Did the student reach the requested result?{' '}
              <select required defaultValue="" name="complete">
                <option disabled value="">Choose</option>
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </label>
            <button className="btn btn-primary btn-sm" type="submit" disabled={saving}>Save grade</button>
          </div>
        </form>
      </details>)}
    </section>
  );
}
