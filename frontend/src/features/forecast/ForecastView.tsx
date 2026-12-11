"use client";

import Link from "next/link";
import PageHeader from "@/components/layout/PageHeader";
import ForecastSummary from "@/components/forecast/ForecastSummary";
import ForecastChart from "@/components/forecast/ForecastChart";
import ForecastTable from "@/components/forecast/ForecastTable";
import { useDashboardData } from "@/hooks/useDashboardData";
import { useAQIStore } from "@/store/useAQIStore";
import { MapPin } from "lucide-react";

export default function ForecastView() {
  const dashboard = useAQIStore((state) => state.dashboard);
  const selectedStation = useAQIStore((state) => state.selectedStation);

  useDashboardData();

  if (!selectedStation) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Forecast"
          description="AI-powered 24-hour air quality predictions for monitoring stations."
        />
        <div className="rounded-2xl border border-dashed border-[#E5E7EB] bg-white p-12 text-center">
          <div className="mx-auto flex max-w-md flex-col items-center space-y-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#E5E7EB] bg-[#FAFBFC] text-[#2563EB]">
              <MapPin className="h-6 w-6" />
            </div>
            <h3 className="font-serif text-lg font-semibold text-[#111827]">No Station Selected</h3>
            <p className="text-sm text-[#6B7280]">
              Choose a monitoring station from the top dropdown or the Overview network grid to generate a 24-hour AI forecast.
            </p>
            <Link
              href="/dashboard"
              className="rounded-full bg-[#0F172A] px-5 py-2 text-xs font-semibold text-white hover:bg-[#2563EB]"
            >
              Go to Overview
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Forecast"
        description={`AI-powered 24-hour air quality predictions for ${selectedStation}.`}
      />

      <ForecastSummary forecast={dashboard?.forecast} />

      <ForecastChart />

      <ForecastTable />
    </div>
  );
}
