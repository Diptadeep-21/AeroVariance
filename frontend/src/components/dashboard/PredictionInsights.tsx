"use client";

import {
  CheckCircle2,
  AlertTriangle,
  Sparkles,
} from "lucide-react";

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";

import { Badge } from "@/components/ui/badge";

import type { AttributionResponse } from "@/types/attribution";

interface Props {
  data: AttributionResponse | null;
}

export default function PredictionInsights({ data }: Props) {
  if (!data) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Latest AI Prediction</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Select a station to view local TreeSHAP prediction attribution.
        </CardContent>
      </Card>
    );
  }

  const features = data.top_features ?? [];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Latest AI Prediction</CardTitle>
        <CardDescription>
          Explainable AI summary (Native XGBoost TreeSHAP)
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-muted-foreground">Predicted Next-Hour AQI</p>
            <h2 className="text-4xl font-bold">{data.predicted_aqi}</h2>
          </div>

          <Badge variant="secondary">
            {data.prediction_correct ? (
              <>
                <CheckCircle2 className="mr-1 h-4 w-4 text-emerald-600" />
                Accurate
              </>
            ) : (
              <>
                <AlertTriangle className="mr-1 h-4 w-4 text-amber-600" />
                Delta Active
              </>
            )}
          </Badge>
        </div>

        <div>
          <h3 className="mb-3 flex items-center gap-2 font-semibold">
            <Sparkles className="h-4 w-4 text-[#2563EB]" />
            Top Feature Contributions
          </h3>

          {features.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Feature attribution pending next sync cycle.
            </p>
          ) : (
            <div className="space-y-2">
              {features.map((feature) => (
                <div
                  key={feature.feature}
                  className="flex items-center justify-between rounded-lg border px-3 py-2"
                >
                  <span className="text-sm font-medium">{feature.feature}</span>
                  <Badge variant={feature.impact >= 0 ? "default" : "secondary"}>
                    {feature.impact >= 0 ? `+${feature.impact}` : feature.impact}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
