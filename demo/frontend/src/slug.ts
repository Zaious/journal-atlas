/**
 * GitHub's heading slug: lower case, punctuation dropped, spaces to hyphens.
 * The journals index (journals.tsx) names each field's section with it, and the
 * field chart on the How-it's-made page (components/FieldMap.tsx) links to those
 * sections with it, so the two cannot disagree about an anchor.
 */
export function slugify(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .replace(/\s/g, "-");
}
