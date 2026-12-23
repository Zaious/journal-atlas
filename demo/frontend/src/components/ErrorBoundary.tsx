import { Component, type ReactNode } from "react";
import { localePath, type Lang } from "../i18n";
import { ISSUES_URL } from "../site";

/** Errors this close together (ms) count as one problem that rebuilding does not solve. */
const WINDOW = 10_000;
const MAX_REBUILDS = 3;

/**
 * Without a boundary a render error unmounts the whole tree and the visitor
 * sees a blank page with no way to tell what happened or what to do. Every
 * sibling product site has one (docs/status/SITE_SPEC.md, D4).
 *
 * Most such errors come from outside: a translation or an extension changed the
 * page under React. So it first builds the page anew by itself, before anything
 * is painted, with what was typed still there (src/kept.ts), and shows the
 * message only when the error keeps coming back.
 */
export class ErrorBoundary extends Component<{ children: ReactNode; lang: Lang }, { failed: boolean }> {
  state = { failed: false };
  rebuilds: number[] = [];

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: unknown) {
    // No reporting endpoint exists on purpose (no error reporting); the console is
    // where someone who files an issue can copy it from.
    console.error("Journal Atlas render error:", error);
    const now = Date.now();
    this.rebuilds = this.rebuilds.filter((t) => now - t < WINDOW);
    if (this.rebuilds.length >= MAX_REBUILDS) return;
    this.rebuilds.push(now);
    this.setState({ failed: false });
  }

  render() {
    if (!this.state.failed) return this.props.children;
    const zh = this.props.lang === "zh-Hant";
    return (
      <div className="shell">
        <main id="main" className="page prose" role="alert">
          <h1>{zh ? "這個頁面出錯了" : "Something broke on this page"}</h1>
          <p>
            {zh ? "再試一次，或重新載入頁面。若持續發生，請" : "Try again, or reload the page. If it keeps happening, "}
            <a href={ISSUES_URL} target="_blank" rel="noreferrer">
              {zh ? "開一則 issue" : "open an issue"}
            </a>
            {zh
              ? "並說明你當時在做什麼；不需要附上你貼上的內容。"
              : " and say what you were doing; what you pasted is not needed."}
          </p>
          <p>
            <button
              type="button"
              onClick={() => {
                this.rebuilds = [];
                this.setState({ failed: false });
              }}
            >
              {zh ? "再試一次" : "Try again"}
            </button>
          </p>
          <p>
            <a href={localePath(this.props.lang, "/")}>{zh ? "回到起點" : "Back to the start"}</a>
          </p>
        </main>
      </div>
    );
  }
}
