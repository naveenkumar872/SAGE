import { createContext, useContext } from 'react';

export const Feedback = createContext(null);
export function useFeedback() {
  return useContext(Feedback);
}
