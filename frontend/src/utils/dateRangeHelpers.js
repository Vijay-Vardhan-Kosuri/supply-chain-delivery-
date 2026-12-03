export function isValidDateRange(startIso, endIso) {
  if (!startIso || !endIso) return true;
  return new Date(startIso).getTime() <= new Date(endIso).getTime();
}
