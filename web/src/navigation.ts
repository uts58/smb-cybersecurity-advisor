/** Addresses used in more than one place. */
export const paths = {
  welcome: "/",
  /* Built with sign-in (step 4, task 4). Until then these show the "page not found" page. */
  signIn: "/sign-in",
  settings: "/settings",
} as const;

export type SectionId = "home" | "risks" | "plan" | "report" | "ask";

export const sections: readonly { id: SectionId; label: string; href: string }[] = [
  { id: "home", label: "Home", href: "/home" },
  { id: "risks", label: "Risks", href: "/risks" },
  { id: "plan", label: "Plan", href: "/plan" },
  { id: "report", label: "Report", href: "/report" },
  { id: "ask", label: "Ask", href: "/ask" },
];
