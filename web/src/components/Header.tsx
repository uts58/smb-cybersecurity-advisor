import Link from "next/link";
import { paths, type SectionId } from "@/navigation";
import { Brand } from "./Brand";
import { cx } from "./cx";
import { SectionLinks } from "./SectionLinks";
import styles from "./Header.module.css";

export function Header({ signedIn, current }: { signedIn: boolean; current?: SectionId }) {
  return (
    <header className={styles.header}>
      <div className={cx("wrap", styles.row)}>
        <Brand href={signedIn ? "/home" : paths.welcome} />
        {signedIn && <SectionLinks className={styles.nav} current={current} />}
        {signedIn ? (
          <Link href={paths.settings} className={styles.right}>
            Settings
          </Link>
        ) : (
          <Link href={paths.signIn} prefetch={false} className={styles.right}>
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}
