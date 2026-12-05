import { inlineMarkdown } from '../lib.js';

// Renders the small part of Markdown that model answers use: paragraphs,
// headings, bullet and numbered lists, tables, **bold** and `code`. Text is
// never inserted as HTML.

function Inline({ text }) {
  return <>{inlineMarkdown(text).map((part) => part.kind === 'b' ? <b key={part.key}>{part.text}</b>
    : part.kind === 'code' ? <code key={part.key} className="m">{part.text}</code> : part.text)}</>;
}

const cells = (line) => line.trim().replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim());
const isRule = (line) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(line);

function blocks(text) {
  const lines = String(text ?? '').replace(/\r/g, '').split('\n');
  const out = [];
  let index = 0;
  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) { index += 1; continue; }
    if (line.trim().startsWith('|') && isRule(lines[index + 1] ?? '')) {
      const head = cells(line);
      const rows = [];
      index += 2;
      while (index < lines.length && lines[index].trim().startsWith('|')) { rows.push(cells(lines[index])); index += 1; }
      out.push({ type: 'table', head, rows });
      continue;
    }
    const heading = line.match(/^#{1,6}\s+(.*)/);
    if (heading) { out.push({ type: 'heading', text: heading[1] }); index += 1; continue; }
    if (/^\s*([-*]|\d+[.)])\s+/.test(line)) {
      const ordered = /^\s*\d+[.)]/.test(line);
      const items = [];
      while (index < lines.length && /^\s*([-*]|\d+[.)])\s+/.test(lines[index])) {
        items.push(lines[index].replace(/^\s*([-*]|\d+[.)])\s+/, '')); index += 1;
      }
      out.push({ type: ordered ? 'ol' : 'ul', items });
      continue;
    }
    const paragraph = [];
    while (index < lines.length && lines[index].trim() && !lines[index].trim().startsWith('|')
      && !/^#{1,6}\s/.test(lines[index]) && !/^\s*([-*]|\d+[.)])\s+/.test(lines[index])) {
      paragraph.push(lines[index]); index += 1;
    }
    if (paragraph.length) out.push({ type: 'p', text: paragraph.join('\n') });
    else { out.push({ type: 'p', text: line }); index += 1; }
  }
  return out;
}

export default function Answer({ text, className = '' }) {
  return (
    <div className={`answer-text ${className}`}>
      {blocks(text).map((block, key) => {
        if (block.type === 'heading') return <h3 key={key} className="answer-h">{<Inline text={block.text} />}</h3>;
        if (block.type === 'ul') return <ul key={key}>{block.items.map((item, i) => <li key={i}><Inline text={item} /></li>)}</ul>;
        if (block.type === 'ol') return <ol key={key}>{block.items.map((item, i) => <li key={i}><Inline text={item} /></li>)}</ol>;
        if (block.type === 'table') {
          return (
            <div key={key} className="answer-table-box">
              <table className="answer-table">
                <thead><tr>{block.head.map((cell, i) => <th key={i}><Inline text={cell} /></th>)}</tr></thead>
                <tbody>{block.rows.map((row, r) => <tr key={r}>{row.map((cell, i) => <td key={i}><Inline text={cell} /></td>)}</tr>)}</tbody>
              </table>
            </div>
          );
        }
        return <p key={key}><Inline text={block.text} /></p>;
      })}
    </div>
  );
}
