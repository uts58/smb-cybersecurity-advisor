import type { ReactNode } from "react";
import { cx } from "./cx";
import styles from "./StatusBox.module.css";

/** A short result beside the thing it's about, such as "We couldn't save that answer". */
export function StatusBox({ kind, children }: { kind: "info" | "ok" | "error"; children: ReactNode }) {
  return (
    <div className={cx(styles.box, styles[kind])} role={kind === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}
