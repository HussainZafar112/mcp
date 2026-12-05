import { useEffect, useState } from 'react';
import { fieldSchema, initialArguments, pretty, toolSchema } from '../lib.js';

// A form generated from the tool's inputSchema (from tools/list). Enums become
// dropdowns, patterns and ranges become input checks, and anything complex
// (such as evidence links) is edited as JSON. The server validates again.

function fieldKind(field) {
  if (field.enum) return 'enum';
  if (field.type === 'boolean') return 'boolean';
  if (field.type === 'integer' || field.type === 'number') return 'number';
  if (field.type === 'array' && fieldSchemaIsSimple(field.items)) return 'list';
  if (field.type === 'array' || field.type === 'object') return 'json';
  if ((field.maxLength ?? 0) > 200) return 'longtext';
  return 'text';
}

function fieldSchemaIsSimple(items) {
  return items && !items.$ref && (items.type === 'string' || items.type === 'integer');
}

function toDraft(kind, value) {
  if (value === undefined || value === null) return '';
  if (kind === 'list') return value.join('\n');
  if (kind === 'json') return pretty(value);
  return String(value);
}

function fromDraft(kind, field, draft) {
  if (draft === '' || draft === undefined) return undefined;
  if (kind === 'number') return Number(draft);
  if (kind === 'boolean') return draft === 'true';
  if (kind === 'list') {
    const items = draft.split(/[\n,]/).map((item) => item.trim()).filter(Boolean);
    return field.items?.type === 'integer' ? items.map(Number) : items;
  }
  if (kind === 'json') return JSON.parse(draft);
  return draft;
}

function checkField(name, field, kind, value, required) {
  if (value === undefined) return required ? 'Required.' : '';
  if (kind === 'number') {
    if (!Number.isFinite(value)) return 'Enter a number.';
    if (field.minimum != null && value < field.minimum) return `At least ${field.minimum}.`;
    if (field.maximum != null && value > field.maximum) return `At most ${field.maximum}.`;
  }
  if (typeof value === 'string') {
    if (field.minLength && value.trim().length < field.minLength) return `At least ${field.minLength} characters.`;
    if (field.maxLength && value.length > field.maxLength) return `At most ${field.maxLength} characters.`;
    if (field.pattern && !new RegExp(field.pattern).test(value)) return `Must match ${field.pattern}`;
  }
  if (Array.isArray(value)) {
    if (field.minItems != null && value.length < field.minItems) return `At least ${field.minItems} item${field.minItems === 1 ? '' : 's'}.`;
    if (field.maxItems != null && value.length > field.maxItems) return `At most ${field.maxItems} items.`;
    const pattern = field.items?.pattern;
    const bad = pattern ? value.find((item) => !new RegExp(pattern).test(item)) : undefined;
    if (bad !== undefined) return `"${bad}" must match ${pattern}`;
  }
  return '';
}

export function buildArguments(tool, drafts) {
  const schema = toolSchema(tool);
  const args = {};
  const errors = {};
  for (const [name, raw] of Object.entries(schema.properties ?? {})) {
    const field = fieldSchema(schema, raw);
    const kind = fieldKind(field);
    let value;
    try { value = fromDraft(kind, field, drafts[name]); }
    catch { errors[name] = 'Invalid JSON.'; continue; }
    const problem = checkField(name, field, kind, value, (schema.required ?? []).includes(name));
    if (problem) errors[name] = problem;
    else if (value !== undefined) args[name] = value;
  }
  return { args, errors };
}

export function draftsFor(tool, values = initialArguments(tool)) {
  const schema = toolSchema(tool);
  return Object.fromEntries(Object.entries(schema.properties ?? {}).map(([name, raw]) => {
    const kind = fieldKind(fieldSchema(schema, raw));
    return [name, toDraft(kind, values[name])];
  }));
}

export default function ToolForm({ tool, drafts, onChange, errors }) {
  const schema = toolSchema(tool);
  const required = new Set(schema.required ?? []);
  const [open, setOpen] = useState(null);
  useEffect(() => setOpen(null), [tool?.name]);
  const entries = Object.entries(schema.properties ?? {});
  if (!entries.length) return <p className="muted">This tool takes no arguments.</p>;

  return (
    <div className="tool-form">
      {entries.map(([name, raw]) => {
        const field = fieldSchema(schema, raw);
        const kind = fieldKind(field);
        const id = `arg-${name}`;
        const value = drafts[name] ?? '';
        const set = (next) => onChange({ ...drafts, [name]: next });
        const describedBy = `${id}-help`;
        return (
          <div className={`field ${errors[name] ? 'has-error' : ''} ${['json', 'list', 'longtext'].includes(kind) || (field.maxLength ?? 0) >= 100 ? 'wide' : ''}`} key={name}>
            <label htmlFor={id}>
              <span className="m">{name}</span>
              {required.has(name) ? <em>required</em> : null}
              <button type="button" className="info" aria-expanded={open === name}
                aria-label={`About ${name}`} onClick={() => setOpen(open === name ? null : name)}>?</button>
            </label>
            {kind === 'enum' ? (
              <select id={id} value={value} onChange={(event) => set(event.target.value)} aria-describedby={describedBy}>
                {!required.has(name) && <option value="">{field.default != null ? `default (${field.default})` : 'any'}</option>}
                {field.enum.map((option) => <option key={option} value={option}>{option}</option>)}
              </select>
            ) : kind === 'boolean' ? (
              <select id={id} value={value} onChange={(event) => set(event.target.value)} aria-describedby={describedBy}>
                <option value="">any</option><option value="true">true</option><option value="false">false</option>
              </select>
            ) : kind === 'longtext' ? (
              <textarea id={id} rows="4" value={value} maxLength={field.maxLength}
                onChange={(event) => set(event.target.value)} aria-describedby={describedBy} />
            ) : kind === 'json' || kind === 'list' ? (
              <textarea id={id} className="m" rows={kind === 'json' ? 7 : 3} value={value} spellCheck="false"
                onChange={(event) => set(event.target.value)} aria-describedby={describedBy}
                placeholder={kind === 'list' ? 'One value per line' : '[ ]'} />
            ) : (
              <input id={id} className={kind === 'number' ? 'm' : ''} type={kind === 'number' ? 'number' : 'text'} value={value}
                min={field.minimum} max={field.maximum} onChange={(event) => set(event.target.value)}
                aria-describedby={describedBy}
                placeholder={field.pattern?.includes('morning|evening') ? 'YYYY_MM_DD_morning|evening' : field.format === 'date-time' ? '2026-07-27T16:00:00Z' : ''} />
            )}
            <small id={describedBy} className={errors[name] ? 'error-text' : 'help'}>
              {errors[name] || (open === name ? field.description : hint(field))}
            </small>
          </div>
        );
      })}
    </div>
  );
}

function hint(field) {
  if (field.minimum != null && field.maximum != null) return `${field.minimum}–${field.maximum}`;
  if (field.pattern?.includes('morning|evening')) return 'Exact shift key';
  if (field.minItems) return `${field.minItems}–${field.maxItems ?? '…'} items`;
  return '';
}
