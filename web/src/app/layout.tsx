import type { Metadata } from "next";
import { connection } from "next/server";
import type { ReactNode } from "react";
import { FocusOnPageChange } from "@/components/FocusOnPageChange";
import { publicSans } from "@/fonts";
import "@/styles/global.css";

export const metadata: Metadata = {
  title: { default: "Cybersecurity Advisor", template: "%s | Cybersecurity Advisor" },
  description: "Answer 15 plain questions about your business and see which cyber risks to fix first.",
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  /* Every page is made per request, because its scripts carry that request's nonce. See proxy.ts. */
  await connection();
  return (
    <html lang="en" className={publicSans.variable}>
      <body>
        {children}
        <FocusOnPageChange />
      </body>
    </html>
  );
}
