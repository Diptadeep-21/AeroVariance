export interface Station {
  station: string;
  city?: string;
  latitude?: number | null;
  longitude?: number | null;
  active: boolean;
}
