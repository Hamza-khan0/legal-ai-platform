const MVP_JURISDICTION_LABELS: Record<string, string> = {
  pk: "Pakistan — MVP",
};

export function getJurisdictionLabel(jurisdictionCode: string): string {
  return MVP_JURISDICTION_LABELS[jurisdictionCode.toLowerCase()] ?? jurisdictionCode.toUpperCase();
}
