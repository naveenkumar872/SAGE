import Formula from './Formula';

export default function ProblemStatement({ value }) {
  const text = String(value ?? '').trim();
  if (!text) return null;

  // Explicit delimiters allow inline math inside a sentence.
  const parts = text.split(/(\$\$[\s\S]+?\$\$|\\\(.+?\\\)|\\\[[\s\S]+?\\\]|\$[^$\n]+\$)/);
  const words = text.replace(/\\[a-zA-Z]+|\b(?:sin|cos|tan|log|exp|sqrt|integrate|diff)\b/g, '')
    .match(/\p{L}{3,}/gu) ?? [];
  const isFormula = /^(integrate|diff|sqrt|Matrix)\(/.test(text) || /^\\(?:text|begin|mathrm)\{/.test(text)
    || (words.length < 2 && !/^(find|solve|given|evaluate|calculate|prove|show|let)\b/i.test(text));

  return (
    <div className="solve-problem-expr">
      {parts.length > 1
        ? parts.map((part, index) => {
            if (index % 2 === 0) return part;
            const width = /^\$[^$]/.test(part) ? 1 : 2;
            return <Formula key={index} display={part.startsWith("$$") || part.startsWith("\\[")}>{part.slice(width, -width)}</Formula>;
          })
        : isFormula ? <Formula display>{text}</Formula> : text}
    </div>
  );
}
