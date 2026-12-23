import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { menus, useDashboardView } from '../navigation';
import { Brand, Dialog, Icon } from './Interface';

import { Feedback } from '../feedback';

function SideNav({ entries, active, compact, onNavigate, onHelp }) {
  const activeIndex = entries.findIndex(entry => entry.key === active);

  return (
    <nav aria-label="Main navigation" className="side-nav">
      {activeIndex >= 0 && (
        <span aria-hidden="true" className="nav-indicator" style={{ '--active-index': activeIndex }}/>
      )}
      {entries.map(entry => entry.section
        ? <span className="nav-section" key={entry.key}><span>{entry.section}</span></span>
        : <Link key={entry.key} to={entry.to} onClick={onNavigate} aria-label={entry.name}
            title={compact ? entry.name : undefined} aria-current={active === entry.key ? 'page' : undefined}>
            <Icon name={entry.key}/><span>{entry.name}</span>
          </Link>)}
      <button className="help-link" aria-label="Quick guide" title={compact ? 'Quick guide' : undefined} onClick={onHelp}>
        <Icon name="help"/><span>Quick guide</span>
      </button>
    </nav>
  );
}

export default function AppShell({ user, onLogout, children }) {
  const { pathname, search } = useLocation();
  const [compact, setCompact] = useState(false);
  const [panel, setPanel] = useState('');
  const [notice, setNotice] = useState('');
  const [confirmation, setConfirmation] = useState(null);
  const teacher = user?.role === 'teacher';
  const role = teacher ? 'teacher' : 'student';
  const base = teacher ? '/teacher' : '/progress';
  const { tab, title } = useDashboardView(role);
  const screen = pathname.split('/')[1];
  const publicPage = !user || !screen || ['login','signup'].includes(screen);
  const close = () => setPanel('');
  const entries = useMemo(() => [
    { key: 'workspace-label', section: 'Workspace' },
    { key: 'bank', name: 'Question bank', to: '/questions' },
    { key: 'learning-label', section: teacher ? 'Teaching' : 'Learning' },
    ...Object.entries(menus[role]).map(([key, [name]], i) => ({ key, name, to: i ? base + '?view=' + key : base })),
  ], [teacher, role, base]);
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [pathname, search]);
  useEffect(() => {
    if (panel !== 'menu') return;
    const mobile = window.matchMedia('(max-width: 1000px)');
    const closeOnDesktop = event => {
      if (!event.matches) setPanel('');
    };
    mobile.addEventListener('change', closeOnDesktop);
    return () => mobile.removeEventListener('change', closeOnDesktop);
  }, [panel]);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(''), 5500);
    return () => clearTimeout(timer);
  }, [notice]);

  if (publicPage) return <>
    {!screen && <nav className="public-nav"><div className="container public-nav-inner">
      <Brand/>
      <div className="site-links"><a href="#walkthrough">How it works</a><a href="#features">For students</a><a href="#teachers">For teachers</a></div>
      <div className="navbar-actions">
        {user ? <><Link className="btn btn-primary btn-sm" to={base}>{teacher ? 'Dashboard' : 'My progress'}</Link>
          <button className="btn btn-ghost btn-sm" onClick={onLogout}>Sign out</button></> :
          <><Link to="/login" className="btn btn-ghost btn-sm">Sign in</Link>
            <Link to="/signup" className="btn btn-primary btn-sm">Get started</Link></>}
      </div>
    </div></nav>}
    {children}
  </>;

  const active = pathname === base ? tab : screen === 'submission-report' ? 'progress' : 'bank';
  const crumb = {questions:'Question bank', solve:'Solver', solution:'Worked solution', 'submission-report':'Submission report'}[screen] || title;
  const openHelp = () => setPanel('help');
  const ask = (message, action = 'Delete') => new Promise(resolve => setConfirmation({message, action, resolve}));
  const finish = confirmed => { confirmation.resolve(confirmed); setConfirmation(null); };
  return <Feedback.Provider value={{ask, notify:setNotice}}>
    <div className={compact ? "app-shell compact" : "app-shell"}>
      <aside id="workspace-sidebar" className="rail">
        <Brand/>
        <SideNav entries={entries} active={active} compact={compact} onNavigate={close} onHelp={openHelp}/>
      </aside>
      <button className="rail-toggle" aria-expanded={!compact} aria-controls="workspace-sidebar"
        title={compact ? "Expand sidebar" : "Collapse sidebar"}
        aria-label={compact ? "Expand sidebar" : "Collapse sidebar"} onClick={() => setCompact(value => !value)}>
        <Icon name="arrow" size={16}/>
      </button>
      <div className="content-area">
        <header className="app-bar">
          <button aria-label="Open navigation" aria-haspopup="dialog" aria-expanded={panel === 'menu'}
            className="icon-btn mobile-menu" onClick={() => setPanel('menu')}><Icon name="menu"/></button>
          <nav aria-label="Breadcrumb" className="crumbs">
            <Link to={active === 'bank' ? '/questions' : base}>{active === 'bank' ? 'Workspace' : teacher ? 'Teaching' : 'Learning'}</Link>
            <span aria-hidden="true">/</span><strong>{crumb}</strong>
          </nav>
          <Link className="bar-action" onClick={() => { if (!teacher && screen === "questions") document.getElementById("question-search")?.focus(); }} to={teacher ? '/teacher?view=create' : '/questions#search'} aria-label={teacher ? 'Add question' : 'Find questions'}>
            <Icon name={teacher ? 'create' : 'search'}/><span>{teacher ? 'Add question' : 'Find questions'}</span>
          </Link>
          <button className="account" onClick={() => setPanel('account')} aria-label="Profile and sign out">
            <b>{user.username.slice(0,2).toUpperCase()}</b>
            <span>{user.username}<small>{role}</small></span><Icon name="down" size={15}/>
          </button>
        </header>
        {children}
      </div>
    </div>
    <Dialog drawer open={panel === 'menu'} title="SAGE" onClose={close}>
      <SideNav entries={entries} active={active} compact={false} onNavigate={close} onHelp={openHelp}/>
    </Dialog>
    {panel === 'account' && <Dialog title="My account" onClose={close}>
      <p><strong>{user.username}</strong> · {teacher ? 'Teacher' : 'Student'}</p>
      {user.email && <p>{user.email}</p>}
      <div className="dialog-actions">
        <Link className="btn btn-outline" to={base} onClick={close}>{teacher ? 'Overview' : 'My progress'}</Link>
        <button className="btn btn-primary" onClick={onLogout}><Icon name="exit"/>Sign out</button>
      </div>
    </Dialog>}
    {panel === 'help' && <Dialog title={teacher ? 'Teaching guide' : 'Practice guide'} onClose={close}>
      {teacher ? <ol><li>Create a class and share its join code.</li><li>Build a question or pick existing problems in Assignments.</li><li>Check the overview for scores and expand a student row for feedback.</li></ol>
        : <ol><li>Choose a question or open one from My assignments.</li><li>Use the symbol keyboard and press Enter after each step. Drag the handles to reorder steps.</li><li>Submit your work and open the report to review each step.</li></ol>}
      <Link className="btn btn-primary" onClick={close} to={teacher ? '/teacher?view=classes' : '/questions'}>{teacher ? 'Manage classes' : 'Explore questions'}</Link>
    </Dialog>}
    {confirmation && <Dialog title={confirmation.action + '?'} onClose={() => finish(false)}>
      <p>{confirmation.message}</p>
      <div className="dialog-actions"><button className="btn btn-outline" onClick={() => finish(false)}>Cancel</button>
        <button className="btn btn-danger" onClick={() => finish(true)}>{confirmation.action}</button></div>
    </Dialog>}
    {notice && <div role="alert" className="notice">{notice}<button aria-label="Dismiss" className="icon-btn" onClick={() => setNotice('')}><Icon name="close"/></button></div>}
  </Feedback.Provider>;
}
