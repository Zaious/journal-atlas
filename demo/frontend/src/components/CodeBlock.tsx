import { useRef, useState } from "react";
import { useLang } from "../i18n";
import { HOME } from "../locales/home";

export const INSTALL_COMMANDS = `/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas`;

/**
 * A copyable command block.
 *
 * `navigator.clipboard.writeText` rejects more often than it looks: denied
 * permission, a non-secure context, an embedded browser, or merely an unfocused
 * document. Swallowing that rejection leaves a button that appears to do
 * nothing, so failure falls back to selecting the text — the user still gets
 * one keystroke away from copying, and the label says which state they are in.
 * With `label`, the button names what it copies and stands below a long text.
 */
export function CodeBlock({ text, label }: { text: string; label?: string }) {
  const m = HOME[useLang()];
  const [state, setState] = useState<"idle" | "copied" | "select">("idle");
  const preRef = useRef<HTMLPreElement>(null);

  function selectText() {
    const node = preRef.current;
    if (!node) return;
    const range = document.createRange();
    range.selectNodeContents(node);
    const selection = window.getSelection();
    selection?.removeAllRanges();
    selection?.addRange(range);
  }

  function handleCopy() {
    const done = (next: "copied" | "select") => {
      setState(next);
      setTimeout(() => setState("idle"), 2400);
    };
    if (!navigator.clipboard?.writeText) {
      selectText();
      done("select");
      return;
    }
    navigator.clipboard.writeText(text).then(
      () => done("copied"),
      () => {
        selectText();
        done("select");
      }
    );
  }

  return (
    <div className={label ? "code-block long" : "code-block"}>
      <pre ref={preRef} tabIndex={0}>
        {text}
      </pre>
      <button type="button" className={label ? "secondary" : "copy-button"} onClick={handleCopy}>
        {/* Labels stay short: the button is absolutely positioned over the
            command block, and a wider one would sit on top of the text the
            reserved padding is there to keep clear. */}
        {state === "copied" ? m.copy.copied : state === "select" ? m.copy.select : (label ?? m.copy.idle)}
      </button>
      <span className="sr-only" role="status">
        {state === "copied" ? m.copy.copiedSr : state === "select" ? m.copy.selectSr : ""}
      </span>
    </div>
  );
}
