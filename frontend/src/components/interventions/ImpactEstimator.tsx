"use client";

import {
  TrendingDown,
  Activity,
  BadgeCheck,
  Gauge,
} from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import { useAQIStore } from "@/store/useAQIStore";

function getCategory(aqi: number) {
  if (aqi <= 50) return "Good";
  if (aqi <= 100) return "Satisfactory";
  if (aqi <= 200) return "Moderate";
  if (aqi <= 300) return "Poor";
  if (aqi <= 400) return "Very Poor";
  return "Severe";
}

export default function ImpactEstimator() {
  const dashboard = useAQIStore((state) => state.dashboard);
  const simulation = useAQIStore((state) => state.simulation);

  if (!dashboard || !dashboard.forecast) {
    return (
      <Card>
        <CardContent className="flex h-40 items-center justify-center text-muted-foreground">
          Select a station and run a simulation to view impact estimates.
        </CardContent>
      </Card>
    );
  }

  const current = simulation?.before ?? dashboard.forecast.predicted_aqi;
  const simulated = simulation?.after ?? dashboard.forecast.predicted_aqi;
  const delta = simulation?.difference ?? 0;
  const percent = simulation?.percent_change ?? 0;
  const isReduction = delta <= 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Estimated Impact</CardTitle>
        <CardDescription>
          AI-estimated effect of the selected emission intervention.
        </CardDescription>
      </CardHeader>

      <CardContent>
        <div className="grid gap-5 md:grid-cols-4">
          <div className="rounded-xl border p-5">
            <Activity className="mb-3 h-5 w-5 text-primary" />
            <p className="text-xs text-muted-foreground">Baseline Forecast</p>
            <h2 className="mt-2 text-3xl font-bold">{current.toFixed(0)}</h2>
          </div>

          <div className="rounded-xl border p-5">
            <TrendingDown className={`mb-3 h-5 w-5 ${isReduction ? "text-green-600" : "text-amber-600"}`} />
            <p className="text-xs text-muted-foreground">Projected AQI Change</p>
            <h2 className={`mt-2 text-3xl font-bold ${isReduction ? "text-green-600" : "text-amber-600"}`}>
              {delta > 0 ? `+${delta.toFixed(1)}` : delta.toFixed(1)}
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              {percent > 0 ? `+${percent.toFixed(1)}%` : `${percent.toFixed(1)}%`}
            </p>
          </div>

          <div className="rounded-xl border p-5">
            <BadgeCheck className="mb-3 h-5 w-5 text-blue-600" />
            <p className="text-xs text-muted-foreground">Expected Category</p>
            <h2 className="mt-2 text-2xl font-semibold">{getCategory(simulated)}</h2>
          </div>

          <div className="rounded-xl border p-5">
            <Gauge className="mb-3 h-5 w-5 text-orange-600" />
            <p className="text-xs text-muted-foreground">Model Confidence</p>
            <h2 className="mt-2 text-3xl font-bold">
              {((dashboard.forecast?.confidence ?? 0.85) * 100).toFixed(0)}%
            </h2>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
