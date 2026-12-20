import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Database,
  Cpu,
  Settings,
  Plus,
  EllipsisVertical,
  Search,
  Download,
  X,
  Box,
  Hexagon,
  Orbit,
  Triangle,
  Layers,
  Command,
  Flower,
  Scan,
  Grid2x2,
  Workflow,
  ChartNoAxesCombined,
  Braces,
  ArrowUpDown,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import { Charts, Strip, names, traffic, total, num } from "./Charts";
import { PromptResults } from "./Prompts";
import { Workbench, Analysis } from "./Workbench";

const icons = [
  Box,
  Hexagon,
  Orbit,
  Triangle,
  Layers,
  Command,
  Flower,
  Scan,
  Grid2x2,
  Workflow,
  ChartNoAxesCombined,
  Braces,
];
const arms = {
  traditional: "Traditional",
  schedule: "Scheduler",
  verified_only: "Verified only",
  ai: "Gemini",
  compare: "Compare",
  hybrid: "Hybrid",
};
function exportCSV(rows) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [
        [Object.keys(rows[0]), ...rows.map((r) => Object.values(r))]
          .map((row) =>
            row
              .map((v) => JSON.stringify(String(v)).replaceAll('\\"', '""'))
              .join(","),
          )
          .join("\n"),
      ],
      { type: "text/csv" },
    ),
  );
  a.download = "minic-results.csv";
  a.click();
  URL.revokeObjectURL(a.href);
}
function Comparison({ data, aggregate = false }) {
  const metric = (a, k) => num(total(a, k) / a.length);
  return (
    <div className="overflow-auto">
      <table>
        <thead>
          <tr>
            {[
              "Mode",
              "Peak",
              "Slots",
              "Stores",
              "Reloads",
              "Static",
              "Executed",
              "Output matches",
            ].map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(arms).map(([key, label]) => {
            const a = data.filter((r) => r.arm === key),
              base = data.filter((r) => r.arm === "traditional");
            return (
              <tr key={key}>
                <td>
                  <b>{label}</b>
                </td>
                {[
                  "peak",
                  "slots",
                  "stores",
                  "reloads",
                  "static_mips",
                  "executed_mips",
                ].map((k) => (
                  <td key={k}>{metric(a, k)}</td>
                ))}
                <td>
                  {a.filter((r, i) => r.output === base[i].output).length} /{" "}
                  {a.length}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="my-4 text-neutral-500">
        {aggregate ? "Mean per trial. " : ""}Output matches compare recorded
        results with traditional compilation on the same inputs.
      </p>
    </div>
  );
}
function Runs({ rows, data, show, open }) {
  const [filter, setFilter] = useState("All"),
    [query, setQuery] = useState(""),
    [page, setPage] = useState(0),
    [size, setSize] = useState(10),
    [sort, setSort] = useState(["repeat", 1]),
    [checked, check] = useState([]);
  const input = useRef(null);
  useEffect(() => {
    function find(e) {
      if ((e.metaKey || e.ctrlKey) && e.key === "f") {
        e.preventDefault();
        input.current.focus();
      }
    }
    window.addEventListener("keydown", find);
    return () => window.removeEventListener("keydown", find);
  }, []);
  const group = (r) =>
    ["combined", "gemini"].includes(r.selected) ? "Gemini" : names[r.selected];
  const groups = ["Scheduler", "Gemini", "Traditional"];
  const counts = groups.map((g) => rows.filter((r) => group(r) === g).length);
  const filtered = rows
    .filter(
      (r) =>
        (filter === "All" || filter === group(r)) &&
        [r.program, r.selected]
          .join(" ")
          .toLowerCase()
          .includes(query.toLowerCase()),
    )
    .sort(
      (a, b) =>
        sort[1] *
        (["program", "selected"].includes(sort[0])
          ? a[sort[0]].localeCompare(b[sort[0]])
          : a[sort[0]] - b[sort[0]]),
    );
  const visible = filtered.slice(page * size, (page + 1) * size),
    pages = Math.ceil(filtered.length / size);
  const programs = [...new Set(rows.map((r) => r.program))];
  function details(r) {
    const trial = data.filter(
      (t) => t.program === r.program && t.repeat === r.repeat,
    );
    show({
      title: r.program + ".mc · Trial " + r.repeat,
      content: (
        <>
          <p>
            Hybrid selected <b>{names[r.selected]}</b> with {r.registers}{" "}
            registers. Gate decision — {r.gate}.
          </p>
          <p className="my-3">
            Gemini verification {r.verified === "True" ? "passed" : "failed"} —{" "}
            {r.verification}
          </p>
          <Comparison data={trial} />
          <p className="break-words">Program output · {r.output}</p>
          <button className="primary mt-5" onClick={() => open(r.program)}>
            Open in compiler <ChevronRight />
          </button>
        </>
      ),
    });
  }
  return (
    <section className="runs min-w-0">
      <h2>
        Benchmark runs
        <button
          className="icon"
          title="Export filtered runs"
          disabled={!filtered.length && !checked.length}
          onClick={() => exportCSV(checked.length ? checked : filtered)}
        >
          <Download />
        </button>
      </h2>
      <div className="stats">
        {groups.map((g, i) => (
          <div key={g} title={i === 1 ? "Includes combined rewrites" : g}>
            <small>{g}</small>
            <div className="value">{counts[i]}</div>
          </div>
        ))}
      </div>
      <div className="flex mt-6 mb-2">
        {counts.map((n, i) =>
          n > 0 ? (
            <span
              key={i}
              className="text-neutral-600 text-xs"
              style={{ flex: n }}
            >
              {num((100 * n) / rows.length)}%
            </span>
          ) : null,
        )}
      </div>
      <Strip counts={counts} />
      <div className="flex flex-wrap items-center justify-between gap-2 mt-7 mb-3">
        <div className="tabs">
          {["All", ...groups].map((g) => (
            <button
              className={filter === g ? "active" : ""}
              key={g}
              onClick={() => {
                setFilter(g);
                setPage(0);
              }}
            >
              {g}
            </button>
          ))}
        </div>
        <label className="search">
          <Search />
          <input
            type="search"
            placeholder="Search"
            ref={input}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
          />
          <span>⌘ F</span>
        </label>
      </div>
      {checked.length > 0 && (
        <div className="flex justify-between mb-2">
          <button onClick={() => check([])}>Clear selection</button>
          <button onClick={() => exportCSV(checked)}>
            Export {checked.length} runs <Download />
          </button>
        </div>
      )}
      <div className="overflow-auto">
        <table>
          <thead>
            <tr>
              <th>
                <input
                  type="checkbox"
                  aria-label="Select page"
                  checked={
                    !!visible.length &&
                    visible.every((r) => checked.includes(r))
                  }
                  onChange={(e) =>
                    check(
                      e.target.checked
                        ? [...new Set([...checked, ...visible])]
                        : checked.filter((r) => !visible.includes(r)),
                    )
                  }
                />
              </th>
              {Object.entries({
                program: "Program",
                repeat: "Trial",
                selected: "Selected",
                traffic: "Spills",
                executed_mips: "Executed",
              }).map(([k, label]) => (
                <th key={k}>
                  <button
                    title={
                      k === "traffic" ? "Stores + reloads" : "Sort by " + label
                    }
                    onClick={() => {
                      setPage(0);
                      setSort([k, sort[0] === k ? -sort[1] : 1]);
                    }}
                  >
                    {label}
                    {sort[0] === k && <ArrowUpDown size={12} />}
                  </button>
                </th>
              ))}
              <th />
            </tr>
          </thead>
          <tbody>
            {visible.map((r) => {
              const j = programs.indexOf(r.program),
                Icon = icons[j % icons.length];
              return (
                <tr key={r.program + r.repeat} onClick={() => details(r)}>
                  <td onClick={(e) => e.stopPropagation()}>
                    <input
                      type="checkbox"
                      aria-label={"Select " + r.program + " trial " + r.repeat}
                      checked={checked.includes(r)}
                      onChange={(e) =>
                        check(
                          e.target.checked
                            ? [...checked, r]
                            : checked.filter((v) => v !== r),
                        )
                      }
                    />
                  </td>
                  <td>
                    <button>
                      <span className={"badge b" + (j % 7)}>
                        <Icon size={15} strokeWidth={2.5} />
                      </span>
                      {r.program}.mc
                    </button>
                  </td>
                  <td>#{r.repeat}</td>
                  <td>{names[r.selected]}</td>
                  <td>{r.traffic}</td>
                  <td>{num(+r.executed_mips)}</td>
                  <td>
                    <button
                      aria-label={"View " + r.program + " trial " + r.repeat}
                    >
                      <EllipsisVertical />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {!filtered.length ? (
        <p className="py-10">No matching runs</p>
      ) : (
        <div className="flex items-center gap-2 mt-5 text-xs">
          Show by{" "}
          <select
            className="border rounded-md py-1 px-2"
            value={size}
            onChange={(e) => {
              setSize(+e.target.value);
              setPage(0);
            }}
          >
            {[5, 10, 20, 40].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
          <button
            aria-label="Previous page"
            className="ml-auto icon"
            disabled={!page}
            onClick={() => setPage(page - 1)}
          >
            <ChevronLeft />
          </button>
          <b>{page + 1}</b> / {pages}
          <button
            aria-label="Next page"
            className="icon"
            disabled={page + 1 >= pages}
            onClick={() => setPage(page + 1)}
          >
            <ChevronRight />
          </button>
        </div>
      )}
    </section>
  );
}
function Modal({ modal, close }) {
  const ref = useRef(null);
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <section>
        <h2>
          {modal.title}
          <button className="icon" aria-label="Close" onClick={close}>
            <X />
          </button>
        </h2>
        {modal.content}
      </section>
    </dialog>
  );
}
function App({ studies, sources }) {
  const [page, go] = useState("Dashboard"),
    [suite, setSuite] = useState("PolyBench/C"),
    [budget, setBudget] = useState(8),
    [modal, show] = useState(null),
    [reverse, flip] = useState(false);
  const [source, edit] = useState(sources.hot_loop),
    [name, rename] = useState("hot_loop"),
    [result, setResult] = useState(null),
    [history, record] = useState([]),
    [live, setLive] = useState(8),
    [mode, setMode] = useState("schedule"),
    [strategy, setStrategy] = useState("budget-aware"),
    [busy, wait] = useState(false);
  const data = React.useMemo(
    () =>
      studies[suite]
        .filter((r) => +r.registers === budget)
        .map((r) => ({ ...r, traffic: traffic(r) }))
        .sort((a, b) => a.repeat - b.repeat),
    [studies, suite, budget],
  );
  const rows = data.filter((r) => r.arm === "hybrid"),
    base = data.filter((r) => r.arm === "traditional");
  function open(key) {
    if (busy) return;
    edit(sources[key] ?? "");
    rename(key);
    setResult(null);
    setLive(budget);
    setMode("schedule");
    show(null);
    go("Compiler");
  }
  const bench = ["Dashboard", "Benchmarks"].includes(page);
  return (
    <main>
      <header>
        <button className="brand" onClick={() => go("Dashboard")}>
          <span>
            <Layers size={19} />
          </span>
          MiniC
        </button>
        <nav>
          {[
            "Dashboard",
            "Compiler",
            "Analysis",
            "Benchmarks",
            "Prompts",
            "History",
          ].map((p) => (
            <button
              key={p}
              className={page === p ? "current" : ""}
              onClick={() => go(p)}
            >
              {p}
            </button>
          ))}
        </nav>
        <div className="flex items-center gap-4">
          <button
            className="outlineBtn"
            disabled={busy}
            onClick={() => open("untitled")}
          >
            <Plus />
            New compilation
          </button>
          <span className="avatar">JT</span>
        </div>
      </header>
      <div className="toolbar">
        {bench ? (
          <>
            <label>
              <Database />
              {suite}
              <ChevronDown />
              <select
                aria-label="Suite"
                value={suite}
                onChange={(e) => setSuite(e.target.value)}
              >
                {Object.keys(studies).map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              <Cpu />
              {budget} registers
              <ChevronDown />
              <select
                aria-label="Register budget"
                value={budget}
                onChange={(e) => setBudget(+e.target.value)}
              >
                {[4, 8, 12, 16].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
            <span className="hidden sm:inline text-neutral-500">
              Recorded study · {rows.length} trials
            </span>
            {page === "Dashboard" ? (
              <button className="ml-auto" onClick={() => flip(!reverse)}>
                <Settings />
                Swap panels
              </button>
            ) : (
              <button className="ml-auto" onClick={() => exportCSV(data)}>
                <Download />
                Export CSV
              </button>
            )}
          </>
        ) : (
          <>
            <Cpu />
            {page === "Prompts"
              ? "Gemini · MiniC holdout"
              : page === "History"
                ? "Current session"
                : name + ".mc"}
            <span className="ml-auto">
              {busy ? "Compiling…" : "Local workspace"}
            </span>
          </>
        )}
      </div>
      {page === "Dashboard" && (
        <div
          className={"overview " + (reverse ? "reverse" : "")}
          key={suite + budget}
        >
          <Charts {...{ rows, base, show }} />
          <Runs {...{ rows, data, show, open }} />
        </div>
      )}
      {page === "Benchmarks" && (
        <section>
          <h2>Optimization comparison</h2>
          <Comparison data={data} aggregate />
          <Runs {...{ rows, data, show, open }} key={suite + budget} />
        </section>
      )}
      {page === "Prompts" && <PromptResults exportCSV={exportCSV} />}
      {page === "Compiler" && (
        <Workbench
          {...{
            source,
            edit,
            name,
            rename,
            result,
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
          }}
        />
      )}
      {page === "Analysis" &&
        (result?.flow ? (
          <Analysis result={result} />
        ) : (
          <section>
            <h2>Program analysis</h2>
            <p>
              Compile a program to explore its syntax tree, control flow and
              register allocation.
            </p>
            <button className="primary mt-5" onClick={() => go("Compiler")}>
              Open compiler
            </button>
          </section>
        ))}
      {page === "History" && (
        <section>
          <h2>Compilation history</h2>
          {!history.length && (
            <p>Runs appear here until you refresh the page.</p>
          )}
          {history.map((h, i) => (
            <button
              key={i}
              disabled={busy}
              className="w-full border-b py-4 justify-between"
              onClick={() => {
                setResult(h.result);
                edit(h.source);
                rename(h.name);
                setLive(h.live);
                setMode(h.mode);
                setStrategy(h.strategy);
                go("Compiler");
              }}
            >
              {h.name}.mc · {arms[h.mode]} {h.result.strategy} · {h.live}{" "}
              registers{" "}
              <span>
                {h.result.error ? "Failed" : h.result.selected} · {h.time}
              </span>
            </button>
          ))}
        </section>
      )}
      {modal && <Modal modal={modal} close={() => show(null)} />}
    </main>
  );
}
const root = createRoot(document.getElementById("root"));
fetch("/api/data")
  .then((r) => r.json())
  .then((data) => root.render(<App {...data} />))
  .catch(() =>
    root.render(
      <p>Unable to load benchmark data. Restart the dashboard server.</p>,
    ),
  );
