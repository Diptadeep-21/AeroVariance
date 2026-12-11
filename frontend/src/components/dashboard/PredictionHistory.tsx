"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export interface PredictionHistoryItem {
  timestamp: string;
  predicted_aqi: number;
  actual_aqi: number;
  absolute_error: number;
}

interface PredictionHistoryProps {
  history?: PredictionHistoryItem[];
}

export default function PredictionHistory({
  history = [],
}: PredictionHistoryProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Prediction History</CardTitle>
        <CardDescription>
          Walk-forward 1-hour validation against recent station observations
        </CardDescription>
      </CardHeader>

      <CardContent className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="border-b">
            <tr className="text-left text-xs uppercase tracking-wider text-[#6B7280]">
              <th className="py-2.5">Time</th>
              <th>Actual</th>
              <th>Predicted</th>
              <th>Abs Error</th>
              <th>Status</th>
            </tr>
          </thead>

          <tbody>
            {history.length === 0 ? (
              <tr>
                <td
                  colSpan={5}
                  className="py-6 text-center text-muted-foreground"
                >
                  No prediction history available.
                </td>
              </tr>
            ) : (
              history.map((item, idx) => {
                const accurate = item.absolute_error <= 15;
                return (
                  <tr
                    key={`${item.timestamp}-${idx}`}
                    className="border-b last:border-0 hover:bg-[#FAFBFC]"
                  >
                    <td className="py-2.5 text-[#111827]">
                      {new Date(item.timestamp).toLocaleString([], {
                        month: "short",
                        day: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </td>
                    <td className="font-medium">{item.actual_aqi}</td>
                    <td className="font-medium text-[#2563EB]">{item.predicted_aqi}</td>
                    <td>{item.absolute_error}</td>
                    <td>
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          accurate
                            ? "bg-[#DCFCE7] text-[#15803D]"
                            : "bg-[#FEF3C7] text-[#B45309]"
                        }`}
                      >
                        {accurate ? "Accurate" : "Variance"}
                      </span>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}
