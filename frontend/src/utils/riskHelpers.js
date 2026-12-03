export function getRiskTierFromProbability(prob, lowMax = 0.25, highMin = 0.55) {
  const p = Number(prob || 0);
  if (p >= highMin) return "High Risk";
  if (p >= lowMax) return "Medium Risk";
  return "Low Risk";
}
