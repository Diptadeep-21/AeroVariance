import { api } from "@/lib/api";
import { WBPCB_STATIONS } from "@/lib/constants";
import type { Station } from "@/types/station";

export async function getStations(): Promise<Station[]> {
  try {
    const { data } = await api.get<Station[]>("/stations");
    if (Array.isArray(data) && data.length > 0) {
      return data;
    }
  } catch (err) {
    console.warn("Falling back to static station registry:", err);
  }

  return WBPCB_STATIONS.map((s) => ({
    station: s.id,
    city: "Kolkata",
    active: true,
  }));
}
