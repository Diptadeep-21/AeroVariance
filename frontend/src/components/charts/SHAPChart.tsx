"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export interface SHAPFeature {
  feature: string;
  importance: number;
}

interface SHAPChartProps {
  data?: SHAPFeature[];
}

const FEATURE_LABELS: Record<string, string> = {
  AQI_diff1_roll6: "6h AQI Momentum",
  AQI_diff1_3: "3h AQI Trend",
  AQI_diff1_24: "24h AQI Shift",
  pm25_lag1: "PM2.5 Level",
  pm25_diff1_roll6: "PM2.5 6h Trend",
  pm25_diff1_3: "PM2.5 3h Trend",
  pm10_lag1: "PM10 Level",
  pm10_diff1_roll6: "PM10 6h Trend",
  o3_lag1: "Ozone (O₃)",
  o3_diff1_roll6: "O₃ 6h Trend",
  no2_lag1: "NO₂ Level",
  co_lag1: "CO Level",
  so2_lag1: "SO₂ Level",
  hour_sin: "Diurnal Cycle (sin)",
  hour_cos: "Diurnal Cycle (cos)",
  hour: "Hour of Day",
  AQI_lag1: "Current AQI Anchor",
};

function formatFeature(name: string) {
  return FEATURE_LABELS[name] || name.replace(/_/g, " ");
}

export default function SHAPChart({ data = [] }: SHAPChartProps) {
  const formatted = data.slice(0, 8).map((d) => ({
    feature: formatFeature(d.feature),
    importance: Number(d.importance.toFixed(3)),
  }));

  return (
    <Card className="h-105">
      <CardHeader>
        <CardTitle>Prediction Drivers</CardTitle>
        <CardDescription>
          Top TreeSHAP feature contributions across forecast horizon
        </CardDescription>
      </CardHeader>

      <CardContent className="h-80">
        {formatted.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            No feature importance available.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={formatted}
              layout="vertical"
              margin={{
                left: 10,
                right: 20,
              }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E5E7EB" />
              <XAxis type="number" tick={{ fill: "#6B7280", fontSize: 11 }} />
              <YAxis
                dataKey="feature"
                type="category"
                width={130}
                tick={{ fill: "#374151", fontSize: 11 }}
              />
              <Tooltip />
              <Bar
                dataKey="importance"
                name="Mean |SHAP|"
                fill="#2563EB"
                radius={[0, 6, 6, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
