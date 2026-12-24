import Link from "next/link";
import type { ComponentProps } from "react";
import { cx } from "./cx";
import styles from "./Button.module.css";

interface Look {
  variant?: "primary" | "quiet" | "link";
  /** Fill the width of the container. */
  wide?: boolean;
}

function look({ variant = "primary", wide = false }: Look, className?: string) {
  return cx(variant === "link" ? styles.link : styles.button, variant === "quiet" && styles.quiet, wide && styles.wide, className);
}

/** Does something on this page. Use ButtonLink to go somewhere. */
export function Button({ variant, wide, className, type = "button", ...rest }: Look & ComponentProps<"button">) {
  return <button {...rest} type={type} className={look({ variant, wide }, className)} />;
}

export function ButtonLink({ variant, wide, className, ...rest }: Look & ComponentProps<typeof Link>) {
  return <Link {...rest} className={look({ variant, wide }, className)} />;
}
