import type { Lang } from "../i18n";

export type Tier = "Sourced" | "AI-Researched" | "Estimated" | "Skeleton";

/** The one name of each tier in each language: badges, tables, legends and the index. */
export const TIER_NAME: Record<Lang, Record<Tier, string>> = {
  en: { Sourced: "Sourced", "AI-Researched": "AI-Researched", Estimated: "Estimated", Skeleton: "Skeleton" },
  "zh-Hant": { Sourced: "附來源", "AI-Researched": "AI 研究", Estimated: "估計值", Skeleton: "骨架" },
};

/** A tier as the scorer writes it, which can go on after the name, in the page's language. */
export function tierName(tier: string, lang: Lang): string {
  const known = (Object.keys(TIER_NAME.en) as Tier[]).find((name) => tier.startsWith(name));
  return lang !== "en" && known ? TIER_NAME[lang][known] : tier;
}
