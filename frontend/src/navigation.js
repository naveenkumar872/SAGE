import { useSearchParams } from 'react-router-dom';

export const menus = {
  student: {
    progress: ['My progress', 'Review your results and see which topics need more practice.'],
    classes: ['My classes', 'Join a class with the code from your teacher.'],
    assignments: ['My assignments', 'Check deadlines and open the questions set by your teacher.'],
  },
  teacher: {
    dashboard: ['Overview', 'Track submissions, scores and individual learning needs.'],
    classes: ['Classes', 'Set up your classes and share their join codes.'],
    assignments: ['Assignments', 'Choose a class, questions and an availability window.'],
    create: ['Add question', 'Write a problem and check its interpretation before publishing.'],
    questions: ['Manage questions', 'Review answers and inspect step-by-step performance.'],
    integrity: ['Integrity flags', 'Review flagged attempts in context.'],
    unlocks: ['Unlock requests', 'Decide who can view a worked solution.'],
  },
};

export function useDashboardView(role) {
  const [params, setParams] = useSearchParams();
  const options = menus[role];
  const requested = params.get('view');
  const tab = Object.hasOwn(options, requested) ? requested : Object.keys(options)[0];
  const [title, description] = options[tab];
  return { tab, title, description, setTab: view => setParams({ view }) };
}
