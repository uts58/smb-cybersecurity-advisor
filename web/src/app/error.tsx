"use client";

import { Button } from "@/components/Button";
import { Notice } from "@/components/Notice";
import { SiteShell } from "@/components/SiteShell";

/* The error itself is never shown. Next.js writes server errors to its log.
   The browser tab keeps the title of the page that failed. */
export default function ErrorPage({ retry }: { error: unknown; retry: () => void }) {
  return (
    <SiteShell>
      <div className="wrap wrap-narrow">
        <h1>This page didn’t load</h1>
        <Notice
          kind="error"
          title="Something went wrong on our side"
          actions={
            <Button
              onClick={() => {
                retry();
              }}
            >
              Try again
            </Button>
          }
        >
          <p>Any answers you’ve already saved are safe, and you don’t need to enter them again.</p>
        </Notice>
      </div>
    </SiteShell>
  );
}
