import localFont from "next/font/local";

/* Public Sans, SIL Open Font License 1.1. See OFL.txt in this folder. */
export const publicSans = localFont({
  src: "./public-sans-latin-wght-normal.woff2",
  weight: "100 900",
  display: "swap",
  variable: "--font-public-sans",
});
