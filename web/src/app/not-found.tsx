import type { Metadata } from "next";
import { ButtonLink } from "@/components/Button";
import { SiteShell } from "@/components/SiteShell";
import { paths } from "@/navigation";

const heading = "We can’t find that page";

export const metadata: Metadata = { title: heading };

export default function NotFound() {
  return (
    <SiteShell>
      <div className="wrap wrap-narrow">
        <h1>{heading}</h1>
        <p className="lead">The link may be old, or the address may have a typing mistake. Anything you’ve saved is still safe.</p>
        <div className="actions">
          <ButtonLink href={paths.welcome}>Go to the start page</ButtonLink>
        </div>
      </div>
    </SiteShell>
  );
}
