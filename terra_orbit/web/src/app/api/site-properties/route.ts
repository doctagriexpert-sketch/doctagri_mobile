import { NextRequest, NextResponse } from "next/server";
import type { SiteData } from "@/lib/environment";
export const dynamic = "force-dynamic";

const DAY_MS = 86400000;
/** Lecture JSON ; le cache sert une valeur ancienne sans risque : sol et relief ne changent pas. */
async function getJson(url: string, days: number) {
  const response = await fetch(url, {
    headers: { Accept: "application/json" }, next: { revalidate: days * 86400 }, signal: AbortSignal.timeout(14000),
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
const round = (value: number, digits: number) => Number(value.toFixed(digits));

/** Pente moyenne sur environ 500 m : SRTM au pas de 90 m, lissé 3 × 3 car le relief radar est bruité. */
async function readSlope(lat: number, lon: number): Promise<number> {
  const size = 9, step = 90;
  const lonMetres = 111320 * Math.cos((lat * Math.PI) / 180);
  const points: string[] = [];
  for (let i = 0; i < size; i++) for (let j = 0; j < size; j++) {
    points.push(`${(lat + ((4 - i) * step) / 110574).toFixed(6)},${(lon + ((j - 4) * step) / lonMetres).toFixed(6)}`);
  }
  const { results } = await getJson(`https://api.opentopodata.org/v1/srtm30m?locations=${points.join("|")}`, 30);
  const z: number[] = results.map((r: { elevation: unknown }) => r.elevation);
  if (z.length !== size * size || z.some((value) => typeof value !== "number" || !Number.isFinite(value))) {
    throw new Error("relief incomplet");
  }
  const smooth = (i: number, j: number) => {
    let sum = 0;
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) sum += z[(i + a) * size + j + b];
    return sum / 9;
  };
  let total = 0, cells = 0;
  for (let i = 2; i < size - 2; i++) for (let j = 2; j < size - 2; j++) {
    const east = (smooth(i, j + 1) - smooth(i, j - 1)) / (2 * step);
    const north = (smooth(i - 1, j) - smooth(i + 1, j)) / (2 * step);
    total += (Math.atan(Math.hypot(east, north)) * 180) / Math.PI;
    cells++;
  }
  return round(total / cells, 1);
}

const LAYERS: [string, number][] = [["0-5cm", 50], ["5-15cm", 100], ["15-30cm", 150], ["30-60cm", 300], ["60-100cm", 400]];
/** Eau utile du premier mètre (mm) : capacité au champ moins point de flétrissement, hors cailloux. */
async function readReserveAt(lat: number, lon: number): Promise<number> {
  const query = [...["wv0033", "wv1500", "cfvo"].map((p) => `property=${p}`), ...LAYERS.map(([d]) => `depth=${d}`)].join("&");
  const { properties } = await getJson(
    `https://rest.isric.org/soilgrids/v2.0/properties/query?lat=${lat}&lon=${lon}&${query}&value=mean`, 30);
  const at = (name: string, depth: string): number => {
    const value = properties.layers.find((l: any) => l.name === name)?.depths.find((d: any) => d.label === depth)?.values?.mean;
    if (typeof value !== "number") throw new Error("sol non cartographié");
    return value / 1000;
  };
  const reserve = LAYERS.reduce((sum, [depth, thickness]) =>
    sum + (at("wv0033", depth) - at("wv1500", depth)) * thickness * (1 - at("cfvo", depth)), 0);
  if (!Number.isFinite(reserve) || reserve < 10 || reserve > 400) throw new Error("réserve improbable");
  return Math.round(reserve);
}
async function readReserve(lat: number, lon: number): Promise<number> {
  try {
    return await readReserveAt(lat, lon);
  } catch {
    // SoilGrids ne cartographie pas les villes : champs les plus proches, à environ 2 km.
    return Promise.any([0.02, -0.02].map((shift) => readReserveAt(lat + shift, lon)));
  }
}

/** NDVI moyen dans un rayon d'environ 1 km, sur la composition de 16 jours utilisable la plus récente. */
async function readNdvi(lat: number, lon: number): Promise<NonNullable<SiteData["ndvi"]>> {
  const modisDate = (time: number) => {
    const year = new Date(time).getUTCFullYear();
    return `A${year}${String(Math.floor((time - Date.UTC(year, 0, 1)) / DAY_MS) + 1).padStart(3, "0")}`;
  };
  const oldest = Date.now() - 75 * DAY_MS;
  const band = (name: string) => getJson(
    `https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset?latitude=${lat}&longitude=${lon}&startDate=${modisDate(oldest)}` +
    `&endDate=${modisDate(Date.now())}&kmAboveBelow=1&kmLeftRight=1&band=250m_16_days_${name}`, 1);
  const [values, reliability] = await Promise.all([band("NDVI"), band("pixel_reliability")]);
  const dates = [...values.subset].sort((a: any, b: any) => b.calendar_date.localeCompare(a.calendar_date));
  for (const { calendar_date: dateIso, data } of dates) {
    const flags = reliability.subset.find((r: any) => r.calendar_date === dateIso)?.data;
    if (!flags || Date.parse(dateIso) < oldest) continue;
    // 0 : fiable, 1 : utilisable ; 2 et 3 : neige ou nuages.
    const usable = data.filter((v: number, i: number) => (flags[i] === 0 || flags[i] === 1) && v >= -2000 && v <= 10000);
    if (usable.length >= data.length / 4) {
      return { value: round(usable.reduce((a: number, b: number) => a + b, 0) / usable.length / 10000, 2), dateIso };
    }
  }
  throw new Error("aucune image utilisable");
}

export async function GET(request: NextRequest) {
  const lat = Number(request.nextUrl.searchParams.get("lat"));
  const lon = Number(request.nextUrl.searchParams.get("lon"));
  if (!request.nextUrl.searchParams.has("lat") || !request.nextUrl.searchParams.has("lon") ||
      !Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
    return NextResponse.json({ error: "Coordonnées invalides" }, { status: 400 });
  }
  // Chaque source est indépendante ; au-delà de 15 s la page ne doit plus attendre.
  const value = <T,>(promise: Promise<T>) => Promise.race([
    promise.catch(() => null), new Promise<null>((resolve) => setTimeout(() => resolve(null), 15000).unref?.()),
  ]);
  const [slopeDeg, soilReserveMm, ndvi] = await Promise.all([
    value(readSlope(lat, lon)), value(readReserve(lat, lon)), value(readNdvi(lat, lon)),
  ]);
  if (slopeDeg === null && soilReserveMm === null && ndvi === null) {
    return NextResponse.json({ error: "Relief, sol et végétation indisponibles" }, { status: 502 });
  }
  const result: SiteData = { slopeDeg, soilReserveMm, ndvi };
  return NextResponse.json(result);
}
