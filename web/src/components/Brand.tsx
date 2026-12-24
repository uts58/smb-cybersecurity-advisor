import Link from "next/link";
import styles from "./Header.module.css";

export function Brand({ href }: { href: string }) {
  return (
    <Link href={href} className={styles.brand}>
      <svg viewBox="0 0 28 28" width="28" height="28" aria-hidden="true">
        <path d="M3 2h17l5 5v19H3z" fill="#17593F" />
        <path d="M20 2v5h5z" fill="#FFF1AE" />
        <path d="m8 15 4 4 8-8" fill="none" stroke="#fff" strokeWidth="3" />
      </svg>
      <span>Cybersecurity Advisor</span>
    </Link>
  );
}
