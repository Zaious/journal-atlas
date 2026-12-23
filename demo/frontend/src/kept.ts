import { useCallback, useState } from "react";

/**
 * State that outlives the component, in this page's memory only: when a render
 * error makes ErrorBoundary build the page anew, what the visitor typed is
 * still there. Closing or leaving the page discards it.
 */
const kept = new Map<string, unknown>();

export function useKept<T>(key: string, initial: T): [T, (value: T) => void] {
  const [value, setValue] = useState<T>(() => (kept.has(key) ? (kept.get(key) as T) : initial));
  const set = useCallback(
    (next: T) => {
      kept.set(key, next);
      setValue(next);
    },
    [key],
  );
  return [value, set];
}
