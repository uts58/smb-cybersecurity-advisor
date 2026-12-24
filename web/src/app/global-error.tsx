"use client";

import { Notice } from "@/components/Notice";
import { publicSans } from "@/fonts";
import "@/styles/global.css";

/**
 * Last resort, when even the page layout fails. It may be served without a nonce, so scripts
 * may not run: the action is an ordinary link, which works either way.
 */
export default function GlobalError() {
  return (
    <html lang="en" className={publicSans.variable}>
      <body>
        <title>This page didn’t load | Cybersecurity Advisor</title>
        <main id="main">
          <div className="wrap wrap-narrow">
            <h1>This page didn’t load</h1>
            <Notice kind="error" title="Something went wrong on our side">
              <p>Any answers you’ve already saved are safe, and you don’t need to enter them again.</p>
              <p>
                {/* A full page load on purpose. */}
                {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
                <a href="/">Go to the start page</a>
              </p>
            </Notice>
          </div>
        </main>
      </body>
    </html>
  );
}
