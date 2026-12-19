import React, { useState } from "react";
import { ChartLine, ChartColumn, EllipsisVertical, Check } from "lucide-react";

export const colors = ["#55bd60", "#cfe865", "#e5e6e6", "#94d952", "#efd88d"];
export const names = {
  scheduler: "Scheduler",
  gemini: "Gemini",
  combined: "Combined",
  traditional: "Traditional",
};
export const total = (rows, key) =>
  rows.reduce((s, r) => s + Number(r[key]), 0);
export const num = (n) =>
  n.toLocaleString("en-US", { maximumFractionDigits: 1 });
export const traffic = (r) => +r.stores + +r.reloads;
const series = [
  ["executed_mips", "Executed", "#47ae56"],
  ["traffic", "Spill traffic", "#d65a79"],
  ["static_mips", "Static", "#20221f"],
];
export function Strip({ counts, shades = colors }) {
  return (
    <div className="flex gap-0.5 h-[7px]">
      {counts.map((v, i) =>
        v > 0 ? (
          <span
            key={i}
            className="rounded-[2px]"
            style={{ flex: v, background: shades[i] }}
          />
        ) : null,
      )}
    </div>
  );
}
function More({ show, title, children }) {
  return (
    <button
      className="icon"
      aria-label={title + " details"}
      onClick={() => show({ title, content: children })}
    >
      <EllipsisVertical />
    </button>
  );
}
function Profile({ rows, base, show }) {
  const [bars, setBars] = useState(false),
    [off, setOff] = useState([]),
    [index, setIndex] = useState(Math.floor(rows.length * 0.78)),
    [compare, setCompare] = useState(false);
  const data = compare ? base : rows,
    max = Math.max(
      5,
      Math.ceil(
        Math.max(...data.flatMap((r) => series.map(([k]) => +r[k]))) / 50,
      ) * 50,
    );
  const x = (i) => (100 * i) / (rows.length - 1),
    y = (v) => 100 - (v / max) * 100,
    r = data[index];
  return (
    <section className="border-y">
      <h2>
        Instruction profile
        <div className="ml-auto flex items-center gap-1">
          {[ChartLine, ChartColumn].map((Icon, i) => (
            <button
              className={"icon " + (bars === !!i ? "active" : "")}
              key={i}
              aria-label={i ? "Bar chart" : "Line chart"}
              onClick={() => setBars(!!i)}
            >
              <Icon />
            </button>
          ))}
          <More show={show} title="Instruction profile">
            Each point represents a program and trial in the recorded suite.
            Executed counts include loop iterations. Static counts describe
            emitted MIPS. Spill traffic counts static spill stores and reloads.
            Switch to Traditional to see the same trials before hybrid
            optimization.
          </More>
        </div>
      </h2>
      <div className="flex justify-between text-xs text-neutral-500 mb-3">
        <span>Instructions</span>
        <span>{compare ? "Traditional" : "Hybrid"}</span>
      </div>
      <div
        className="plot relative ml-9 mr-3 mb-10"
        onPointerMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          setIndex(
            Math.min(
              rows.length - 1,
              Math.max(
                0,
                Math.round(
                  ((e.clientX - rect.left) / rect.width) * (rows.length - 1),
                ),
              ),
            ),
          );
        }}
      >
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div
            key={i}
            className="absolute w-full border-t border-dashed"
            style={{ top: i * 20 + "%" }}
          >
            <small className="absolute -left-10 w-8 text-right -translate-y-1/2">
              {num((max * (5 - i)) / 5)}
            </small>
          </div>
        ))}
        {data.map((d, i) => (
          <div
            key={i}
            className="absolute h-full border-l border-[#f4f5f4]"
            style={{ left: x(i) + "%" }}
          >
            {(i % Math.round((rows.length - 1) / 4) === 0 &&
              i < rows.length - 3) ||
            i === rows.length - 1 ? (
              <small className="absolute top-full mt-2 -translate-x-1/2">
                {i + 1}
              </small>
            ) : null}
          </div>
        ))}
        <svg
          className="absolute inset-0 w-full h-full overflow-visible"
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
        >
          <defs>
            <linearGradient id="green" x2="0" y2="1">
              <stop stopColor="#65c76d" stopOpacity=".19" />
              <stop offset="1" stopColor="#65c76d" stopOpacity="0" />
            </linearGradient>
          </defs>
          {series.map(([k, , c], j) => {
            const points = data.map((d, i) => x(i) + "," + y(d[k])).join(" ");
            return off.includes(k) ? null : bars ? (
              data.map((d, i) => (
                <rect
                  key={i}
                  x={x(i) + (j - 1) * 0.68}
                  y={y(d[k])}
                  width=".6"
                  height={100 - y(d[k])}
                  fill={c}
                />
              ))
            ) : (
              <g key={k}>
                {!j && (
                  <polygon
                    points={"0,100 " + points + " 100,100"}
                    fill="url(#green)"
                  />
                )}
                <polyline
                  points={points}
                  fill="none"
                  stroke={c}
                  strokeLinejoin="round"
                  strokeWidth="1.7"
                  vectorEffect="non-scaling-stroke"
                />
              </g>
            );
          })}
        </svg>
        <div
          className="absolute h-full border-l border-dashed border-neutral-400"
          style={{ left: x(index) + "%" }}
        >
          {series.map(
            ([k, , c]) =>
              !off.includes(k) && (
                <i
                  key={k}
                  className="absolute size-2 border-white border-2 rounded-full -translate-x-1/2 -translate-y-1/2"
                  style={{ top: y(r[k]) + "%", background: c }}
                />
              ),
          )}
        </div>
        <div
          className="tip"
          style={
            index > rows.length / 2
              ? { right: 101 - x(index) + "%" }
              : { left: x(index) + 1 + "%" }
          }
        >
          <small>
            {r.program} · Trial {r.repeat}
          </small>
          {series.map(
            ([k, label, c]) =>
              !off.includes(k) && (
                <div className="flex items-center gap-2 mt-1" key={k}>
                  <i style={{ background: c }} className="size-1.5" />
                  {label}
                  <b className="ml-auto">{num(+r[k])}</b>
                </div>
              ),
          )}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3 text-xs">
        {series.map(([k, label, c]) => (
          <button
            key={k}
            onClick={() =>
              setOff(off.includes(k) ? off.filter((a) => a !== k) : [...off, k])
            }
          >
            <span
              className="rounded-[4px] border text-white"
              style={{ background: off.includes(k) ? "white" : c }}
            >
              <Check size={13} />
            </span>
            {label}
          </button>
        ))}
        <button
          className="ml-auto text-neutral-600"
          role="switch"
          aria-checked={compare}
          onClick={() => setCompare(!compare)}
        >
          <span
            className={
              "rounded-full p-0.5 w-7 flex " +
              (compare ? "bg-green-500 justify-end" : "bg-neutral-200")
            }
          >
            <i className="rounded-full size-3 bg-white" />
          </span>
          Traditional
        </button>
      </div>
    </section>
  );
}
export function Charts({ rows, base, show }) {
  const peak = Math.max(...rows.map((r) => +r.peak)),
    values = rows.map((r) => +r.static_mips),
    hi = Math.max(...values),
    lo = Math.min(...values);
  const points = values
    .map(
      (v, i) =>
        (i * 100) / (values.length - 1) +
        "," +
        (26 - ((v - lo) * 23) / (hi - lo || 1)),
    )
    .join(" ");
  const groups = ["scheduler", "combined", "traditional", "gemini"],
    counts = groups.map((k) => rows.filter((r) => r.selected === k).length),
    palette = [colors[0], colors[3], colors[1], colors[4]];
  return (
    <div className="min-w-0">
      <section>
        <h2>
          Optimization overview
          <More title="Optimization overview" show={show}>
            Hybrid results across all trials. Percentages show changes in totals
            relative to traditional compilation. Pressure is the mean of peak
            live counts. Spill traffic combines stores and reloads. The middle
            marker shows the share of baseline traffic removed.
          </More>
        </h2>
        <div className="stats">
          {["peak", "traffic", "static_mips"].map((k, i) => {
            const a = total(rows, k),
              b = total(base, k),
              delta = b ? (a / b - 1) * 100 : 0;
            return (
              <div key={k}>
                <small>
                  {["Avg. pressure", "Spill traffic", "Static MIPS"][i]}
                </small>
                <div className="value">
                  {num(i ? a : a / rows.length)}{" "}
                  <em style={{ color: delta > 0 ? "#c84765" : "#299940" }}>
                    {delta > 0 ? "↑" : delta < 0 ? "↓" : "·"}{" "}
                    {num(Math.abs(delta))}%
                  </em>
                </div>
                <div className="mt-4 relative flex items-end h-9 gap-[1.5px]">
                  {i === 0 ? (
                    rows.map((r, j) => (
                      <i
                        key={j}
                        className="flex-1 rounded-t-xs"
                        style={{
                          height: (r.peak / peak) * 100 + "%",
                          background: r.peak == peak ? "#f6cb42" : colors[0],
                        }}
                      />
                    ))
                  ) : i === 1 ? (
                    <div className="w-full h-2 rounded-xs scale-strip">
                      <span style={{ left: Math.max(0, -delta) + "%" }}>▾</span>
                    </div>
                  ) : (
                    <svg
                      viewBox="0 0 100 30"
                      preserveAspectRatio="none"
                      className="w-full h-full"
                    >
                      <polygon
                        points={"0,30 " + points + " 100,30"}
                        fill="url(#green)"
                      />
                      <polyline
                        points={points}
                        fill="none"
                        vectorEffect="non-scaling-stroke"
                        strokeWidth="1.3"
                        stroke="#43aa54"
                      />
                    </svg>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </section>
      <Profile {...{ rows, base, show }} />
      <div className="grid grid-cols-2 divide-x max-[490px]:grid-cols-1">
        <section>
          <h2>
            Register pressure
            <More title="Register pressure" show={show}>
              Bars show hybrid peak pressure for each trial. Dots show
              traditional peak pressure. Pink marks trials that fit the register
              budget.
            </More>
          </h2>
          <div className="flex justify-between">
            <small>Peak live</small>
            <span className="text-neutral-500 text-xs">
              Budget {rows[0].registers}
            </span>
          </div>
          <div className="value">{peak}</div>
          <div className="flex gap-[3px] h-20 items-end mt-3">
            {rows.map((r, i) => {
              const max = Math.max(...base.map((b) => +b.peak), peak);
              return (
                <div
                  key={i}
                  className="relative h-full flex-1 flex items-end"
                  title={r.program + " · " + r.peak + " live"}
                >
                  <i
                    className="absolute h-[2px] mb-[2px] w-full bg-black"
                    style={{ bottom: (base[i].peak / max) * 100 + "%" }}
                  />
                  <i
                    className="w-full"
                    style={{
                      height: (r.peak / max) * 100 + "%",
                      background:
                        +r.peak <= +r.registers ? "#dc6582" : colors[0],
                    }}
                  />
                </div>
              );
            })}
          </div>
        </section>
        <section>
          <h2>
            Selected strategies
            <More show={show} title="Selected strategies">
              Combined means a verified Gemini rewrite followed by local
              scheduling. The benchmark table groups these trials under Gemini.
              Each trial contributes one winning strategy.
            </More>
          </h2>
          <Strip counts={counts} shades={palette} />
          <div className="mt-4 space-y-2">
            {groups.map((k, i) => (
              <div key={k} className="flex items-center gap-2 text-xs">
                <i className="size-1.5" style={{ background: palette[i] }} />
                {names[k]}
                <span className="flex-1 border-b border-dotted" />
                <b>{counts[i]}</b>
                <b className="w-9 text-right">
                  {Math.round((counts[i] / rows.length) * 100)}%
                </b>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
