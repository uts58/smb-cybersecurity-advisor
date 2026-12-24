import type { ReactNode } from "react";
import type { SectionId } from "@/navigation";
import { cx } from "./cx";
import { Header } from "./Header";
import { TabBar } from "./TabBar";
import styles from "./SiteShell.module.css";

interface SiteShellProps {
  /** Shows the main links and Settings instead of "Sign in". */
  signedIn?: boolean;
  current?: SectionId;
  children: ReactNode;
}

/** What surrounds every page: skip link, header, footer and, on phones, the tab bar. */
export function SiteShell({ signedIn = false, current, children }: SiteShellProps) {
  return (
    <>
      <a href="#main" className={styles.skip}>
        Skip to main content
      </a>
      <Header signedIn={signedIn} current={current} />
      <main id="main" tabIndex={-1}>
        {children}
      </main>
      <footer className={cx(styles.footer, signedIn && styles.aboveTabs)}>
        <div className="wrap">
          <p>
            Risk levels are a judgment based on your own answers. This tool gives guidance based on NIST publications. It does not
            certify that you comply with any law or standard.
          </p>
        </div>
      </footer>
      {signedIn && <TabBar current={current} />}
    </>
  );
}
