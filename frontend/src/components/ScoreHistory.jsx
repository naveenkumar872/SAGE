import { useState } from 'react';
import { Link } from 'react-router-dom';

export default function ScoreHistory({ attempts, teacher = false }) {
  const [selected, setSelected] = useState(null);
  const history = (attempts || []).filter(a => a.score != null).slice(0, 10).reverse();
  if (!history.length) return null;
  const current = history.find(a => a.id === selected) ?? history.at(-1);
  const label = a => (teacher ? a.student + ' · ' + a.question : a.question_title);
  return (
    <section className="history" aria-label="Recent scores">
      <div className="history-plot">
        <header><h2>Score history</h2><span>Last {history.length} {history.length === 1 ? 'submission' : 'submissions'}</span></header>
        <div className="bars">
          {history.map((a,i) => (
            <button key={a.id} aria-pressed={a.id === current.id}
              title={label(a) + ' · ' + Math.round(a.score) + '%'}
              aria-label={'Submission ' + (i + 1) + ', ' + label(a) + ', ' + Math.round(a.score) + '%'}
              onClick={() => setSelected(a.id)}>
              <span style={{height: Math.min(100,Math.max(a.score,0)) + '%'}}/>
              <small>{i + 1}</small>
            </button>
          ))}
        </div>
      </div>
      <div className="history-detail" aria-live="polite">
        <strong>{Math.round(current.score)}%</strong>
        <p>{label(current)}</p>
        {current.submitted_at && <time>{new Date(current.submitted_at).toLocaleString('en-GB',{dateStyle:'medium', timeStyle:'short'})}</time>}
        {!teacher && <Link to={'/submission-report/' + current.id}>Open report →</Link>}
      </div>
    </section>
  );
}
