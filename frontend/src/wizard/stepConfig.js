// One place to change step order, slugs, or titles.
// Order matters: stepIndex (0-based) is derived from the array position.

export const STEPS = [
  { slug: "start", title: "Getting Started" },
  { slug: "type", title: "Complaint Type" },
  { slug: "details", title: "Complaint Details" },
  { slug: "complainant", title: "Complainant Details" },
  { slug: "fae", title: "Filed Against" },
  { slug: "review", title: "Review & Submit" },
  { slug: "confirmation", title: "Confirmation" },
];

export const FIRST_STEP_SLUG = STEPS[0].slug;
export const LAST_STEP_SLUG = STEPS[STEPS.length - 1].slug;

export function stepIndexBySlug(slug) {
  return STEPS.findIndex((s) => s.slug === slug);
}

export function stepBySlug(slug) {
  return STEPS.find((s) => s.slug === slug);
}

export function nextStepSlug(slug) {
  const i = stepIndexBySlug(slug);
  if (i < 0 || i >= STEPS.length - 1) return null;
  return STEPS[i + 1].slug;
}

export function prevStepSlug(slug) {
  const i = stepIndexBySlug(slug);
  if (i <= 0) return null;
  return STEPS[i - 1].slug;
}
