import type { AttributionResponse } from "./attribution";
import type { AdvisoryResponse } from "./advisory";

export interface WeatherTelemetry {
  temperature?: number | null;
  feels_like?: number | null;
  humidity?: number | null;
  pressure?: number | null;
  wind_speed?: number | null;
  wind_deg?: number | null;
  visibility_km?: number | null;
  condition?: string | null;
  description?: string | null;
}

export interface StationLatestReading {
  station: string;
  timestamp: string;
  aqi: number;
  category: string;
  dominant_pollutant?: string | null;
  pm25: number;
  pm10: number;
  co: number;
  no2: number;
  so2: number;
  o3: number;
  weather?: WeatherTelemetry | null;
}

export interface StationForecast {
  station: string;
  timestamp: string;
  predicted_aqi: number;
  category: string;
  confidence: number;
  model_version: string;
}

export interface Forecast24hPoint {
  horizon_hours: number;
  timestamp: string;
  label: string;
  predicted_aqi: number;
  category: string;
  confidence: number;
  lower_bound: number;
  upper_bound: number;
}

export interface StationDashboardResponse {
  station: string;
  latest_reading: StationLatestReading | null;
  forecast: StationForecast | null;
  forecast_24h?: Forecast24hPoint[];
  latest_prediction: AttributionResponse | null;
  advisory: AdvisoryResponse | null;
}
