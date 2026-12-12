import { NextRequest, NextResponse } from "next/server";
import type { RainHistoryData } from "@/lib/environment";
export const dynamic = "force-dynamic";

const YEARS = 20;
const MIN_COMPLETE_YEARS = 10;

export async function GET(request: NextRequest) {
  const lat = Number(request.nextUrl.searchParams.get("lat"));
  const lon = Number(request.nextUrl.searchParams.get("lon"));
  if (!request.nextUrl.searchParams.has("lat") || !request.nextUrl.searchParams.has("lon") ||
      !Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
    return NextResponse.json({ error: "Coordonnées invalides" }, { status: 400 });
  }
  // Dernière année complète ; les premiers mois de l'année, la précédente peut ne pas être publiée.
  const now = new Date();
  const lastYear = now.getUTCFullYear() - (now.getUTCMonth() < 3 ? 2 : 1);
  const firstYear = lastYear - YEARS + 1;
  // IMERG : pluie mesurée par satellite, bien plus proche des pluviomètres togolais que PRECTOTCORR
  // pour les jours secs. Sans time-standard=UTC, NASA POWER ne renvoie que des valeurs absentes.
  const url = `https://power.larc.nasa.gov/api/temporal/daily/point?parameters=IMERG_PRECTOT&community=AG&longitude=${lon}&latitude=${lat}&start=${firstYear}0101&end=${lastYear}1231&time-standard=UTC&format=JSON`;
  try {
    // Années closes : une réponse ancienne du cache reste exacte.
    const response = await fetch(url, { next: { revalidate: 30 * 86400 }, signal: AbortSignal.timeout(18000) });
    if (!response.ok) throw new Error(`NASA POWER : HTTP ${response.status}`);
    const values = (await response.json()).properties?.parameter?.IMERG_PRECTOT ?? {};
    const dailyMm: (number | null)[] = [];
    let completeYears = 0;
    for (let year = firstYear; year <= lastYear; year++) {
      let complete = true;
      for (let day = Date.UTC(year, 0, 1); day < Date.UTC(year + 1, 0, 1); day += 86400000) {
        const value = values[new Date(day).toISOString().slice(0, 10).replaceAll("-", "")];
        const valid = typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 500;
        if (!valid) complete = false;
        dailyMm.push(valid ? value : null);
      }
      if (complete) completeYears++;
    }
    if (completeYears < MIN_COMPLETE_YEARS) throw new Error("NASA POWER : historique de pluie insuffisant");
    const result: RainHistoryData = {
      provider: "NASA IMERG via NASA POWER — pluie satellite journalière (IMERG_PRECTOT)", firstYear, lastYear, dailyMm,
    };
    return NextResponse.json(result);
  } catch (error) {
    return NextResponse.json({ error: error instanceof Error ? error.message : "Historique NASA indisponible" }, { status: 502 });
  }
}
