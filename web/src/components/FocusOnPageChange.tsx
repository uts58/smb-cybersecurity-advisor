"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

/** After moving to another page, puts focus on its main heading so screen readers start there. */
export function FocusOnPageChange() {
  const pathname = usePathname();
  const previous = useRef(pathname);

  useEffect(() => {
    if (previous.current === pathname) return;
    previous.current = pathname;
    const target = document.querySelector<HTMLElement>("main h1") ?? document.querySelector<HTMLElement>("main");
    target?.setAttribute("tabindex", "-1");
    target?.focus({ preventScroll: true });
  }, [pathname]);

  return null;
}
