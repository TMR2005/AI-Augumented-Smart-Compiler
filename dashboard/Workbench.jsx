import React, { useState, useEffect, useRef } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { cpp } from "@codemirror/lang-cpp";
import { Play, ArrowRight, ZoomIn, ZoomOut } from "lucide-react";
const extensions = [cpp()];
function Tabs({ options, tab, set }) {
  return (
    <div className="tabs flex-wrap mb-5">
      {options.map((t) => (
        <button
          key={t}
          className={tab === t ? "active" : ""}
          onClick={() => set(t)}
        >
          {t}
        </button>
      ))}
    </div>
  );
}
export function Workbench({
  source,
  edit,
  name,
  rename,
  result: r,
  setResult,
  record,
  live,
  setLive,
  mode,
  setMode,
  strategy,
  setStrategy,
  busy,
  wait,
  sources,
  open,
  go,
  arms,
}) {
  const [tab, set] = useState("Results"),
    [preview, setPreview] = useState(null),
    [consent, allow] = useState(false);
  const online = !["schedule", "traditional"].includes(mode);
  useEffect(() => {
    setPreview(null);
    allow(false);
  }, [source, live, mode, strategy]);
  async function previewPrompt() {
    wait(true);
    try {
      const response = await fetch("/api/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ source, budget: live, mode, strategy }),
      });
      setPreview(await response.json());
    } catch {
      setPreview({ error: "Unable to generate preview" });
    } finally {
      wait(false);
    }
  }
  async function compile() {
    wait(true);
    set("Results");
    try {
      const response = await fetch("/api/compile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source,
          budget: live,
          mode,
          strategy,
          allowGemini: consent,
        }),
      });
      const result = await response.json();
      setResult(result);
      record((h) =>
        [
          {
            source,
            name,
            live,
            mode,
            strategy,
            result,
            time: new Date().toLocaleTimeString(),
          },
          ...h,
        ].slice(0, 20),
      );
    } catch {
      setResult({
        error: "Compilation failed. Check the local server and input size.",
      });
    } finally {
      wait(false);
      allow(false);
    }
  }
  return (
    <div className="overview">
      <section className="min-w-0">
        <h2>
          Source editor
          <select
            className="field"
            aria-label="Example program"
            disabled={busy}
            value={name}
            onChange={(e) => {
              allow(false);
              open(e.target.value);
            }}
          >
            {["untitled", ...Object.keys(sources)].map((k) => (
              <option key={k} value={k}>
                {k}.mc
              </option>
            ))}
          </select>
        </h2>
        <CodeMirror
          value={source}
          height="460px"
          extensions={extensions}
          editable={!busy}
          onChange={(v) => {
            edit(v);
            rename("untitled");
            setResult(null);
            allow(false);
          }}
        />
        <div className="flex flex-wrap items-center gap-3 mt-5">
          <select
            className="field"
            aria-label="Optimization"
            disabled={busy}
            value={mode}
            onChange={(e) => {
              setMode(e.target.value);
              setResult(null);
              allow(false);
            }}
          >
            {Object.keys(arms)
              .filter((k) => k !== "verified_only")
              .map((k) => (
                <option key={k} value={k}>
                  {arms[k]}
                </option>
              ))}
          </select>
          <select
            className="field"
            aria-label="Registers"
            disabled={busy}
            value={live}
            onChange={(e) => {
              setLive(+e.target.value);
              setResult(null);
            }}
          >
            {Array.from({ length: 16 }, (_, i) => (
              <option key={i} value={i + 1}>
                {i + 1} registers
              </option>
            ))}
          </select>
          <button
            className="primary ml-auto"
            disabled={busy || !source.trim() || (online && !consent)}
            onClick={compile}
          >
            <Play />
            {busy ? "Compiling…" : "Compile & run"}
          </button>
        </div>
        {online && (
          <div className="mt-4 border-t pt-4">
            <div className="flex flex-wrap items-center gap-3">
              <label>
                Prompt{" "}
                <select
                  className="field ml-1"
                  aria-label="Prompt strategy"
                  value={strategy}
                  disabled={busy}
                  onChange={(e) => {
                    setStrategy(e.target.value);
                    setResult(null);
                  }}
                >
                  <option value="fixed">Fixed · 8 registers</option>
                  <option value="budget-aware">Budget-aware</option>
                  <option value="adaptive">Adaptive + feedback</option>
                </select>
              </label>
              <button
                className="outlineBtn"
                disabled={busy || !source.trim()}
                onClick={previewPrompt}
              >
                Preview offline
              </button>
            </div>
            {preview &&
              (preview.error ? (
                <pre>{preview.error}</pre>
              ) : (
                <details open className="mt-3">
                  <summary className="cursor-pointer">
                    Generated prompt · local preview
                  </summary>
                  <pre className="mt-2">
                    {preview.system + "\n\n" + preview.message}
                  </pre>
                </details>
              ))}
            <label className="flex gap-2 items-center mt-4">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => allow(e.target.checked)}
              />
              Send intermediate code
              {strategy === "adaptive" ? " and measured costs" : ""} to Gemini
              for this run. API charges may apply.
            </label>
          </div>
        )}
      </section>
      <section className="min-w-0">
        <h2>
          Compiler output
          {r?.flow && (
            <button className="outlineBtn" onClick={() => go("Analysis")}>
              Analysis <ArrowRight />
            </button>
          )}
        </h2>
        {busy ? (
          <p>Running MiniC and MARS…</p>
        ) : !r ? (
          <p>
            Compile to see the execution output, optimization decisions and
            generated code.
          </p>
        ) : r.error ? (
          <pre className="text-rose-700">{r.error}</pre>
        ) : (
          <>
            <Tabs
              options={[
                "Results",
                "Original TAC",
                "Traditional TAC",
                "Selected TAC",
                "MIPS",
              ]}
              {...{ tab, set }}
            />
            {tab === "Results" ? (
              <>
                <p className="mb-4">
                  Selected <b>{r.selected}</b> · {r.compile_ms} ms · Gemini gate{" "}
                  {r.ai_gate}
                </p>
                {r.verification && (
                  <p>
                    {r.strategy} · Verification{" "}
                    {r.verified ? "passed" : "failed"} · {r.verification}
                  </p>
                )}
                <div className="overflow-auto">
                  <table>
                    <thead>
                      <tr>
                        {[
                          "Pass",
                          "Peak",
                          "Slots",
                          "Stores",
                          "Reloads",
                          "Static",
                          "Gate",
                        ].map((k) => (
                          <th key={k}>{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {r.costs.map((c) => (
                        <tr key={c.variant}>
                          {[
                            "variant",
                            "peak",
                            "slots",
                            "stores",
                            "reloads",
                            "static_mips",
                            "gate",
                          ].map((k) => (
                            <td key={k}>{c[k]}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <h2 className="mt-8">
                  MARS execution
                  <small>
                    {r.executed != null
                      ? r.executed + " instructions"
                      : "Execution failed"}
                  </small>
                </h2>
                <pre>{r.runtimeError || r.output || "No output"}</pre>
              </>
            ) : (
              <pre>
                {
                  r[
                    {
                      "Original TAC": "raw",
                      "Traditional TAC": "baseline",
                      "Selected TAC": "tac",
                      MIPS: "assembly",
                    }[tab]
                  ]
                }
              </pre>
            )}
          </>
        )}
      </section>
    </div>
  );
}
function location(v, b) {
  return v >= b ? "Spill " + (v - b) : "$" + (v < 8 ? "t" : "s") + (v % 8);
}
function graph(r, tab) {
  const interference = tab === "Interference",
    edges = [],
    lines = r.tac.split("\n");
  function node(i, text, spill = false) {
    edges.push(
      "n" +
        i +
        " [label=" +
        JSON.stringify(text) +
        (spill ? ' fillcolor="#ffe4eb"' : "") +
        "]",
    );
  }
  const edge = (i, j) =>
    edges.push("n" + i + (interference ? " -- " : " -> ") + "n" + j);
  if (interference)
    r.variables.forEach(([name, v, ...others], i) => {
      node(i, name + " · " + location(v, r.registers), v >= +r.registers);
      others.filter((j) => j > i).forEach((j) => edge(i, j));
    });
  else if (tab === "Control flow")
    r.flow.forEach(([target, next], i) => {
      node(i, i + 1 + "   " + lines[i]);
      if (target >= 0) edge(i, target);
      if (next && i + 1 < r.flow.length) edge(i, i + 1);
    });
  else {
    const stack = [];
    r.ast.forEach((line, i) => {
      const depth = line.search(/\S/) / 2;
      node(i, line.trim());
      if (depth) edge(stack[depth - 1], i);
      stack[depth] = i;
    });
  }
  return (
    (interference ? "graph" : "digraph") +
    ' G { node [shape=box style="filled,rounded" fontname="Helvetica" fontsize=12 color="#99cd99" fillcolor="#e5f7e7"]; edge [color="#89958a" arrowsize=.6]; ' +
    edges.join(";") +
    " }"
  );
}
function Diagram({ r, tab }) {
  const ref = useRef(null),
    [zoom, setZoom] = useState(1);
  useEffect(() => {
    let cancelled = false;
    const el = ref.current;
    if (tab === "Interference" && !r.variables.length) {
      el.textContent = "No variables";
      return;
    }
    const dot = graph(r, tab);
    if (dot.length > 80000 || r.flow.length > 450 || r.ast.length > 1200) {
      el.textContent = "Graph too large to display. See the analysis tables.";
      return;
    }
    import("@viz-js/viz")
      .then((m) => m.instance())
      .then((viz) => {
        if (!cancelled)
          el.replaceChildren(
            viz.renderSVGElement(dot, {
              engine: tab === "Interference" ? "neato" : "dot",
            }),
          );
      })
      .catch(() => {
        el.textContent = "Graph rendering failed";
      });
    return () => {
      cancelled = true;
    };
  }, [r, tab]);
  return (
    <>
      <div className="flex items-center gap-2 mb-3">
        <button
          className="icon"
          aria-label="Zoom out"
          onClick={() => setZoom(Math.max(0.2, zoom - 0.2))}
        >
          <ZoomOut />
        </button>
        {Math.round(100 * zoom)}%
        <button
          className="icon"
          aria-label="Zoom in"
          onClick={() => setZoom(Math.min(3, zoom + 0.2))}
        >
          <ZoomIn />
        </button>
      </div>
      <div className="overflow-auto h-[62vh] border rounded-lg">
        <div className="diagram" style={{ zoom }} ref={ref}>
          Drawing…
        </div>
      </div>
    </>
  );
}
export function Analysis({ result: r }) {
  const [tab, set] = useState("Control flow");
  return (
    <section>
      <h2>
        Program analysis{" "}
        <small>
          {r.selected} · {r.registers} registers
        </small>
      </h2>
      <Tabs
        options={[
          "Control flow",
          "Syntax tree",
          "Interference",
          "Allocation",
          "Liveness",
        ]}
        {...{ tab, set }}
      />
      {tab === "Allocation" ? (
        <table>
          <thead>
            <tr>
              <th>Variable</th>
              <th>Location</th>
              <th>Interferes with</th>
            </tr>
          </thead>
          <tbody>
            {r.variables.map(([name, v, ...others]) => (
              <tr key={name}>
                <td>{name}</td>
                <td>{location(v, r.registers)}</td>
                <td>
                  {others.map((j) => r.variables[j][0]).join(", ") || "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : tab === "Liveness" ? (
        <table>
          <thead>
            <tr>
              <th>Line</th>
              <th>Selected TAC</th>
              <th>Live in</th>
            </tr>
          </thead>
          <tbody>
            {r.flow.map(([, , ...live], i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>{r.tac.split("\n")[i]}</td>
                <td>{live.map((j) => r.variables[j][0]).join(", ") || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <Diagram key={tab} {...{ r, tab }} />
      )}
    </section>
  );
}
