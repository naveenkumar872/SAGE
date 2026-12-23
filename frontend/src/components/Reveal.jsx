import { useEffect, useRef, useState } from 'react';
import { usePrefersReducedMotion } from '../hooks/usePrefersReducedMotion';

function supportsIntersectionObserver() {
  return typeof window !== 'undefined' && typeof window.IntersectionObserver !== 'undefined';
}

/**
 * Fades a section upward into view the first time it scrolls into the
 * viewport, then leaves it alone — it never re-triggers on later scrolls.
 * Renders as `as` (default `div`) so it can stand in for a `section`,
 * `footer`, etc. without adding an extra wrapper element.
 */
export default function Reveal({ as, className = '', children, ...rest }) {
  const Tag = as || 'div';
  const ref = useRef(null);
  const reduceMotion = usePrefersReducedMotion();
  const [visible, setVisible] = useState(() => reduceMotion || !supportsIntersectionObserver());

  useEffect(() => {
    if (visible) return;
    const node = ref.current;
    if (!node) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setVisible(true);
          observer.unobserve(node);
        }
      }
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [visible]);

  const classes = `reveal${visible ? ' is-visible' : ''}${className ? ' ' + className : ''}`;
  return (
    <Tag ref={ref} className={classes} {...rest}>
      {children}
    </Tag>
  );
}
