import type { CycleDetail } from "@/lib/simulationEngine";

/** Conditions d'un crédit d'intrants, saisies par l'utilisateur : aucune n'est une offre réelle. */
export interface LoanTerms {
  /** Montant prêté par hectare, versé au semis. */
  amountFcfa: number;
  /** Taux d'intérêt annuel, intérêts simples. */
  annualRatePct: number;
  /** Part du revenu brut que l'agriculteur peut consacrer au remboursement. */
  repaymentSharePct: number;
}

export interface CycleRepayment {
  saison: string;
  culture: string;
  sowingMonth: number;
  harvestMonth: number;
  /** Mois d'échéance : le mois qui suit la récolte, pour vendre. */
  dueMonth: number;
  durationMonths: number;
  /** Capital et intérêts à rembourser. */
  dueFcfa: number;
  years: number;
  /** Années de pluie où la part du revenu ne couvre pas l'échéance. */
  shortfallYears: number[];
  /** Montant le plus élevé remboursable au moins 4 années sur 5, arrondi par défaut à 5 000 FCFA. */
  safeAmountFcfa: number;
}

const MONTH_DAYS = 30.44;
const month = (index: number) => ((index - 1) % 12) + 1;

/**
 * Capacité de remboursement de chaque cycle : le revenu de chacune des années de pluie rejouées
 * est comparé à l'échéance. Sans revenu annuel (pluie uniforme), rien n'est évalué.
 */
export function assessRepayment(cycles: CycleDetail[], terms: LoanTerms): CycleRepayment[] | null {
  const { amountFcfa, annualRatePct, repaymentSharePct } = terms;
  if (!(amountFcfa > 0) || !(annualRatePct >= 0 && annualRatePct <= 100) || !(repaymentSharePct > 0 && repaymentSharePct <= 100)) {
    throw new Error("Conditions de crédit invalides.");
  }
  if (!cycles.length || cycles.some((c) => !c.revenusParAnnee?.length || !c.sowingMonth)) return null;

  return cycles.map((cycle) => {
    const sowingMonth = cycle.sowingMonth as number;
    const revenues = cycle.revenusParAnnee as { annee: number; revenuFcfa: number }[];
    const growingMonths = Math.floor(cycle.cycleJours / MONTH_DAYS);
    const durationMonths = growingMonths + 1;
    const factor = 1 + (annualRatePct / 100) * (durationMonths / 12);
    const share = repaymentSharePct / 100;
    const dueFcfa = Math.round(amountFcfa * factor);
    const sorted = revenues.map((y) => y.revenuFcfa).sort((a, b) => b - a);
    const needed = Math.ceil(sorted.length * 0.8);
    return {
      saison: cycle.saison,
      culture: cycle.culture,
      sowingMonth,
      harvestMonth: month(sowingMonth + growingMonths),
      dueMonth: month(sowingMonth + durationMonths),
      durationMonths,
      dueFcfa,
      years: revenues.length,
      shortfallYears: revenues.filter((y) => y.revenuFcfa * share < dueFcfa).map((y) => y.annee),
      safeAmountFcfa: Math.floor((sorted[needed - 1] * share) / factor / 5000) * 5000,
    };
  });
}
