import { TOGO_REGIONS } from "@/data/togoData";
import type { ClimateData, ForecastDay } from "./environment";

/** Sous ce seuil de pluie, un jour est compté comme sec (même règle que la route NASA POWER). */
const DRY_DAY_MM = 2;
/** Durée à partir de laquelle une séquence sèche est signalée (même règle que le moteur). */
const DRY_SPELL_DAYS = 8;

export interface RainEvidence {
  /** Saison à la date de la dernière observation, selon le calendrier habituel de la région. */
  season: "unknown" | "dry" | "rainy";
  /** Jours secs confirmés jusqu'à la dernière observation ; null si cette date est inconnue. */
  currentDryDays: number | null;
  /** Transmise au moteur : uniquement des jours de saison des pluies, tous renseignés. */
  observation?: { maxDrySpellDays: number; validRainDaysCount: number; periodDays: number };
}

export interface SowingAdvice {
  ready: boolean;
  message: string;
}

/**
 * Une absence de pluie en saison sèche est normale : elle ne dit rien d'une campagne
 * semée aux pluies suivantes. Seuls les jours de la saison des pluies en cours comptent.
 */
export function assessRain(climate: ClimateData | undefined, regionName: string): RainEvidence {
  const series = climate?.series ?? [];
  const rainyMonths = TOGO_REGIONS[regionName]?.moisPluvieux;
  if (!series.length || !rainyMonths) return { season: "unknown", currentDryDays: null };

  let currentDryDays: number | null = null;
  if (series[series.length - 1].rainMm !== null) {
    currentDryDays = 0;
    for (let i = series.length - 1; i >= 0; i--) {
      const rain = series[i].rainMm;
      if (rain === null || rain >= DRY_DAY_MM) break;
      currentDryDays++;
    }
  }

  const isRainy = (dateIso: string) => rainyMonths.includes(Number(dateIso.slice(5, 7)));
  if (!isRainy(series[series.length - 1].dateIso)) return { season: "dry", currentDryDays };

  let start = series.length - 1;
  while (start > 0 && isRainy(series[start - 1].dateIso)) start--;
  const inSeason = series.slice(start);
  // Un jour inconnu empêche de conclure : aucun malus, aucun semis validé.
  if (inSeason.some((day) => day.rainMm === null)) return { season: "rainy", currentDryDays };

  let run = 0;
  let maxDrySpellDays = 0;
  for (const day of inSeason) {
    run = (day.rainMm as number) < DRY_DAY_MM ? run + 1 : 0;
    maxDrySpellDays = Math.max(maxDrySpellDays, run);
  }
  return {
    season: "rainy",
    currentDryDays,
    observation: { maxDrySpellDays, validRainDaysCount: inSeason.length, periodDays: inSeason.length },
  };
}

/** Prévision exploitable : au moins une semaine sans trou. */
function readForecast(forecast: ForecastDay[] | undefined) {
  const gap = (forecast ?? []).findIndex((day) => day.rainMm === null);
  const days = (gap < 0 ? forecast ?? [] : (forecast ?? []).slice(0, gap)).map((day) => day.rainMm as number);
  if (days.length < 7) return null;
  let run = 0;
  let longestDry = 0;
  for (const rain of days) {
    run = rain < DRY_DAY_MM ? run + 1 : 0;
    longestDry = Math.max(longestDry, run);
  }
  return { days: days.length, totalMm: Math.round(days.reduce((sum, rain) => sum + rain, 0)), longestDry };
}

/**
 * Seul verdict de semis de l'application : l'humidité du modèle ne suffit jamais à elle seule.
 * La prévision peut retenir un semis (faux départ), jamais en conseiller un.
 */
export function sowingAdvice(soilThresholdReached: boolean, rain: RainEvidence, forecast?: ForecastDay[]): SowingAdvice {
  const ahead = readForecast(forecast);
  const verdict = currentVerdict(soilThresholdReached, rain);
  if (verdict.ready && ahead && ahead.longestDry >= DRY_SPELL_DAYS) {
    return { ready: false, message:
      `Risque de faux départ : ${ahead.longestDry} jours de suite sans pluie utile sont prévus. Semis à reporter ou à vérifier sur le terrain.` };
  }
  return { ...verdict, message: `${verdict.message} ${ahead
    ? `Pluie prévue : ${ahead.totalMm} mm sur ${ahead.days} jours.` : "Prévision de pluie indisponible."}` };
}

function currentVerdict(soilThresholdReached: boolean, rain: RainEvidence): SowingAdvice {
  const drySpell = rain.currentDryDays !== null && rain.currentDryDays >= DRY_SPELL_DAYS ? rain.currentDryDays : null;
  const conflict = soilThresholdReached && drySpell !== null
    ? ` L’estimation annonce pourtant un sol humide après ${drySpell} jours sans pluie utile : les deux sources se contredisent.`
    : "";
  if (rain.season === "dry") {
    return { ready: false, message: `Hors saison des pluies habituelle : pas de semis sans irrigation.${conflict}` };
  }
  if (drySpell !== null) {
    return { ready: false, message: conflict
      ? `Semis à reporter ou à vérifier sur le terrain.${conflict}`
      : `${drySpell} jours sans pluie utile : semis à reporter ou à vérifier sur le terrain.` };
  }
  if (!soilThresholdReached) {
    return { ready: false, message: "Seuil hydrique insuffisant dans ce scénario. À vérifier sur le terrain." };
  }
  if (!rain.observation) {
    return { ready: false, message: "Pluies récentes mal connues : semis non évalué." };
  }
  return { ready: true, message: "Seuil hydrique atteint dans ce scénario. Semis à confirmer sur le terrain." };
}
