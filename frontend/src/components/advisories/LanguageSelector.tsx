"use client";

import { useState } from "react";
import { Globe, Download, Share2, Clock, Loader2, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useAQIStore } from "@/store/useAQIStore";

export default function LanguageSelector() {
  const language = useAQIStore((state) => state.language);
  const setLanguage = useAQIStore((state) => state.setLanguage);
  const loading = useAQIStore((state) => state.loading);
  const dashboard = useAQIStore((state) => state.dashboard);
  const t = useAQIStore((state) => state.translations);
  const [copied, setCopied] = useState(false);
  const [translating, setTranslating] = useState(false);

  const buildReportText = () => {
    const station = dashboard?.station || "Selected Station";
    const aqi = dashboard?.forecast?.predicted_aqi?.toFixed(0) ?? "--";
    const cat = t.forecastCategory || dashboard?.forecast?.category || "Moderate";
    const risk = t.advisoryRisk || dashboard?.advisory?.risk || "Medium";
    const msg = t.advisoryMessage || dashboard?.advisory?.message || "";
    return [
      `AeroVariance Citizen Health Advisory`,
      `Station: ${station}`,
      `Predicted AQI: ${aqi} (${cat})`,
      `Risk Level: ${risk}`,
      `Recommendation: ${msg}`,
      `Generated: ${new Date().toLocaleString()}`,
    ].join("\n");
  };

  const handleDownload = () => {
    const text = buildReportText();
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aerovariance-advisory-${language}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleShare = async () => {
    const text = buildReportText();
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback ignored
    }
  };

  return (
    <div className="rounded-2xl border border-[#E5E7EB] bg-white p-6 shadow-none space-y-6">
      <div>
        <h3 className="font-serif text-xl font-semibold text-[#111827]">
          {t.toolkit ?? "Citizen Toolkit"}
        </h3>
        <p className="mt-1 text-sm text-[#6B7280]">
          {t.toolkitDescription ?? "Choose your preferred language and export or share health advisories."}
        </p>
      </div>

      <div className="space-y-2">
        <label className="text-xs font-medium uppercase tracking-[0.14em] text-[#6B7280]">
          {t.language ?? "Preferred Language"}
        </label>
        <Select
          value={language}
          onValueChange={async (value) => {
            if (!value) return;
            setTranslating(true);
            try {
              await setLanguage(value);
            } finally {
              setTranslating(false);
            }
          }}
        >
          <SelectTrigger className="w-full rounded-xl border-[#E5E7EB] bg-[#FAFBFC]" disabled={loading || translating}>
            <Globe className="mr-2 h-4 w-4 text-[#2563EB]" />
            <SelectValue />
            {(loading || translating) && <Loader2 className="ml-auto h-4 w-4 animate-spin text-[#2563EB]" />}
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="en">English</SelectItem>
            <SelectItem value="hi">हिन्दी (Hindi)</SelectItem>
            <SelectItem value="bn">বাংলা (Bengali)</SelectItem>
            <SelectItem value="ta">தமிழ் (Tamil)</SelectItem>
            <SelectItem value="kn">ಕನ್ನಡ (Kannada)</SelectItem>
            <SelectItem value="mr">मराठी (Marathi)</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Button
          variant="outline"
          onClick={handleDownload}
          disabled={!dashboard}
          className="justify-start rounded-full border-[#E5E7EB] bg-white text-[#111827] hover:bg-[#FAFBFC]"
        >
          <Download className="mr-2 h-4 w-4 text-[#2563EB]" />
          {t.download ?? "Download Advisory"}
        </Button>

        <Button
          variant="outline"
          onClick={handleShare}
          disabled={!dashboard}
          className="justify-start rounded-full border-[#E5E7EB] bg-white text-[#111827] hover:bg-[#FAFBFC]"
        >
          {copied ? (
            <Check className="mr-2 h-4 w-4 text-emerald-600" />
          ) : (
            <Share2 className="mr-2 h-4 w-4 text-[#2563EB]" />
          )}
          {copied ? "Copied to Clipboard" : (t.share ?? "Share Advisory")}
        </Button>
      </div>

      <div className="flex items-center gap-2 rounded-xl border border-[#E5E7EB] bg-[#FAFBFC] p-3.5 text-xs text-[#6B7280]">
        <Clock className="h-4 w-4 text-[#2563EB]" />
        <span>{t.lastUpdated ?? "Last Updated"}:</span>
        <span className="font-medium text-[#111827]">
          {dashboard?.latest_prediction?.timestamp
            ? new Date(dashboard.latest_prediction.timestamp).toLocaleString()
            : "Live Feed"}
        </span>
      </div>
    </div>
  );
}
