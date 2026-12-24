"use client";

import { useSyncExternalStore } from "react";

const never = () => () => undefined;

/** Development only: fails in the browser, to show the error page. */
export default function BrokenPage() {
  const inBrowser = useSyncExternalStore(
    never,
    () => true,
    () => false,
  );
  if (inBrowser) throw new Error("Test error with private details");
  return null;
}
