import { useEffect, useState } from 'react';
import { getClass, removeMember } from '../api';
import { useFeedback } from '../feedback';

export default function ClassMembers({ classId, className, onMemberRemoved }) {
  const { ask, notify } = useFeedback();
  const [members, setMembers] = useState(null);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  const [removingId, setRemovingId] = useState(null);

  useEffect(() => {
    let active = true;
    getClass(classId).then(data => {
      if (active) setMembers(data.members);
    }).catch(err => {
      if (active) setError(err.message);
    });
    return () => { active = false; };
  }, [classId, retry]);

  async function handleRemove(member) {
    if (!await ask(`Remove ${member.username} from ${className}?`, 'Remove')) return;
    setRemovingId(member.id);
    try {
      await removeMember(classId, member.id);
      setMembers(current => current.filter(item => item.id !== member.id));
      onMemberRemoved(classId);
      notify(`${member.username} was removed from ${className}.`);
    } catch (err) {
      notify(err.message);
    } finally {
      setRemovingId(null);
    }
  }

  return <section className="tchr-class-members" aria-label={`Students in ${className}`}>
    {error ? <div role="alert">
      <p>Could not load students: {error}</p>
      <button className="btn btn-outline btn-sm" onClick={() => { setError(''); setRetry(value => value + 1); }}>Try again</button>
    </div> : members === null ? <p role="status">Loading students...</p> :
      members.length === 0 ? <p>No students have joined this class yet.</p> :
        <ul>{members.map(member => <li key={member.id}>
          <span>{member.username}</span>
          <button className="btn btn-ghost btn-sm" disabled={removingId !== null}
            aria-label={`Remove ${member.username} from ${className}`}
            onClick={() => handleRemove(member)}>
            {removingId === member.id ? 'Removing...' : 'Remove'}
          </button>
        </li>)}</ul>}
  </section>;
}
