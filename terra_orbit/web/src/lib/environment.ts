export interface ClimatePoint {
  dateIso: string;
  rainMm: number | null;
  tempMean: number | null;
  tempMin: number | null;
  tempMax: number | null;
  solarRadiation: number | null;
  hasMissingData: boolean;
}
export interface ClimateData {
  provider: string;
  periodDays: number;
  validDaysCount: number;
  missingDaysCount: number;
  summary: {
    totalRainMm: number | null;
    maxDrySpellDays: number | null;
    validRainDaysCount: number;
    periodDays: number;
  };
  series: ClimatePoint[];
}
export interface SoilData {
  provider: string;
  asOf: string;
  soilMoistureM3M3: number;
  surfaceTempC: number;
  depthCm: string;
  /** Pluie prévue par jour, à partir d'aujourd'hui. */
  forecast?: ForecastDay[];
}
export interface ForecastDay { dateIso: string; rainMm: number | null; }
/** Humidité de la zone racinaire (0–100 cm), NASA SMAP L4 : modèle qui assimile le satellite, maille de 9 km. */
export interface RootZoneData {
  provider: string;
  dateIso: string;
  rootZoneM3M3: number;
  surfaceM3M3: number;
  /** Point de flétrissement du modèle SMAP. */
  wiltingPointM3M3: number;
  /** Eau au-dessus du point de flétrissement sur un mètre (mm). */
  availableMm: number;
}
/** Propriétés du lieu ; null si la source n'a rien donné. */
export interface SiteData {
  /** Pente moyenne, NASA SRTM. */
  slopeDeg: number | null;
  /** Eau utile du premier mètre de sol (mm), SoilGrids. */
  soilReserveMm: number | null;
  /** Indice de végétation, NASA MODIS. */
  ndvi: { value: number; dateIso: string } | null;
}
/** Pluie de chaque jour (mm), du 1er janvier de firstYear au 31 décembre de lastYear. */
export interface RainHistoryData {
  provider: string;
  firstYear: number;
  lastYear: number;
  dailyMm: (number | null)[];
}
export interface SoilInputs { moisture: number; temperature: number; ndvi: number; }
export type RemoteData<T> =
  | { status: "loading"; data?: never; error?: never }
  | { status: "ready"; data: T; error?: never }
  | { status: "error"; data?: never; error: string };
