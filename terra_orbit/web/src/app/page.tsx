"use client";

import React, { useState } from "react";
import { useRegionalEnvironment } from "@/lib/useRegionalEnvironment";
import type { SoilInputs } from "@/lib/environment";
import { assessRain, sowingAdvice } from "@/lib/season";
import { MARKET_PRICES, TOGO_REGIONS, TOGO_LOCALITIES, FieldLocation } from "@/data/togoData";
import {
  CropRotationEngine,
  MultiSensorDownscaler,
  DownscalingResult,
  RotationSimulationResult,
  SimulationContext,
  simulateWithContext,
} from "@/lib/simulationEngine";

import { Header } from "@/components/Header";
import { FieldLocationSelector } from "@/components/FieldLocationSelector";
import { VisualMetrics } from "@/components/VisualMetrics";
import { RotationSimulator } from "@/components/RotationSimulator";
import { DownscalingPanel } from "@/components/DownscalingPanel";
import { InstitutionalTab } from "@/components/InstitutionalTab";
import { RuralInclusionTab } from "@/components/RuralInclusionTab";
import { ClimateChart } from "@/components/ClimateChart";

const MODULES = [
  {
    id: "agri" as const,
    farmer: "Plan de Culture",
    expert: "Rotation",
  },
  {
    id: "downscale" as const,
    farmer: "Estimation du sol",
    expert: "Modèle de sol",
  },
  {
    id: "fintech" as const,
    farmer: "Prêt et assurance",
    expert: "Crédit et assurance",
  },
  {
    id: "rural" as const,
    farmer: "Messages",
    expert: "SMS et USSD",
  },
];

const fr = (value: number | undefined) => value?.toLocaleString("fr-FR") ?? "";
const priceMonth = (yearMonth: string) =>
  new Date(`${yearMonth}-01T00:00:00Z`).toLocaleDateString("fr-FR", { month: "long", year: "numeric", timeZone: "UTC" });

