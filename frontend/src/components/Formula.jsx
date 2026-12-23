import { useMemo } from 'react';
import katex from 'katex';
import 'katex/dist/katex.min.css';

// Only format the display copy. The editor and validation API retain the original notation.
function presentation(text) {
  if (text.includes('\\')) return text;
  const fraction = text.match(/^(-?\d+)\s*\/\s*(\d+)$/);
  if (fraction) return '\\frac{' + fraction[1] + '}{' + fraction[2] + '}';
  const formatted = text
    .replace(/\*\*(-?\d+(?:\.\d+)?)/g, '^{$1}')
    .replace(/\*\*/g, '^')
    .replace(/\*/g, '\\cdot ')
    .replace(/\bpi\b/g, '\\pi ')
    .replace(/\b(sin|cos|tan|exp|log|ln)\b/g, '\\$1 ')
    .replace(/\bsqrt\(([^()]+)\)/g, '\\sqrt{$1}');
  const integral = formatted.match(/^integrate\((.+),\s*\(([a-z]),\s*([^,()]+),\s*([^,()]+)\)\)$/i);
  if (integral) {
    const [, body, variable, lower, upper] = integral;
    return '\\int_{' + lower + '}^{' + upper + '}' + body + '\\,d' + variable;
  }
  return formatted;
}

export default function Formula({ children, display = false }) {
  const source = String(children ?? '');
  const html = useMemo(() => {
    try {
      return katex.renderToString(presentation(source), {
        displayMode: display, throwOnError: true, strict: 'ignore', trust: false,
        maxExpand: 500, maxSize: 12,
      });
    } catch {
      return null;
    }
  }, [source, display]);
  if (!html) return <code className="formula-raw">{source}</code>;
  return <span className="formula" dangerouslySetInnerHTML={{ __html: html }}/>;
}
