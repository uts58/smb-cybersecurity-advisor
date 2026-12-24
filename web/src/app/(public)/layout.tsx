import type { ReactNode } from "react";
import { SiteShell } from "@/components/SiteShell";

/** Pages anyone can see without signing in. */
export default function PublicLayout({ children }: { children: ReactNode }) {
  return <SiteShell>{children}</SiteShell>;
}
