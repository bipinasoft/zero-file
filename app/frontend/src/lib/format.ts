const inr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });

export const rupees = (v: number | null | undefined) => `₹${inr.format(Math.round(Number(v || 0)))}`;

export const STATUS_FLOW = [
  "draft", "docs_pending", "in_preparation", "ca_review", "awaiting_approval",
  "ready_to_file", "filed", "e_verified", "refund_tracking", "closed",
];

export const STATUS_LABELS: Record<string, string> = {
  draft: "Draft – choose plan & pay",
  docs_pending: "Waiting for your documents",
  in_preparation: "Expert is preparing your return",
  ca_review: "CA is reviewing",
  awaiting_approval: "Please check & approve",
  ready_to_file: "Approved – filing now",
  filed: "Filed – please e-verify",
  e_verified: "E-verified",
  refund_tracking: "Tracking your refund",
  closed: "Completed",
  cancelled: "Cancelled",
};

export const SHORT_STATUS: Record<string, string> = {
  draft: "Pay", docs_pending: "Documents", in_preparation: "Preparing", ca_review: "CA review",
  awaiting_approval: "Your approval", ready_to_file: "Filing", filed: "Filed", e_verified: "E-verified",
  refund_tracking: "Refund", closed: "Done", cancelled: "Cancelled",
};

export function progress(status: string): number {
  const i = STATUS_FLOW.indexOf(status);
  return i < 0 ? 0 : Math.round(((i + 1) / STATUS_FLOW.length) * 100);
}

export const triageBadge = (t: string) => (t === "green" ? "badge-green" : t === "amber" ? "badge-amber" : "badge-red");
export const triageLabel = (t: string) => (t === "green" ? "Simple" : t === "amber" ? "CA review" : "CA-led");

export const fmtDate = (s: string) =>
  new Date(s).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

/** Renders **bold** and line breaks without using innerHTML. */
export function richParts(text: string): { bold: boolean; text: string }[] {
  return text.split(/(\*\*[^*]+\*\*)/g).filter(Boolean).map((p) =>
    p.startsWith("**") && p.endsWith("**") ? { bold: true, text: p.slice(2, -2) } : { bold: false, text: p });
}
