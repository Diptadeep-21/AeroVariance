"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import { Badge } from "@/components/ui/badge";

import { useAQIStore } from "@/store/useAQIStore";

export default function ForecastTable() {
  const dashboard = useAQIStore((state) => state.dashboard);

  if (!dashboard || !dashboard.forecast) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Prediction Details</CardTitle>
          <CardDescription>Select a station to view hourly forecast milestones.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  const { station, forecast, forecast_24h = [] } = dashboard;
  const milestones = forecast_24h.filter((p) =>
    [1, 3, 6, 12, 18, 24].includes(p.horizon_hours)
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Forecast Horizons & Metadata</CardTitle>
        <CardDescription>
          Key 24-hour outlook milestones for {station}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-6">
        <div className="grid gap-6 md:grid-cols-4">
          <div>
            <p className="text-sm text-muted-foreground">Station</p>
            <p className="mt-1 font-medium">{station}</p>
          </div>

          <div>
            <p className="text-sm text-muted-foreground">Next-Hour AQI</p>
            <p className="mt-1 font-semibold text-xl">
              {forecast.predicted_aqi.toFixed(2)}
            </p>
          </div>

          <div>
            <p className="text-sm text-muted-foreground">Category</p>
            <Badge className="mt-2">{forecast.category}</Badge>
          </div>

          <div>
            <p className="text-sm text-muted-foreground">Confidence</p>
            <p className="mt-1 font-medium">
              {(forecast.confidence * 100).toFixed(1)}%
            </p>
          </div>
        </div>

        {milestones.length > 0 && (
          <div className="overflow-x-auto border-t pt-4">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-xs uppercase tracking-wider text-[#6B7280]">
                  <th className="py-2">Horizon</th>
                  <th>Time</th>
                  <th>Predicted AQI</th>
                  <th>Range (90% CI)</th>
                  <th>Category</th>
                  <th>Confidence</th>
                </tr>
              </thead>
              <tbody>
                {milestones.map((m) => (
                  <tr key={m.horizon_hours} className="border-b last:border-0">
                    <td className="py-2.5 font-semibold">+{m.horizon_hours}h</td>
                    <td>{m.label}</td>
                    <td className="font-semibold text-[#2563EB]">{m.predicted_aqi}</td>
                    <td className="text-muted-foreground">
                      {m.lower_bound} – {m.upper_bound}
                    </td>
                    <td>
                      <Badge variant="secondary">{m.category}</Badge>
                    </td>
                    <td>{Math.round(m.confidence * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
