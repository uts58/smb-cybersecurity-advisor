import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

/* The content security policy is set per request in src/proxy.ts, because it needs a fresh nonce. */
const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "same-origin" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  { key: "Cross-Origin-Resource-Policy", value: "same-origin" },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
  },
];

export default function config(phase: string): NextConfig {
  const isDevServer = phase === PHASE_DEVELOPMENT_SERVER;
  return {
    /* Files named page.dev.tsx are pages in "npm run dev" only. A production build doesn't see them. */
    pageExtensions: isDevServer ? ["dev.tsx", "tsx", "ts"] : ["tsx", "ts"],
    /* Keeps "npm run dev" from adding files to the project and checking online for upgrades. */
    agentRules: false,
    experimental: { agentUpgrade: false },
    poweredByHeader: false,
    reactStrictMode: true,
    /* We only use our own small SVGs, so the image resizing endpoint stays off. */
    images: { unoptimized: true },
    /* This folder is the whole project, whatever lies above it. */
    turbopack: { root: import.meta.dirname },
    outputFileTracingRoot: import.meta.dirname,
    headers: async () => [{ source: "/:path*", headers: securityHeaders }],
  };
}
