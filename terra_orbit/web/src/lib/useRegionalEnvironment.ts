"use client";
import { useEffect, useState } from "react";
import type { ClimateData, RainHistoryData, RemoteData, RootZoneData, SiteData, SoilData } from "./environment";

export function useRegionalEnvironment(lat: number, lon: number) {
  const key = `${lat},${lon}`;
  const [revision, setRevision] = useState(0);
  const [weather, setWeather] = useState<{ key: string; value: RemoteData<ClimateData> }>({
    key,
    value: { status: "loading" },
  });
  const [soil, setSoil] = useState<{ key: string; value: RemoteData<SoilData> }>({
    key,
    value: { status: "loading" },
  });

  const [rainHistory, setRainHistory] = useState<{ key: string; value: RemoteData<RainHistoryData> }>({
    key,
    value: { status: "loading" },
  });

  const [site, setSite] = useState<{ key: string; value: RemoteData<SiteData> }>({
    key,
    value: { status: "loading" },
  });

  const [rootZone, setRootZone] = useState<{ key: string; value: RemoteData<RootZoneData> }>({
    key,
    value: { status: "loading" },
  });

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    setWeather({ key, value: { status: "loading" } });
    setSoil({ key, value: { status: "loading" } });
    setRainHistory({ key, value: { status: "loading" } });
    setSite({ key, value: { status: "loading" } });
    setRootZone({ key, value: { status: "loading" } });

    async function read<T>(route: string, update: (value: { key: string; value: RemoteData<T> }) => void) {
      try {
        const response = await fetch(`/api/${route}?lat=${lat}&lon=${lon}`, {
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(20000)]),
        });
        let data: any;
        try {
          data = await response.json();
        } catch {
          throw new Error("Réponse serveur temporairement indisponible");
        }
        if (!response.ok) throw new Error(data?.error || `HTTP ${response.status}`);
        if (active) update({ key, value: { status: "ready", data } });
      } catch (error) {
        if (active) {
          update({
            key,
            value: {
              status: "error",
              error: error instanceof Error ? error.message : "Données indisponibles",
            },
          });
        }
      }
    }

    void read<ClimateData>("nasa-power", setWeather);
    void read<SoilData>("satellite-soil-moisture", setSoil);
    void read<RainHistoryData>("nasa-rain-history", setRainHistory);
    void read<SiteData>("site-properties", setSite);
    void read<RootZoneData>("smap-root-zone", setRootZone);

    return () => {
      active = false;
      controller.abort();
    };
  }, [key, lat, lon, revision]);

  return {
    weather: weather.key === key ? weather.value : ({ status: "loading" } as RemoteData<ClimateData>),
    soil: soil.key === key ? soil.value : ({ status: "loading" } as RemoteData<SoilData>),
    rainHistory: rainHistory.key === key ? rainHistory.value : ({ status: "loading" } as RemoteData<RainHistoryData>),
    site: site.key === key ? site.value : ({ status: "loading" } as RemoteData<SiteData>),
    rootZone: rootZone.key === key ? rootZone.value : ({ status: "loading" } as RemoteData<RootZoneData>),
    retry: () => {
      setWeather({ key, value: { status: "loading" } });
      setSoil({ key, value: { status: "loading" } });
      setRainHistory({ key, value: { status: "loading" } });
      setSite({ key, value: { status: "loading" } });
      setRootZone({ key, value: { status: "loading" } });
      setRevision((value) => value + 1);
    },
  };
}
