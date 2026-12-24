"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { sections, type SectionId } from "@/navigation";

const icons: Record<SectionId, string> = {
  home: "M4 11 12 4l8 7v9h-5v-6H9v6H4z",
  risks: "M4 6h16M4 12h11M4 18h6",
  plan: "m4 6 1.5 1.5L8 5M4 12l1.5 1.5L8 11M4 18l1.5 1.5L8 17M12 6h8M12 12h8M12 18h8",
  report: "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
  ask: "M4 5h16v11H11l-4 4v-4H4z",
};

interface SectionLinksProps {
  className?: string;
  withIcons?: boolean;
  /** For pages that belong to a section but live at another address. */
  current?: SectionId;
}

/** The five main links, used by the header and the phone tab bar. */
export function SectionLinks({ className, withIcons = false, current }: SectionLinksProps): ReactNode {
  const pathname = usePathname();
  return (
    <nav className={className} aria-label="Main">
      {sections.map(({ id, label, href }) => {
        const isCurrent = current ? current === id : pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link key={id} href={href} aria-current={isCurrent ? (pathname === href ? "page" : "true") : undefined}>
            {withIcons && (
              <svg
                viewBox="0 0 24 24"
                width="24"
                height="24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinejoin="round"
                strokeLinecap="round"
                aria-hidden="true"
              >
                <path d={icons[id]} />
              </svg>
            )}
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
