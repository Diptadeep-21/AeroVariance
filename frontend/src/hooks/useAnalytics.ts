"use client";

import { useEffect, useState } from "react";

import {
  getAnalytics,
  getModelMetrics,
} from "@/services/analytics.service";

import { useAQIStore } from "@/store/useAQIStore";

import type {
  AnalyticsResponse,
  ModelMetricsResponse,
} from "@/types/analytics";

export function useAnalytics() {
  const station = useAQIStore((s) => s.selectedStation);

  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  const [metrics, setMetrics] = useState<ModelMetricsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      try {
        const metricsPromise = getModelMetrics().catch(() => null);
        const analyticsPromise = station
          ? getAnalytics(station).catch(() => null)
          : Promise.resolve(null);

        const [analyticsData, metricsData] = await Promise.all([
          analyticsPromise,
          metricsPromise,
        ]);

        if (!cancelled) {
          setAnalytics(analyticsData);
          setMetrics(metricsData);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [station]);

  return {
    analytics,
    metrics,
    loading,
  };
}
