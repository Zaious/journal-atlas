import { Component, type ReactNode } from "react";

/** Shows `fallback` when a chunk cannot be loaded (a page left open across a
 * deploy asks for a file that is gone). */
export class ChunkBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}
