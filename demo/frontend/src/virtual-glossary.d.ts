/**
 * The `glossary` plugin in vite.config.ts: the rendered glossary on the server,
 * null in the browser. The shape is GlossaryPage in src/glossary.ts.
 */
declare module "virtual:glossary" {
  export const GLOSSARY: Record<
    "en" | "zh-Hant",
    { html: string; terms: { name: string; description: string }[] }
  > | null;
}
