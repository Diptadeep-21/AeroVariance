"use client";

import Link from "next/link";
import PageHeader from "@/components/layout/PageHeader";
import AdvisoryCard from "@/components/advisories/AdvisoryCard";
import HealthRiskCard from "@/components/advisories/HealthRiskCard";
import LanguageSelector from "@/components/advisories/LanguageSelector";
import { useAQIStore } from "@/store/useAQIStore";
import { MapPin } from "lucide-react";

export default function AdvisoriesView() {
  const t = useAQIStore((state) => state.translations);
  const selectedStation = useAQIStore((state) => state.selectedStation);
  const mode = useAQIStore((state) => state.mode);
  const locationData = useAQIStore((state) => state.locationData);

  const hasContext =
    (mode === "station" && Boolean(selectedStation)) ||
    (mode === "location" && Boolean(locationData));

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.pageTitle ?? "Citizen Advisories"}
        description={
          t.pageDescription ??
          "Health recommendations generated from the latest air-quality prediction."
        }
      />

      {!hasContext ? (
        <div className="rounded-2xl border border-dashed border-[#E5E7EB] bg-white p-12 text-center">
          <div className="mx-auto flex max-w-md flex-col items-center space-y-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#E5E7EB] bg-[#FAFBFC] text-[#2563EB]">
              <MapPin className="h-6 w-6" />
            </div>
            <h3 className="font-serif text-lg font-semibold text-[#111827]">
              Select a Station or Location
            </h3>
            <p className="text-sm text-[#6B7280]">
              Choose a monitoring station on the Overview page (or search a city) to generate tailored multilingual citizen health advisories.
            </p>
            <Link
              href="/dashboard"
              className="rounded-full bg-[#0F172A] px-5 py-2 text-xs font-semibold text-white hover:bg-[#2563EB]"
            >
              Go to Overview
            </Link>
          </div>
        </div>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <AdvisoryCard />
            <HealthRiskCard />
          </div>

          <LanguageSelector />
        </>
      )}
    </div>
  );
}
