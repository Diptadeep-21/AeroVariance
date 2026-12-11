"use client";

import Link from "next/link";
import PageHeader from "@/components/layout/PageHeader";
import MetricCard from "@/components/common/MetricCard";
import AQITrendChart, { AQITrendPoint } from "@/components/charts/AQITrendChart";
import SHAPChart from "@/components/charts/SHAPChart";
import PredictionHistory from "@/components/dashboard/PredictionHistory";
import { useAnalytics } from "@/hooks/useAnalytics";
import { useAQIStore } from "@/store/useAQIStore";
import { MapPin } from "lucide-react";

export default function AnalyticsView() {
  const selectedStation = useAQIStore((s) => s.selectedStation);
  const { analytics, metrics, loading } = useAnalytics();

  if (!selectedStation) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Analytics"
          description="Historical atmospheric insights, error diagnostics, and AI model evaluation."
        />

        {metrics && (
          <div className="grid gap-6 md:grid-cols-5">
            <MetricCard title="RMSE" value={metrics.regression.RMSE.toFixed(2)} subtitle="Root Mean Sq Error" />
            <MetricCard title="MAE" value={metrics.regression.MAE.toFixed(2)} subtitle="Mean Absolute Error" />
            <MetricCard title="MAPE" value={`${(metrics.regression.MAPE * 100).toFixed(2)}%`} subtitle="Percentage Error" />
            <MetricCard title="R² Score" value={metrics.regression.R2.toFixed(3)} subtitle="Variance Explained" />
            <MetricCard title="Accuracy" value={`${(metrics.classification.accuracy * 100).toFixed(2)}%`} subtitle="Category Precision" />
          </div>
        )}

        <div className="rounded-2xl border border-dashed border-[#E5E7EB] bg-white p-10 text-center">
          <div className="mx-auto flex max-w-md flex-col items-center space-y-3">
            <MapPin className="h-8 w-8 text-[#2563EB]" />
            <h3 className="font-serif text-lg font-semibold text-[#111827]">Select a Station for Station Diagnostics</h3>
            <p className="text-sm text-[#6B7280]">
              Pick a monitoring station from the selector above or Overview grid to inspect its 24h time-series validation history.
            </p>
            <Link
              href="/dashboard"
              className="rounded-full bg-[#0F172A] px-5 py-2 text-xs font-semibold text-white hover:bg-[#2563EB]"
            >
              Open Overview
            </Link>
          </div>
        </div>

        {metrics && <SHAPChart data={metrics.top_features} />}
      </div>
    );
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Analytics"
          description="Historical insights and model performance metrics."
        />
        <div className="text-[#6B7280]">Loading analytics metrics...</div>
      </div>
    );
  }

  if (!analytics || !metrics) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Analytics"
          description="Historical insights and model performance metrics."
        />
        <div className="text-red-600 font-medium">Unable to load analytics data.</div>
      </div>
    );
  }

  const evalByTime: Record<string, number> = {};
  for (const ev of analytics.evaluations ?? []) {
    const key = new Date(ev.timestamp).toISOString().slice(0, 13);
    evalByTime[key] = ev.predicted_aqi;
  }

  const sortedReadings = [...(analytics.sensor_readings ?? [])].sort(
    (a, b) =>
      new Date(a.timestamp || a.datetimeLocal || 0).getTime() -
      new Date(b.timestamp || b.datetimeLocal || 0).getTime()
  );

  const trendData: AQITrendPoint[] = sortedReadings.slice(-24).map((reading) => {
    const rawTs = reading.timestamp || reading.datetimeLocal || Date.now();
    const dt = new Date(rawTs);
    const key = dt.toISOString().slice(0, 13);
    return {
      label: dt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      actual: reading.AQI,
      forecast: evalByTime[key] ?? null,
    };
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics"
        description={`Historical atmospheric insights, error diagnostics, and AI evaluation for ${selectedStation}.`}
      />

      {/* 5-Up Metric Card Row */}
      <div className="grid gap-6 md:grid-cols-5">
        <MetricCard
          title="RMSE"
          value={metrics.regression.RMSE.toFixed(2)}
          subtitle="Root Mean Sq Error"
        />

        <MetricCard
          title="MAE"
          value={metrics.regression.MAE.toFixed(2)}
          subtitle="Mean Absolute Error"
        />

        <MetricCard
          title="MAPE"
          value={`${(metrics.regression.MAPE * 100).toFixed(2)}%`}
          subtitle="Percentage Error"
        />

        <MetricCard
          title="R² Score"
          value={metrics.regression.R2.toFixed(3)}
          subtitle="Variance Explained"
        />

        <MetricCard
          title="Accuracy"
          value={`${(metrics.classification.accuracy * 100).toFixed(2)}%`}
          subtitle="Category Precision"
        />
      </div>

      {/* Full-width AQI Trend Line Chart */}
      <AQITrendChart data={trendData} />

      <SHAPChart data={metrics.top_features} />

      <PredictionHistory history={analytics.evaluations} />
    </div>
  );
}
