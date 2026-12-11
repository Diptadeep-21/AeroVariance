"use client";

import { useState } from "react";
import PageHeader from "@/components/layout/PageHeader";
import MetricCard from "@/components/common/MetricCard";
import AQITrendChart, { AQITrendPoint } from "@/components/charts/AQITrendChart";
import SHAPChart from "@/components/charts/SHAPChart";
import PredictionInsights from "@/components/dashboard/PredictionInsights";
import PredictionHistory from "@/components/dashboard/PredictionHistory";
import { useAnalytics } from "@/hooks/useAnalytics";
import {
  CloudSun,
  ShieldAlert,
  MapPin,
  Wind,
  Building2,
  Activity,
  ArrowRight,
  Cpu,
  Globe,
  Thermometer,
  Droplets,
  Gauge,
  RefreshCw,
  AlertTriangle,
  Eye,
} from "lucide-react";
import { useAQIStore } from "@/store/useAQIStore";
import { useDashboardData } from "@/hooks/useDashboardData";

export default function MonitoringDashboard() {
  const {
    stationDashboard,
    loading,
    error,
    selectedStation,
    stations,
    setStation,
    loadDashboard,
  } = useAQIStore();

  const [networkTab, setNetworkTab] = useState<"all" | "wbpcb" | "cities">("all");
  const { analytics, metrics } = useAnalytics();
  useDashboardData();

  // Overview Page when no station is selected
  if (!selectedStation) {
    const activeStations = stations.filter((s) => s.active);
    const filteredStations = activeStations.filter((s) => {
      if (networkTab === "wbpcb") return s.station.includes("WBPCB");
      if (networkTab === "cities") return !s.station.includes("WBPCB");
      return true;
    });

    return (
      <div className="space-y-8">
        <PageHeader
          title="Air Intelligence Overview"
          description="National monitoring station network, real-time air quality metrics, and global location search."
        />

        {error && (
          <div className="flex items-center justify-between rounded-2xl border border-amber-200 bg-amber-50 px-5 py-3.5 text-sm text-amber-800">
            <div className="flex items-center gap-2.5">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
            <button
              onClick={() => useAQIStore.getState().loadStations()}
              className="rounded-full bg-amber-900 px-3.5 py-1 text-xs font-semibold text-white hover:bg-amber-800"
            >
              Retry
            </button>
          </div>
        )}

        {/* Overview KPI Cards */}
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            title="Tracked Stations"
            value={activeStations.length || 12}
            subtitle="Registered Ambient Stations"
            icon={<Building2 className="h-5 w-5 text-[#2563EB]" />}
          />

          <MetricCard
            title="Network Status"
            value="Active"
            subtitle="Live 48h Telemetry Ingestion"
            badge="Synchronized"
            icon={<Activity className="h-5 w-5 text-[#2563EB]" />}
          />

          <MetricCard
            title="AI Model Pipeline"
            value="Delta XGB"
            subtitle="Scale-Invariant + TreeSHAP"
            badge="24h Forecasts"
            icon={<Cpu className="h-5 w-5 text-[#2563EB]" />}
          />

          <MetricCard
            title="Global Search"
            value="100,000+"
            subtitle="Global Cities Coverage"
            badge="Global AI"
            icon={<Globe className="h-5 w-5 text-[#2563EB]" />}
          />
        </div>

        {/* Station Selection Grid */}
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-6 shadow-none">
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="font-serif text-xl font-semibold text-[#111827]">
                Monitoring Station Network
              </h3>
              <p className="text-sm text-[#6B7280]">
                Select any station or metro hub to inspect live pollutants, weather, 24h AI forecasts, and TreeSHAP drivers.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {(
                [
                  { id: "all", label: `All (${activeStations.length})` },
                  { id: "wbpcb", label: "Kolkata WBPCB" },
                  { id: "cities", label: "Metro Hubs" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setNetworkTab(tab.id)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                    networkTab === tab.id
                      ? "bg-[#0F172A] text-white"
                      : "bg-[#FAFBFC] text-[#6B7280] border border-[#E5E7EB] hover:text-[#111827]"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {filteredStations.map((st) => {
              const isWbpcb = st.station.includes("WBPCB");
              const displayName = st.station
                .replace(", Kolkata - WBPCB", "")
                .replace("Victoria", "Victoria Memorial");

              return (
                <div
                  key={st.station}
                  onClick={() => setStation(st.station)}
                  className="group cursor-pointer rounded-2xl border border-[#E5E7EB] bg-white p-5 transition-all duration-200 hover:border-[#2563EB] hover:shadow-xs flex flex-col justify-between"
                >
                  <div className="space-y-3">
                    <div className="flex items-start justify-between">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#FAFBFC] border border-[#E5E7EB] text-[#2563EB]">
                        <MapPin className="h-5 w-5" />
                      </div>
                      <span className="rounded-full bg-[#DCFCE7] px-3 py-1 text-xs font-semibold text-[#15803D]">
                        {isWbpcb ? "WBPCB Station" : "Metro Hub"}
                      </span>
                    </div>

                    <div>
                      <h4 className="font-serif text-lg font-bold text-[#111827] group-hover:text-[#2563EB] transition-colors">
                        {displayName}
                      </h4>
                      <p className="text-xs text-[#6B7280] mt-0.5">
                        {st.city ? `${st.city} • Continuous Telemetry` : "Ambient Air Quality Station"}
                      </p>
                    </div>
                  </div>

                  <div className="mt-6 flex items-center justify-between border-t border-[#E5E7EB] pt-4">
                    <span className="text-xs font-medium text-[#6B7280]">Live + 24h AI</span>
                    <button className="flex items-center gap-1.5 rounded-full bg-[#0F172A] px-4 py-1.5 text-xs font-medium text-white transition-all group-hover:bg-[#2563EB]">
                      Analyze
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  const latest = stationDashboard?.latest_reading;
  const forecast = stationDashboard?.forecast;
  const forecast24h = stationDashboard?.forecast_24h ?? [];
  const latestPrediction = stationDashboard?.latest_prediction;
  const weather = latest?.weather;

  const readings = [...(analytics?.sensor_readings ?? [])].sort(
    (a, b) =>
      new Date((a as any).timestamp ?? (a as any).datetimeLocal).getTime() -
      new Date((b as any).timestamp ?? (b as any).datetimeLocal).getTime()
  );

  // Merge recent 24h observed readings + future 24h AI trajectory on one continuous chart
  const historicalPoints: AQITrendPoint[] = readings.slice(-24).map((reading, index, arr) => {
    const ts = (reading as any).timestamp ?? (reading as any).datetimeLocal;
    const val = (reading as any).AQI ?? (reading as any).aqi ?? 0;
    return {
      label: new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      actual: Math.round(val * 10) / 10,
      forecast: index === arr.length - 1 ? Math.round(val * 10) / 10 : null,
    };
  });

  const futurePoints: AQITrendPoint[] = forecast24h.map((pt) => ({
    label: pt.label,
    actual: null,
    forecast: pt.predicted_aqi,
  }));

  const trendData: AQITrendPoint[] = [...historicalPoints, ...futurePoints];

  const currentAqi = (latest as any)?.AQI ?? latest?.aqi ?? "--";
  const lastUpdatedStr = latest?.timestamp
    ? new Date(latest.timestamp).toLocaleString([], {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "Live";

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <PageHeader
          title={selectedStation.replace(", Kolkata - WBPCB", "").replace("Victoria", "Victoria Memorial")}
          description={`Live ambient monitoring, atmospheric weather telemetry, 24h AI forecast & TreeSHAP explainability.`}
        />

        <div className="flex items-center gap-3">
          <span className="rounded-full border border-[#E5E7EB] bg-white px-3.5 py-1.5 text-xs font-medium text-[#6B7280]">
            Synced: <strong className="text-[#111827]">{lastUpdatedStr}</strong>
          </span>
          <button
            onClick={() => loadDashboard()}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#0F172A] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#2563EB] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center justify-between rounded-2xl border border-red-200 bg-red-50 px-5 py-3.5 text-sm text-red-700">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => loadDashboard()}
            className="rounded-full bg-red-700 px-3.5 py-1 text-xs font-semibold text-white hover:bg-red-800"
          >
            Retry
          </button>
        </div>
      )}

      {/* Primary 4-Up Metric Grid */}
      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="Current AQI"
          value={loading ? "--" : currentAqi}
          subtitle={
            latest?.dominant_pollutant
              ? `Dominant: ${latest.dominant_pollutant.toUpperCase()}`
              : "CPCB Live Index"
          }
          badge={latest?.category ?? "Normal"}
          icon={<Wind className="h-5 w-5 text-[#2563EB]" />}
          loading={loading}
        />

        <MetricCard
          title="Next-Hour Forecast"
          value={loading ? "--" : forecast?.predicted_aqi ? forecast.predicted_aqi.toFixed(0) : "--"}
          subtitle={
            forecast?.confidence
              ? `Confidence: ${(forecast.confidence * 100).toFixed(0)}%`
              : "Delta XGBoost AI"
          }
          badge={forecast?.category ?? "AI Predicted"}
          icon={<CloudSun className="h-5 w-5 text-[#2563EB]" />}
          loading={loading}
        />

        <MetricCard
          title="PM2.5"
          value={loading ? "--" : latest?.pm25 !== undefined && latest?.pm25 !== null ? `${latest.pm25} µg/m³` : "--"}
          subtitle="Fine Particulate (Limit: 60)"
          loading={loading}
        />

        <MetricCard
          title="PM10"
          value={loading ? "--" : latest?.pm10 !== undefined && latest?.pm10 !== null ? `${latest.pm10} µg/m³` : "--"}
          subtitle="Coarse Particulate (Limit: 100)"
          loading={loading}
        />
      </div>

      {/* Live Weather & Criteria Pollutants Strip */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Live Weather Conditions */}
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-5 lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="font-serif text-base font-semibold text-[#111827]">
                Meteorological Telemetry
              </h3>
              <p className="text-xs text-[#6B7280]">
                {weather?.description ? `Condition: ${weather.description}` : "Live boundary-layer parameters"}
              </p>
            </div>
            {weather?.condition && (
              <span className="rounded-full bg-[#EFF6FF] px-3 py-1 text-xs font-semibold text-[#2563EB]">
                {weather.condition}
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <div className="flex items-center gap-1.5 text-xs text-[#6B7280]">
                <Thermometer className="h-3.5 w-3.5 text-[#2563EB]" />
                Temp
              </div>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {weather?.temperature !== undefined && weather?.temperature !== null
                  ? `${weather.temperature}°C`
                  : "--"}
              </p>
            </div>

            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <div className="flex items-center gap-1.5 text-xs text-[#6B7280]">
                <Droplets className="h-3.5 w-3.5 text-[#2563EB]" />
                Humidity
              </div>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {weather?.humidity !== undefined && weather?.humidity !== null
                  ? `${weather.humidity}%`
                  : "--"}
              </p>
            </div>

            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <div className="flex items-center gap-1.5 text-xs text-[#6B7280]">
                <Wind className="h-3.5 w-3.5 text-[#2563EB]" />
                Wind
              </div>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {weather?.wind_speed !== undefined && weather?.wind_speed !== null
                  ? `${weather.wind_speed} m/s`
                  : "--"}
              </p>
            </div>

            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <div className="flex items-center gap-1.5 text-xs text-[#6B7280]">
                {weather?.visibility_km !== undefined && weather?.visibility_km !== null ? (
                  <Eye className="h-3.5 w-3.5 text-[#2563EB]" />
                ) : (
                  <Gauge className="h-3.5 w-3.5 text-[#2563EB]" />
                )}
                {weather?.visibility_km !== undefined && weather?.visibility_km !== null ? "Visibility" : "Pressure"}
              </div>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {weather?.visibility_km !== undefined && weather?.visibility_km !== null
                  ? `${weather.visibility_km} km`
                  : weather?.pressure
                  ? `${weather.pressure} hPa`
                  : "--"}
              </p>
            </div>
          </div>
        </div>

        {/* Gaseous Pollutants */}
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-5 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="font-serif text-base font-semibold text-[#111827]">
                Criteria Pollutant Concentrations
              </h3>
              <p className="text-xs text-[#6B7280]">
                Real-time CPCB trace gas measurements (µg/m³)
              </p>
            </div>
            <span className="rounded-full bg-[#FAFBFC] border border-[#E5E7EB] px-3 py-1 text-xs font-medium text-[#6B7280]">
              Risk: <strong className="text-[#111827]">{stationDashboard?.advisory?.risk ?? "Normal"}</strong>
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <p className="text-xs font-medium text-[#6B7280]">NO₂</p>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {latest?.no2 !== undefined && latest?.no2 !== null ? `${latest.no2}` : "--"}
              </p>
              <p className="text-[11px] text-[#6B7280]">µg/m³</p>
            </div>

            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <p className="text-xs font-medium text-[#6B7280]">SO₂</p>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {latest?.so2 !== undefined && latest?.so2 !== null ? `${latest.so2}` : "--"}
              </p>
              <p className="text-[11px] text-[#6B7280]">µg/m³</p>
            </div>

            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <p className="text-xs font-medium text-[#6B7280]">O₃</p>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {latest?.o3 !== undefined && latest?.o3 !== null ? `${latest.o3}` : "--"}
              </p>
              <p className="text-[11px] text-[#6B7280]">µg/m³</p>
            </div>

            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3">
              <p className="text-xs font-medium text-[#6B7280]">CO</p>
              <p className="mt-1 font-numeric text-lg font-bold text-[#111827]">
                {latest?.co !== undefined && latest?.co !== null ? `${latest.co}` : "--"}
              </p>
              <p className="text-[11px] text-[#6B7280]">µg/m³</p>
            </div>
          </div>
        </div>
      </div>

      {/* 8/4 Split Row: AQITrendChart (24h actual + 24h forecast) + SHAPChart */}
      <div className="grid gap-6 xl:grid-cols-12">
        <div className="xl:col-span-8">
          <AQITrendChart data={trendData} />
        </div>

        <div className="xl:col-span-4">
          <SHAPChart data={metrics?.top_features ?? []} />
        </div>
      </div>

      {/* Full-width Insights & History */}
      <PredictionInsights data={latestPrediction ?? null} />

      <PredictionHistory history={analytics?.evaluations ?? []} />
    </div>
  );
}
