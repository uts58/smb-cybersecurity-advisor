import type { ReactNode } from "react";
import { cx } from "./cx";
import styles from "./Notice.module.css";

interface NoticeProps {
  /** "error" is announced straight away. */
  kind?: "plain" | "error";
  title: string;
  children: ReactNode;
  actions?: ReactNode;
}

/** The main message of a page: what comes next, or what went wrong. */
export function Notice({ kind = "plain", title, children, actions }: NoticeProps) {
  const isError = kind === "error";
  return (
    <div className={cx(styles.notice, isError && styles.error)} role={isError ? "alert" : undefined}>
      <h2>{title}</h2>
      <div className={styles.body}>{children}</div>
      {actions && <div className={cx("actions", styles.actions)}>{actions}</div>}
    </div>
  );
}
