import { NextRequest, NextResponse } from "next/server";
import type { RootZoneData } from "@/lib/environment";
export const dynamic = "force-dynamic";

// SMAP L4 version 8 : humidité toutes les 3 h, maille EASE-Grid 2.0 de 9 km, environ 3 jours de retard.
const GEOPHYSICAL = "C3480440870-NSIDC_CPRD";
const CONSTANTS = "C3480441264-NSIDC_CPRD";
const CONSTANTS_GRANULE = "SMAP_L4_SM_lmc_00000000T000000_Vv8013_001.h5_sdu93G0W";
const MAX_AGE_DAYS = 10;
const ROOT_ZONE_MM = 1000; // zone racinaire SMAP : 0–100 cm

/** Ligne et colonne de la grille EASE-Grid 2.0 globale à 9 km (projection cylindrique équivalente, WGS 84). */
function easeGrid9km(lat: number, lon: number): [number, number] {
  const a = 6378137, e = 0.0818191908426215, cell = 9008.055210146;
  const k0 = Math.cos(Math.PI / 6) / Math.sqrt(1 - e * e * Math.sin(Math.PI / 6) ** 2);
  const s = Math.sin((lat * Math.PI) / 180);
  const q = (1 - e * e) * (s / (1 - e * e * s * s) - Math.log((1 - e * s) / (1 + e * s)) / (2 * e));
  const x = a * k0 * (lon * Math.PI) / 180, y = (a * q) / (2 * k0);
  return [Math.floor((7314540.830638 - y) / cell), Math.floor((x + 17367530.44516138) / cell)];
}

/**
 * Lit des variables au pixel voulu par OPeNDAP, sans télécharger le fichier entier.
 * Un seul pixel revient vide en CSV : on lit le carré 3 × 3 et on garde le centre.
 */
async function readPixel(collection: string, granule: string, variables: string[], row: number, col: number, token: string) {
  const at = `[${row - 1}:1:${row + 1}][${col - 1}:1:${col + 1}]`;
  const url = `https://opendap.earthdata.nasa.gov/collections/${collection}/granules/${granule}.dap.csv` +
    `?dap4.ce=${encodeURIComponent(variables.map((v) => v + at).join(";"))}`;
  const response = await fetch(url, {
    headers: { Authorization: `Bearer ${token}` }, cache: "no-store", signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) throw new Error(response.status === 401 ? "Jeton Earthdata refusé ou expiré" : `OPeNDAP HTTP ${response.status}`);
  const text = await response.text();
  return variables.map((name) => {
    const line = text.split("\n").find((l) => l.startsWith(`${name}[1],`));
    const value = Number(line?.split(",")[2]);
    if (!Number.isFinite(value)) throw new Error("Valeur SMAP absente");
    return value;
  });
}

export async function GET(request: NextRequest) {
  const lat = Number(request.nextUrl.searchParams.get("lat"));
  const lon = Number(request.nextUrl.searchParams.get("lon"));
  if (!request.nextUrl.searchParams.has("lat") || !request.nextUrl.searchParams.has("lon") ||
      !Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 85 || Math.abs(lon) > 180) {
    return NextResponse.json({ error: "Coordonnées invalides" }, { status: 400 });
  }
  const token = process.env.EARTHDATA_TOKEN?.trim();
  if (!token) return NextResponse.json({ error: "Jeton Earthdata absent du serveur" }, { status: 503 });

  try {
    // Le catalogue CMR est public : le jeton n'y est pas envoyé.
    const search = await fetch(`https://cmr.earthdata.nasa.gov/search/granules.json?collection_concept_id=${GEOPHYSICAL}` +
      "&sort_key=-start_date&page_size=1", { cache: "no-store", signal: AbortSignal.timeout(10000) });
    if (!search.ok) throw new Error(`CMR HTTP ${search.status}`);
    const granule: string | undefined = (await search.json())?.feed?.entry?.[0]?.title;
    const stamp = granule?.match(/_gph_(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})_/);
    if (!granule || !stamp) throw new Error("Aucun fichier SMAP");
    const dateIso = new Date(`${stamp[1]}-${stamp[2]}-${stamp[3]}T${stamp[4]}:${stamp[5]}:${stamp[6]}Z`).toISOString();
    if (Date.now() - Date.parse(dateIso) > MAX_AGE_DAYS * 86400000) throw new Error("Dernier fichier SMAP trop ancien");

    const [row, col] = easeGrid9km(lat, lon);
    const [[rootZone, surface], [wiltingPoint]] = await Promise.all([
      readPixel(GEOPHYSICAL, granule, ["/Geophysical_Data/sm_rootzone", "/Geophysical_Data/sm_surface"], row, col, token),
      readPixel(CONSTANTS, CONSTANTS_GRANULE, ["/Land-Model-Constants_Data/clsm_wp"], row, col, token),
    ]);
    // -9999 : pas de terre ferme ; au-delà de 0,7 m³/m³ ou d'un point de flétrissement de 0,5 : absurde.
    if (!(rootZone > 0 && rootZone <= 0.7 && surface > 0 && surface <= 0.7 && wiltingPoint > 0 && wiltingPoint < 0.5)) {
      throw new Error("Valeur SMAP hors limites");
    }
    const result: RootZoneData = {
      provider: "NASA SMAP L4",
      dateIso,
      rootZoneM3M3: Number(rootZone.toFixed(3)),
      surfaceM3M3: Number(surface.toFixed(3)),
      wiltingPointM3M3: Number(wiltingPoint.toFixed(3)),
      availableMm: Math.round(Math.max(0, rootZone - wiltingPoint) * ROOT_ZONE_MM),
    };
    return NextResponse.json(result);
  } catch (error) {
    // Le message ne contient jamais le jeton.
    return NextResponse.json({ error: error instanceof Error ? error.message : "SMAP indisponible" }, { status: 502 });
  }
}
