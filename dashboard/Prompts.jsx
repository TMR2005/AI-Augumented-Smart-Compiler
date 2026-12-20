import React, { useState, useEffect } from "react";
import { Download, RefreshCw } from "lucide-react";
import { num, total, traffic } from "./Charts";

const policies = {
  fixed: "Fixed · 8",
  "budget-aware": "Budget-aware",
  adaptive: "Adaptive",
};
function Outcome({ control, adaptive, metric }) {
  const differences = control.trials.map(
    (row, i) => Number(row[metric]) - Number(adaptive.trials[i][metric]),
  );
  const wins = differences.filter((d) => d > 0).length;
  const losses = differences.filter((d) => d < 0).length;
  const delta = Math.abs(control.value - adaptive.value);
  const amount = control.value
    ? ((100 * delta) / control.value).toFixed(2) + "%"
    : num(delta);
  return (
    <div className="space-y-1">
      <small>Adaptive vs {control.label}</small>
      <div className="text-lg font-medium">
        {!delta
          ? "Same total"
          : amount + (adaptive.value < control.value ? " fewer" : " more")}
      </div>
      <p className="text-neutral-600">
        {wins} wins · {differences.length - wins - losses} ties · {losses}{" "}
        losses
      </p>
    </div>
  );
}

export function PromptResults({ exportCSV }) {
  const [data, setData] = useState(null),
    [budget, select] = useState("All"),
    [metric, choose] = useState("executed_mips");
  async function refresh() {
    try {
      const res = await fetch("/api/prompts");
      if (!res.ok) throw Error();
      setData(await res.json());
    } catch {
      setData({ error: true });
    }
  }
  useEffect(() => {
    refresh();
  }, []);
  const rows = (data?.rows || [])
    .filter((r) => budget === "All" || r.registers === budget)
    .map((r) => ({ ...r, traffic: traffic(r) }));
  const groups = Object.entries(policies).map(([key, label]) => {
    const trials = rows.filter((r) => r.strategy === key);
    return { label, trials, value: total(trials, metric) };
  });
  const max = Math.max(...groups.map((g) => g.value), 1);
  const n = rows.length / 3;
  return (
    <section>
      <h2>
        Prompt comparison{" "}
        <div className="flex gap-2">
          <button className="outlineBtn" onClick={refresh}>
            <RefreshCw />
            Refresh
          </button>
          <button
            className="outlineBtn"
            disabled={!n}
            onClick={() => exportCSV(rows)}
          >
            <Download />
            Export CSV
          </button>
        </div>
      </h2>
      <p>
        Hybrid compilation · Fixed always describes eight registers.
        Budget-aware reports the actual count. Adaptive also includes measured
        costs and a budget-specific goal.
      </p>
      <div className="flex items-center flex-wrap gap-4 my-5">
        <label>
          Registers{" "}
          <select
            className="field"
            value={budget}
            onChange={(e) => select(e.target.value)}
          >
            {["All", 4, 8, 12, 16].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
        <select
          className="field"
          aria-label="Chart metric"
          value={metric}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="executed_mips">Executed MIPS</option>
          <option value="static_mips">Static MIPS</option>
          <option value="traffic">Spill stores + reloads</option>
          <option value="slots">Spill slots</option>
        </select>
      </div>
      {!data ? (
        <p>Loading…</p>
      ) : data.error ? (
        <p>Could not load prompt results. Check the server.</p>
      ) : (
        <>
          <p className="text-neutral-500 mb-4">
            {n} matched comparisons in view · {data.recorded} measurements
            recorded across all budgets · {data.recorded - data.rows.length}{" "}
            unmatched measurements excluded
          </p>
          {!!n && (
            <>
              <div className="grid lg:grid-cols-2 items-center gap-6 my-7">
                <div className="space-y-4">
                  {groups.map(({ label, value }, i) => (
                    <div
                      key={label}
                      className="grid grid-cols-[105px_1fr_65px] items-center gap-2"
                    >
                      {label}
                      <div className="bg-neutral-100 rounded h-3">
                        <div
                          className="h-3 rounded"
                          style={{
                            width: (value / max) * 100 + "%",
                            background: ["#a9b2ac", "#cfe865", "#55bd60"][i],
                          }}
                        />
                      </div>
                      <b className="text-right">{num(value)}</b>
                    </div>
                  ))}
                </div>
                <div className="grid grid-cols-2 gap-4">
                  {groups.slice(0, 2).map((g) => (
                    <Outcome
                      key={g.label}
                      control={g}
                      adaptive={groups[2]}
                      metric={metric}
                    />
                  ))}
                </div>
              </div>
              <div className="overflow-auto">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Prompt",
                        "Mean peak",
                        "Slots",
                        "Stores",
                        "Reloads",
                        "Static",
                        "Executed",
                        "Verified",
                        "AI selected",
                        "Output matches",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {groups.map(({ label, trials }) => (
                      <tr key={label}>
                        <td>{label}</td>
                        <td>{num(total(trials, "peak") / n)}</td>
                        {[
                          "slots",
                          "stores",
                          "reloads",
                          "static_mips",
                          "executed_mips",
                        ].map((k) => (
                          <td key={k}>{num(total(trials, k))}</td>
                        ))}
                        <td>
                          {trials.filter((r) => r.verified === "True").length}/
                          {n}
                        </td>
                        <td>
                          {
                            trials.filter((r) =>
                              ["ai", "hybrid"].includes(r.selected),
                            ).length
                          }
                          /{n}
                        </td>
                        <td>
                          {trials.filter((r) => r.correct === "True").length}/
                          {n}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-neutral-500 my-4">
                Totals include local fallbacks. Verification covers Gemini
                proposals. Output matches compare the selected program with the
                reference in MARS. Lower instruction counts are better.
              </p>
              <h2 className="mt-8">Trial decisions</h2>
              <div className="overflow-auto">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Program",
                        "Trial",
                        "Registers",
                        "Prompt",
                        "Selected",
                        "AI gate",
                        "Combined gate",
                        "Executed",
                        "Verification",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i}>
                        <td>{r.program}</td>
                        <td>{r.trial}</td>
                        <td>{r.registers}</td>
                        <td>{policies[r.strategy]}</td>
                        <td>{r.selected}</td>
                        <td>{r.ai_gate}</td>
                        <td>{r.hybrid_gate || "—"}</td>
                        <td>{r.executed_mips}</td>
                        <td>{r.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
