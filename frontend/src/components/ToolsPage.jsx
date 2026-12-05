import { isReadOnly, toolGuide, toolSchema, toolTitle, TOOL_GROUPS } from '../lib.js';

// The tools exactly as the MCP server lists them (tools/list), grouped and
// explained in plain words. The text the AI model reads is one click away.
export default function ToolsPage({ tools, writesDisabled, onTry }) {
  const groups = [...TOOL_GROUPS, 'Other']
    .map((group) => [group, tools.filter((tool) => toolGuide(tool).group === group)])
    .filter(([, items]) => items.length);
  const writes = tools.filter((tool) => !isReadOnly(tool)).length;

  return (
    <div className="tools-page">
      <div className="page-head">
        <h1 className="c">Tools</h1>
        <p className="muted">The {tools.length} tools the MCP server offers, as it lists them over the protocol.
          The AI can use the {tools.length - writes} that only read data. The {writes} that change data are used
          from Call a tool, and each change waits for your approval{writesDisabled ? ' (changes are turned off on this demo)' : ''}.</p>
      </div>
      {!tools.length && <p className="muted pad">Waiting for the MCP server…</p>}
      {groups.map(([group, items]) => (
        <section key={group} className="tool-group">
          <h2 className="lbl">{group}</h2>
          <ul>
            {items.map((tool) => {
              const write = !isReadOnly(tool);
              const inputs = Object.keys(toolSchema(tool).properties ?? {});
              return (
                <li key={tool.name} className="tool-row">
                  <div className="tool-name">
                    <span className="c strong">{toolTitle(tool)}</span>
                    <span className="m muted small">{tool.name}</span>
                  </div>
                  <div className="tool-plain">
                    <p>{toolGuide(tool).plain}</p>
                    <details>
                      <summary className="m small">What the AI model reads</summary>
                      <p className="muted small">{tool.description}</p>
                      <p className="m small muted">Inputs: {inputs.length ? inputs.join(', ') : 'none'}</p>
                    </details>
                  </div>
                  <div className="tool-kind">
                    <span className={`kind ${write ? 'write' : ''}`}>{write ? 'Changes data · needs approval' : 'Reads data'}</span>
                    <button type="button" className="ghost m" disabled={write && writesDisabled} onClick={() => onTry(tool.name)}>Try it →</button>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}