export default function HomePage() {
  const [selectedRegion, setSelectedRegion] = useState<string>("Savanes");
  const [currentLocation, setCurrentLocation] = useState<FieldLocation>(() => {
    return (
      TOGO_LOCALITIES.find(
        (l) => l.region === "Savanes" && l.canton?.toLowerCase().includes("dapaong")
      ) ||
      TOGO_LOCALITIES.find((l) => l.region === "Savanes") ||
      TOGO_LOCALITIES[0]
    );
  });
  const [viewMode, setViewMode] = useState<"farmer" | "expert">("farmer");
  const [cropSequence, setCropSequence] = useState<string[]>([
    "Maïs",
    "Soja Biologique",
    "Sorgho",
  ]);
  const [customPrices, setCustomPrices] = useState<Record<string, number>>({});

  const [activeTab, setActiveTab] = useState<
    "agri" | "downscale" | "fintech" | "rural"
  >("agri");

  const currentRegionData = TOGO_REGIONS[selectedRegion] || TOGO_REGIONS["Savanes"];
  const [rainScenario, setRainScenario] = useState<{ region: string; value: number } | null>(null);
  const manualRain = rainScenario?.region === selectedRegion;
  const rainfallMmPerDay = manualRain ? rainScenario.value :
    Number((currentRegionData.pluviometrieAnnuelleMoy / 365).toFixed(2));

  const environment = useRegionalEnvironment(currentLocation.lat, currentLocation.lon);
  const [manualSoil, setManualSoil] = useState<{ region: string; inputs: SoilInputs } | null>(null);
  const manual = manualSoil?.region === selectedRegion;

  // Propriétés du lieu : une valeur absente est remplacée par une hypothèse annoncée à l'écran.
  const site = environment.site.status === "ready" ? environment.site.data : undefined;
  const sitePending = environment.site.status === "loading";
  const slopeDeg = site?.slopeDeg ?? currentLocation.penteDeg;
  const ndvi = site?.ndvi?.value ?? 0.52;
  // NASA SMAP L4 : surface (0–5 cm) pour le lit de semence, zone racinaire pour la réserve de départ.
  // Open-Meteo, qui peut voir un sol humide en pleine saison sèche, ne sert qu'en secours.
  const smap = !manual && environment.rootZone.status === "ready" ? environment.rootZone.data : undefined;
  const smapPending = !manual && environment.rootZone.status === "loading";
  const smapDate = smap ? new Date(smap.dateIso).toLocaleDateString("fr-FR", { timeZone: "UTC" }) : "";
  const moistureSource = manual ? "Saisie manuelle." : smap
    ? `Humidité de surface NASA SMAP L4 (0–5 cm) du ${smapDate}, environ 3 jours de retard ; température de surface du modèle Open-Meteo.`
    : "SMAP indisponible : humidité et température de surface du modèle Open-Meteo (0 à 1 cm), qui peut voir un sol humide en saison sèche.";

  // Only used after explicit user activation; never a provider fallback.
  const defaultSoilInputs: SoilInputs = {
    moisture: selectedRegion === "Savanes" ? 0.16 : selectedRegion === "Kara" ? 0.20 : 0.23,
    temperature: 29.0,
    ndvi,
  };

  const soilInputs: SoilInputs | null = manual
    ? manualSoil.inputs
    : environment.soil.status === "ready"
    ? {
        moisture: smap?.surfaceM3M3 ?? environment.soil.data.soilMoistureM3M3,
        temperature: environment.soil.data.surfaceTempC,
        ndvi,
      }
    : null;

  const downscaleState: DownscalingResult | null = soilInputs && !sitePending && !smapPending ? MultiSensorDownscaler.downscaleSoilMoisture(
    soilInputs.moisture,
    soilInputs.temperature,
    soilInputs.ndvi,
    slopeDeg,
    selectedRegion
  ) : null;

  const handleSelectRegion = (regionName: string) => {
    setManualSoil(null);
    setSelectedRegion(regionName);
    const loc = TOGO_LOCALITIES.find((l) => l.region === regionName) || {
      id: regionName.toLowerCase(),
      name: `Région ${regionName}`,
      locality: TOGO_REGIONS[regionName]?.chefLieu || regionName,
      region: regionName,
      lat: TOGO_REGIONS[regionName]?.lat || 10.86,
      lon: TOGO_REGIONS[regionName]?.lon || 0.20,
      penteDeg: TOGO_REGIONS[regionName]?.penteMoyenneDeg || 2.5,
    };
    setCurrentLocation(loc);
  };

  const handleSelectLocation = (loc: FieldLocation) => {
    setManualSoil(null);
    setCurrentLocation(loc);
    setSelectedRegion(loc.region);
  };

  const handleChangeCrop = (index: number, newCrop: string) => {
    const updated = [...cropSequence];
    updated[index] = newCrop;
    setCropSequence(updated);
  };

  const handleApplyPreset = (presetSequence: string[]) => {
    setCropSequence(presetSequence);
  };

  const handleUpdatePrice = (cropName: string, price: number) => {
    if (Number.isFinite(price) && price > 0 && price <= 5000)
      setCustomPrices((prev) => ({ ...prev, [cropName]: price }));
  };

  const handleResetPrice = (cropName: string) => {
    setCustomPrices((prev) => {
      const next = { ...prev };
      delete next[cropName];
      return next;
    });
  };

  const handleResetAllPrices = () => {
    setCustomPrices({});
  };

  const climate = environment.weather.status === "ready" ? environment.weather.data : undefined;
  const summary = climate?.summary;
  const rain = assessRain(climate, selectedRegion);
  const sowing = downscaleState ? sowingAdvice(downscaleState.seedSafe, rain,
    environment.soil.status === "ready" ? environment.soil.data.forecast : undefined) : null;
  // Historique en cours de chargement : estimations suspendues. Indisponible : moyenne
  // régionale uniforme, annoncée comme telle dans le bandeau des sources.
  const history = !manualRain && environment.rainHistory.status === "ready" ? environment.rainHistory.data : undefined;
  const rainPending = !manualRain && environment.rainHistory.status === "loading";
  const rainy = currentRegionData.moisPluvieux;
  const singleSeason = rainy.filter((month) => !rainy.includes(month - 1)).length === 1;
  const lastObservation = climate?.series[climate.series.length - 1]?.dateIso;
  const currentMonth = lastObservation ? Number(lastObservation.slice(5, 7)) : new Date().getUTCMonth() + 1;
  // Eau de départ du premier mètre : SMAP, rapportée à la réserve du sol. Le semis reste jugé sur la surface.
  const capacityMm = site?.soilReserveMm ?? currentRegionData.reserveUtileSolMm;
  const rootPawPercent = smap ? Math.min(100, Math.round((smap.availableMm / capacityMm) * 1000) / 10) : downscaleState?.pawPercent;
  const context: SimulationContext | null = downscaleState && rootPawPercent !== undefined && !rainPending && !smapPending ? {
    regionName: selectedRegion, pawPercent: rootPawPercent,
    weatherObservation: rain.observation, customPrices,
    rainfallMmPerDay, slopeDeg, soilReserveMm: site?.soilReserveMm ?? undefined, rainHistory: history, currentMonth,
  } : null;
  const simResult: RotationSimulationResult | null = context ? simulateWithContext(cropSequence, context) : null;

  return (
    <div className="app">
      <Header
        currentRegion={selectedRegion}
        currentLocation={currentLocation}
        onSelectRegion={handleSelectRegion}
        viewMode={viewMode}
        onToggleViewMode={setViewMode}
      />

      <main className="workspace">
        <nav className="index" aria-label="Modules">
          {MODULES.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-current={activeTab === item.id ? "page" : undefined}
              onClick={() => setActiveTab(item.id)}
            >
              {viewMode === "farmer" ? item.farmer : item.expert}
            </button>
          ))}
        </nav>

        <div className="stage">
          {/* Sélecteur de canton / coopérative / GPS */}
          <FieldLocationSelector
            currentLocation={currentLocation}
            onSelectLocation={handleSelectLocation}
          />

          <section className="panel" aria-label="Sources et hypothèses">
            <h2>Comparaison exploratoire — résultats non validés sur le terrain</h2>
            <p>Aucun crédit, paiement ou SMS réel. Les résultats financiers sont des perspectives de démonstration.</p>
            <p><strong>Sol :</strong> {manual ? "Saisie manuelle : toutes les valeurs sont hypothétiques." :
              environment.soil.status === "ready" ? (smap
                ? `surface NASA SMAP L4 (0–5 cm) du ${smapDate}, ${fr(smap.surfaceM3M3)} m³/m³, pour le conseil de semis ; température ${environment.soil.data.provider}, ${environment.soil.data.asOf}.`
                : smapPending ? "chargement de NASA SMAP ; estimations suspendues."
                : `SMAP indisponible : humidité de surface du modèle ${environment.soil.data.provider} (${environment.soil.data.depthCm} cm), ${environment.soil.data.asOf}. Ce modèle peut voir un sol humide en saison sèche.`) :
              environment.soil.status === "loading" ? "Chargement ; estimations suspendues." : "Source indisponible ; estimations suspendues."}</p>
            <p><strong>Lieu :</strong> {sitePending ? "chargement du relief, du sol et de la végétation ; estimations suspendues." : `${[
              `végétation (NDVI) ${manual ? `${fr(soilInputs?.ndvi)}, saisie manuelle` : site?.ndvi ? `${fr(ndvi)}, NASA MODIS du ${new Date(site.ndvi.dateIso).toLocaleDateString("fr-FR", { timeZone: "UTC" })}` : `${fr(ndvi)}, hypothèse`}`,
              `pente ${fr(slopeDeg)}°, ${site?.slopeDeg != null ? "relief NASA SRTM" : "valeur de référence"}`,
              `réserve en eau du sol ${site?.soilReserveMm != null ? `${site.soilReserveMm} mm, estimation SoilGrids` : `${currentRegionData.reserveUtileSolMm} mm, valeur régionale`}`,
            ].join(" ; ")}.`} Aucune mesure de terrain ni résolution de 30 m démontrée.</p>
            <p><strong>Zone racinaire (0–100 cm) :</strong> {manual ? "saisie manuelle : réserve de départ déduite de la surface." : smap
              ? `${smap.provider} du ${smapDate}, ${fr(smap.rootZoneM3M3)} m³/m³, soit ${smap.availableMm} mm d’eau utile : ${fr(rootPawPercent)} % de la réserve, au départ des simulations. Modèle qui assimile le satellite, maille de 9 km.`
              : smapPending ? "chargement de NASA SMAP ; estimations suspendues." : "SMAP indisponible : réserve de départ déduite de l’humidité de surface (hypothèse)."}</p>
            <p><strong>Pluie récente, NASA POWER :</strong> {summary ? `${summary.validRainDaysCount}/${summary.periodDays} jours de pluie renseignés. Ce produit montre trop peu de jours secs en saison des pluies ; IMERG, plus juste, arrive avec trois mois de retard.` : "Observations indisponibles ou en chargement."}
              {rain.observation ? " Les séquences sèches de la saison des pluies en cours modulent le premier cycle de tous les scénarios." :
                rain.season === "dry" ? " Saison sèche habituelle : aucun malus de sécheresse n’est appliqué." : " Aucun malus de sécheresse observée n’est appliqué."}</p>
            <p><strong>Prix :</strong> médiane des prix de détail relevés par le PAM dans la région, {priceMonth(MARKET_PRICES.from)} à {priceMonth(MARKET_PRICES.to)} (maïs, soja non biologique, sorgho, niébé). L’agriculteur touche souvent moins. Igname, coton et manioc : prix indicatifs non vérifiés.</p>
            <p><strong>Pluie des saisons simulées :</strong> {history
              ? `pluie satellite NASA IMERG ${history.firstYear}–${history.lastYear}, jour par jour, maille d’environ 11 km. Chaque année est simulée, puis la moyenne est affichée. Semis au mois le plus favorable de chaque saison des pluies.${singleSeason ? " Une seule saison des pluies ici : trois cultures prennent trois ans." : ""} Le satellite voit à peu près le bon nombre de jours secs, mais pas toujours au bon jour.`
              : rainPending ? "chargement de l’historique NASA ; estimations suspendues."
              : manualRain ? "hypothèse saisie, uniforme toute l’année."
              : "Historique NASA indisponible : moyenne régionale uniforme, modifiable ci-dessous."}</p>
            {history || rainPending
              ? <button type="button" className="choice" onClick={() => setRainScenario({ region: selectedRegion, value: rainfallMmPerDay })}>Saisir une pluie hypothétique</button>
              : <>
            <label>Pluie hypothétique uniforme pour les cycles futurs (mm/jour)
              <input className="control" type="number" min="0" max="30" step="0.1" value={rainfallMmPerDay}
                onChange={event => { const value = Number(event.target.value); if (Number.isFinite(value) && value >= 0 && value <= 30) setRainScenario({ region: selectedRegion, value }); }} />
            </label>
            <p className="fine">Valeur initiale : référence annuelle régionale / 365, non calibrée. Modifiable ; ni prévision NASA ni calendrier des pluies. Trois cycles successifs sans temps de jachère ; la durée dépend des cultures.</p>
            {manualRain && <button type="button" className="choice" onClick={() => setRainScenario(null)}>Revenir à l’historique NASA</button>}
              </>}
            {!manual && <button type="button" className="choice" onClick={() => setManualSoil({ region: selectedRegion, inputs: defaultSoilInputs })}>Activer un scénario manuel</button>}
            {(environment.soil.status === "error" || environment.rainHistory.status === "error" || environment.site.status === "error") && <button type="button" className="choice" onClick={environment.retry}>Réessayer les sources</button>}
          </section>
          {downscaleState && simResult && sowing && <VisualMetrics
            sowing={sowing}
            downscaleResult={downscaleState}
            simResult={simResult}
            viewMode={viewMode}
          />}

          {activeTab === "agri" && simResult && context && (
            <RotationSimulator
              cropSequence={cropSequence}
              onChangeCrop={handleChangeCrop}
              onApplyPreset={handleApplyPreset}
              simResult={simResult}
              viewMode={viewMode}
              customPrices={customPrices}
              onUpdatePrice={handleUpdatePrice}
              onResetPrice={handleResetPrice}
              onResetAllPrices={handleResetAllPrices}
              context={context}
            />
          )}

          {activeTab === "downscale" && (
            <DownscalingPanel
              slopeDeg={slopeDeg}
              regionName={selectedRegion}
              lat={currentLocation.lat}
              lon={currentLocation.lon}
              inputs={sitePending || smapPending ? null : soilInputs}
              moistureSource={moistureSource}
              manual={manual}
              sowing={sowing}
              onChange={(inputs) => setManualSoil({ region: selectedRegion, inputs })}
              onUseProvider={() => setManualSoil(null)}
            />
          )}

          {activeTab === "fintech" && simResult && downscaleState && (
            <InstitutionalTab
              resilienceScore={simResult.resilienceScore}
              pawPercent={context?.pawPercent ?? downscaleState.pawPercent}
              regionName={selectedRegion}
            />
          )}

          {activeTab === "rural" && downscaleState && sowing && (
            <RuralInclusionTab
              regionName={selectedRegion}
              soilMoisturePct={downscaleState.smPercentage}
              sowing={sowing}
              crop1={cropSequence[0]}
              crop2={cropSequence[1]}
            />
          )}

          <ClimateChart
            regionName={currentLocation.locality || selectedRegion}
            weather={environment.weather}
            onRetry={environment.retry}
          />
        </div>
      </main>
    </div>
  );
}
