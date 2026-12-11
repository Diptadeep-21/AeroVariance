"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export interface AQITrendPoint {
  label: string;
  actual: number | null;
  forecast: number | null;
}

interface AQITrendChartProps {
  data?: AQITrendPoint[];
}

export default function AQITrendChart({ data = [] }: AQITrendChartProps) {
  return (
    <div className="rounded-2xl border border-[#E5E7EB] bg-white p-6 shadow-none h-105 space-y-6">
      <div>
        <h3 className="font-serif text-xl font-semibold text-[#111827]">
          24h Observed & Forecast AQI Trajectory
        </h3>
        <p className="mt-1 text-sm text-[#6B7280]">
          Past 24-hour sensor measurements seamlessly joined with the next 24-hour AI forecast.
        </p>
      </div>

      <div className="h-72 w-full">
        {data.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-[#9CA3AF]">
            No trend data available.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
              <XAxis
                dataKey="label"
                stroke="#9CA3AF"
                tick={{ fill: "#6B7280", fontSize: 11 }}
                minTickGap={24}
              />
              <YAxis stroke="#9CA3AF" tick={{ fill: "#6B7280", fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#FFFFFF",
                  borderColor: "#E5E7EB",
                  borderRadius: "12px",
                  boxShadow: "0 4px 12px rgba(0,0,0,0.05)",
                }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="actual"
                name="Observed AQI"
                stroke="#2563EB"
                strokeWidth={3}
                dot={false}
                connectNulls={false}
              />
              <Line
                type="monotone"
                dataKey="forecast"
                name="24h AI Forecast"
                stroke="#10B981"
                strokeDasharray="6 4"
                strokeWidth={3}
                dot={false}
                connectNulls={true}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
