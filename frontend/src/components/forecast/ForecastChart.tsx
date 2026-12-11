"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Progress } from "@/components/ui/progress";
import { useAQIStore } from "@/store/useAQIStore";

export default function ForecastChart() {
  const dashboard = useAQIStore((state) => state.dashboard);
  const forecast = dashboard?.forecast;
  const forecast24h = dashboard?.forecast_24h ?? [];

  if (!forecast) {
    return (
      <div className="rounded-2xl border border-[#E5E7EB] bg-white p-6 shadow-none">
        <h3 className="font-serif text-xl font-semibold text-[#111827]">Forecast Overview</h3>
        <p className="mt-1 text-sm text-[#6B7280]">
          Select a station from the top selector or Overview page to view 24-hour AI forecasts.
        </p>
      </div>
    );
  }

  const confidence = Math.round(forecast.confidence * 100);

  return (
    <div className="rounded-2xl border border-[#E5E7EB] bg-white p-6 shadow-none space-y-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h3 className="font-serif text-xl font-semibold text-[#111827]">
            24-Hour AI Forecast Trajectory
          </h3>
          <p className="mt-1 text-sm text-[#6B7280]">
            Hourly predictions from scale-invariant Delta XGBoost calibrated with atmospheric dispersion.
          </p>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className="text-xs font-medium uppercase tracking-[0.14em] text-[#6B7280]">
              Next Hour
            </p>
            <p className="font-numeric text-3xl font-bold text-[#111827]">
              {forecast.predicted_aqi.toFixed(1)}
            </p>
          </div>
          <span className="rounded-full bg-[#EFF6FF] px-4 py-1.5 text-xs font-semibold text-[#2563EB]">
            {forecast.category}
          </span>
        </div>
      </div>

      {forecast24h.length > 0 && (
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={forecast24h}>
              <defs>
                <linearGradient id="aqiBand" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#2563EB" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#2563EB" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
              <XAxis
                dataKey="label"
                stroke="#9CA3AF"
                tick={{ fill: "#6B7280", fontSize: 11 }}
                minTickGap={20}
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
              <Area
                type="monotone"
                dataKey="upper_bound"
                name="Upper Confidence"
                stroke="transparent"
                fill="#DBEAFE"
                fillOpacity={0.45}
              />
              <Area
                type="monotone"
                dataKey="predicted_aqi"
                name="Predicted AQI"
                stroke="#2563EB"
                strokeWidth={3}
                fill="url(#aqiBand)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="space-y-2 max-w-md mx-auto">
        <div className="flex items-center justify-between text-xs font-medium text-[#6B7280]">
          <span>Model Confidence</span>
          <span>{confidence}%</span>
        </div>
        <Progress value={confidence} className="h-2.5 w-full bg-[#FAFBFC]" />
      </div>
    </div>
  );
}
