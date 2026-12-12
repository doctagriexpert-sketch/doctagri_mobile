"use client";

import React, { useState } from "react";
import { ParametricInsuranceEngine, InsuranceClaimResult, RotationSimulationResult } from "@/lib/simulationEngine";
import { assessRepayment } from "@/lib/repayment";

interface InstitutionalTabProps {
  rotation: RotationSimulationResult;
  regionName: string;
}

const MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
const fcfa = (value: number) => `${value.toLocaleString("fr-FR")} FCFA`;

export const InstitutionalTab: React.FC<InstitutionalTabProps> = ({ rotation, regionName }) => {
  // Conditions saisies par l'utilisateur : ni offre, ni taux d'une institution réelle.
  const [amount, setAmount] = useState<number>(100000);
  const [rate, setRate] = useState<number>(15);
  const [share, setShare] = useState<number>(50);
  const [smapAnomaly, setSmapAnomaly] = useState<number>(-32);
  const [ecostressAnomaly, setEcostressAnomaly] = useState<number>(3.4);
  const [droughtDays, setDroughtDays] = useState<number>(16);
  const [insuredCapital] = useState<number>(200000);
  const [operator] = useState<string>("T-Money (Togocom)");
  const [farmerPhone] = useState<string>("+228 90 24 58 11");

  const repayment = assessRepayment(rotation.detailsCycles, { amountFcfa: amount, annualRatePct: rate, repaymentSharePct: share });
  const first = repayment?.[0];

  const insuranceResult: InsuranceClaimResult = ParametricInsuranceEngine.evaluateClaimTrigger(
    smapAnomaly,
    ecostressAnomaly,
    droughtDays,
    insuredCapital,
    farmerPhone,
    operator
  );

  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-head">
          <div>
            <h2>Crédit d’intrants : pourra-t-on rembourser ?</h2>
            <p className="lede">
              Chaque saison de la rotation est rejouée sur chaque année de pluie NASA IMERG, à {regionName}.
              L’échéance tombe le mois qui suit la récolte, le temps de vendre. Conditions saisies : aucune offre réelle.
            </p>
          </div>
          <span className="tag">Revenus bruts estimés</span>
        </div>
        <div className="sliders">
          <label>
            <span className="slider-top">
              <span>Montant prêté par hectare, au semis</span>
              <strong className="num">{fcfa(amount)}</strong>
            </span>
            <input type="range" min={25000} max={500000} step={5000} value={amount}
              onChange={(event) => setAmount(Number(event.target.value))} />
          </label>
          <label>
            <span className="slider-top">
              <span>Taux d’intérêt annuel</span>
              <strong className="num">{rate.toLocaleString("fr-FR")} %</strong>
            </span>
            <input type="range" min={0} max={30} step={0.5} value={rate}
              onChange={(event) => setRate(Number(event.target.value))} />
            <span className="fine">À remplacer par le taux de votre institution.</span>
          </label>
          <label>
            <span className="slider-top">
              <span>Part de la récolte pour rembourser</span>
              <strong className="num">{share} %</strong>
            </span>
            <input type="range" min={10} max={100} step={5} value={share}
              onChange={(event) => setShare(Number(event.target.value))} />
            <span className="fine">Hypothèse : le reste nourrit la famille et paie les autres charges.</span>
          </label>
        </div>
        {repayment && first ? (
          <>
            <p className="decision-text">
              <strong>{first.culture}, semé en {MONTHS[first.sowingMonth - 1]} :</strong> {fcfa(first.dueFcfa)} à rembourser
              en {MONTHS[first.dueMonth - 1]}.{" "}
              {first.shortfallYears.length
                ? `La récolte n’y aurait pas suffi ${first.shortfallYears.length} ${first.shortfallYears.length > 1 ? "années" : "année"} sur ${first.years} (${first.shortfallYears.join(", ")}).`
                : `La récolte y aurait suffi chacune des ${first.years} années.`}
            </p>
            <table className="sheet">
              <thead>
                <tr>
                  <th>Saison</th>
                  <th>Culture</th>
                  <th>Semis, récolte, échéance</th>
                  <th>À rembourser</th>
                  <th>Années difficiles</th>
                  <th>Remboursable 4 années sur 5</th>
                </tr>
              </thead>
              <tbody>
                {repayment.map((cycle) => (
                  <tr key={cycle.saison}>
                    <td>{cycle.saison}</td>
                    <td>{cycle.culture}</td>
                    <td>{MONTHS[cycle.sowingMonth - 1]}, {MONTHS[cycle.harvestMonth - 1]}, {MONTHS[cycle.dueMonth - 1]}</td>
                    <td className="num">{fcfa(cycle.dueFcfa)}</td>
                    <td className={cycle.shortfallYears.length > cycle.years / 5 ? "tone-bad" : undefined}>
                      {cycle.shortfallYears.length} sur {cycle.years}
                      {cycle.shortfallYears.length ? ` (${cycle.shortfallYears.join(", ")})` : ""}
                    </td>
                    <td className="num">{fcfa(cycle.safeAmountFcfa)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="fine">
              Revenu brut : rendement simulé × prix, sans coût des intrants ni des autres charges. Aucun taux de défaut
              n’est affiché : il faudrait les remboursements réels d’une institution. Aucune décision de crédit.
            </p>
          </>
        ) : (
          <p className="fine">Historique de pluie indisponible : capacité de remboursement non évaluée.</p>
        )}
      </section>
      <section className="panel">
        <div className="panel-head">
          <div>
            <h2>Assurance paramétrique</h2>
            <p className="lede">
              Démonstration à partir des anomalies saisies. Capital assuré de{" "}
              {insuredCapital.toLocaleString("fr-FR")} FCFA, opérateur {operator}, numéro{" "}
              {farmerPhone}. Aucun contrat ni paiement.
            </p>
          </div>
          <span className="tag">Démonstration</span>
        </div>

        <div className="sliders">
          <label>
            <span className="slider-top">
              <span>Anomalie d’humidité</span>
              <strong className={`num ${smapAnomaly <= -25 ? "tone-bad" : ""}`}>
                {smapAnomaly}%
              </strong>
            </span>
            <input
              type="range"
              min={-60}
              max={20}
              step={1}
              value={smapAnomaly}
              onChange={(event) => setSmapAnomaly(Number(event.target.value))}
            />
            <span className="fine">Seuil de déclenchement : −25 %</span>
          </label>
          <label>
            <span className="slider-top">
              <span>Anomalie de température</span>
              <strong className={`num ${ecostressAnomaly >= 2.5 ? "tone-bad" : ""}`}>
                {ecostressAnomaly > 0 ? "+" : ""}
                {ecostressAnomaly} °C
              </strong>
            </span>
            <input
              type="range"
              min={-2}
              max={6}
              step={0.1}
              value={ecostressAnomaly}
              onChange={(event) => setEcostressAnomaly(Number(event.target.value))}
            />
            <span className="fine">Seuil de déclenchement : +2,5 °C</span>
          </label>
          <label>
            <span className="slider-top">
              <span>Jours de stress</span>
              <strong className={`num ${droughtDays >= 14 ? "tone-bad" : ""}`}>{droughtDays} j</strong>
            </span>
            <input
              type="range"
              min={1}
              max={30}
              step={1}
              value={droughtDays}
              onChange={(event) => setDroughtDays(Number(event.target.value))}
            />
            <span className="fine">Seuil de déclenchement : 14 jours</span>
          </label>
        </div>

        {insuranceResult.sinistreDeclenche ? (
          <div className="claim">
            <header>
              <strong className="tone-good">{insuranceResult.statutIndemnisation}</strong>
              <span className="num">{insuranceResult.montantIndemniseFcfa.toLocaleString("fr-FR")} FCFA</span>
            </header>
            <p className="sms">{insuranceResult.smsTransaction}</p>
          </div>
        ) : (
          <div className="claim">
            <header>
              <strong>{insuranceResult.statutIndemnisation}</strong>
              <span>Aucun versement</span>
            </header>
          </div>
        )}
      </section>
    </div>
  );
};
