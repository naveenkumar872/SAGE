import { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';

const paths = {
  user: 'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21a8 7 0 0 1 16 0',
  mail: 'M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM3 7l9 6 9-6',
  lock: 'M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2ZM7.5 10V7a4.5 4.5 0 0 1 9 0v3M12 15v2',
  eye: 'M2 12Q12-3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  eyeOff: 'M3 3l18 18M9.5 5.1Q16 3 22 12q-1 2-3 4M6 6.5Q3 9 2 12q6 10 15 6M10 10a3 3 0 0 0 4 4',
  bank: 'M4 5c3-1 6-1 8 1 2-2 5-2 8-1v15c-3-1-6-1-8 1-2-2-5-2-8-1zM12 6v15',
  progress: 'M3 3v18h18M7 16v-4m5 4V6m5 10V9',
  classes: 'M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 21v-1a7 6 0 0 1 14 0v1M17 4a4 4 0 0 1 0 8m1 3q4 1 4 6',
  assignments: 'M9 5H5v16h14V5h-4M9 3h6v4H9zM8 14l3 3 5-6',
  create: 'M12 5v14M5 12h14',
  questions: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z',
  dashboard: 'M4 4h16v16H4zM10 4v16M10 11h10',
  integrity: 'M12 2l9 4v6q-1 7-9 10-8-3-9-10V6zM12 8v4m0 4v.1',
  unlocks: 'M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0M12 15v2',
  exit: 'M10 3H4v18h6m5-15 6 6-6 6m-6-6h12',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3l-1 1v1m0 3v.1',
  mic: 'M9 5a3 3 0 1 1 6 0v6a3 3 0 1 1-6 0zM5 10v1a7 7 0 0 0 14 0v-1M12 18v4M9 22h6',
  stop: 'M5 5h14v14H5z',
  menu: 'M3 5h18M3 12h18M3 19h18',
  list: 'M4 5h.5M4 12h.5M4 19h.5M9 5h12M9 12h12M9 19h12',
  close: 'M6 6l12 12M6 18 18 6',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
  tick: 'M4 12l5 5L20 6',
  target: 'M21 12a9 9 0 1 1-9-9M16 12a4 4 0 1 1-4-4m0 4L22 2m-1 4h-3V3',
  down: 'M6 9l6 6 6-6',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  clock: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
  save: 'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
};
export function Icon({ name, size = 18 }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8"><path d={paths[name]} /></svg>;
}

export function Brand() {
  return <Link className="brand" to="/" aria-label="SAGE home">
    <svg width="35" height="35" viewBox="0 0 36 36" aria-hidden="true">
      <rect width="36" height="36" rx="10" fill="currentColor"/>
      <path d="M26 9H10l9 9-9 9h16" stroke="white" strokeWidth="3" fill="none" strokeLinejoin="round"/>
      <circle cx="25" cy="18" r="2" fill="white"/>
    </svg><span>SAGE</span>
  </Link>;
}

export function PageTitle({ section, title, children, description }) {
  return <header className="page-title">
    <div>
      <span className="section-label">{section}</span>
      <h1>{title}</h1>
      {description && <p>{description}</p>}
    </div>
    {children && <div className="title-actions">{children}</div>}
  </header>;
}

export function Metrics({ items }) {
  return <dl className="metrics">{items.map(([icon, label, value]) =>
    <div key={label}>
      <dt><Icon name={icon}/>{label}</dt>
      <dd>{value ?? '—'}</dd>
    </div>
  )}</dl>;
}

export function PageLoading() {
  return <div role="status" className="page"><div className="container loading-frame">
    <span>Loading…</span>
    <div className="skel"/><div className="skel"/><div className="skel"/>
  </div></div>;
}

export function Dialog({ title, children, onClose, drawer = false, open = true }) {
  const ref = useRef(null);
  useEffect(() => {
    if (!open) return;
    const node = ref.current;
    node.showModal();
    return () => node.close();
  }, [open]);
  return <dialog className={drawer ? 'drawer' : 'app-dialog'} ref={ref} aria-label={title}
    onCancel={onClose} onClick={e => { if (e.target === ref.current) onClose(); }}>
    <div>
      <header><h2>{title}</h2><button className="icon-btn" aria-label="Close" onClick={onClose}><Icon name="close"/></button></header>
      {children}
    </div>
  </dialog>;
}
