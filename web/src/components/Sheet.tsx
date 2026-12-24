import type { ComponentProps } from "react";
import { cx } from "./cx";
import styles from "./Sheet.module.css";

type SheetProps = {
  /** Space inside. Leave it off when the content has its own ruled rows. */
  padded?: boolean;
  /** Thick green line across the top. */
  accent?: boolean;
} & ComponentProps<"section">;

/** White paper with a thin border. Give it aria-labelledby when it has a heading. */
export function Sheet({ padded = false, accent = false, className, ...rest }: SheetProps) {
  return <section {...rest} className={cx(styles.sheet, padded && styles.padded, accent && styles.accent, className)} />;
}
