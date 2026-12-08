"use client";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { observations } from "@/demo/fixtures";
export default function Analytics() {
  return (
    <section className="analytics-view">
      <div className="section-heading">
        <div>
          <span className="eyebrow">OBSERVED CONTEXT</span>
          <h2>The shape of the conversation.</h2>
        </div>
        <span className="badge badge-cyan">Synthetic observations</span>
      </div>
      <p>
        Illustrative daily reference and discussion counts. These are not
        platform analytics or real engagement measurements.
      </p>
      <div className="chart-header">
        <span>
          <i />
          Reference observations
        </span>
        <span>
          <i />
          Discussion observations
        </span>
        <span>Count / day</span>
      </div>
      <div className="chart-container">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={observations}
            margin={{ top: 12, right: 15, left: -15, bottom: 5 }}
          >
            <defs>
              <linearGradient id="reference-fill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#80d7e5" stopOpacity={0.2} />
                <stop offset="100%" stopColor="#80d7e5" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis
              dataKey="day"
              axisLine={false}
              tickLine={false}
              tick={{ fill: "var(--muted)", fontSize: 12 }}
              dy={10}
            />
            <YAxis
              allowDecimals={false}
              axisLine={false}
              tickLine={false}
              tick={{ fill: "var(--muted)", fontSize: 12 }}
            />
            <Tooltip
              contentStyle={{
                background: "var(--panel)",
                border: "1px solid var(--border)",
                color: "var(--text)",
                borderRadius: 6,
              }}
            />
            <Area
              name="Reference observations"
              dataKey="references"
              type="monotone"
              stroke="#80d7e5"
              strokeWidth={2}
              fill="url(#reference-fill)"
              isAnimationActive={false}
            />
            <Area
              name="Discussion observations"
              dataKey="discussions"
              type="monotone"
              stroke="#bdad8a"
              strokeWidth={1.5}
              strokeDasharray="4 4"
              fill="transparent"
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <details className="analytics-data" open>
        <summary>Accessible observation table</summary>
        <table>
          <caption>
            Demonstration dataset · counts per fictional day, December 2026
          </caption>
          <thead>
            <tr>
              <th>Date</th>
              <th>References</th>
              <th>Discussions</th>
            </tr>
          </thead>
          <tbody>
            {observations.map((d) => (
              <tr key={d.day}>
                <th>{d.day}</th>
                <td>{d.references}</td>
                <td>{d.discussions}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <div className="inline-note">
        Coverage: fixed demonstration sample. No population sentiment, trend
        inference or real-world source measurement is implied.
      </div>
    </section>
  );
}
