import { useId, type ComponentProps, type ReactNode } from "react";
import { cx } from "./cx";
import styles from "./Field.module.css";

interface FieldText {
  label: string;
  hint?: ReactNode;
  /** What to fix. Shown in red, linked to the control and announced. */
  error?: string;
}

/** Everything around the control, shared by Field and Select. */
function useField({ label, hint, error }: FieldText, givenId?: string) {
  const ownId = useId();
  const id = givenId ?? ownId;
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  return {
    control: {
      id,
      "aria-describedby": cx(hint !== undefined && hintId, !!error && errorId) || undefined,
      "aria-invalid": error ? true : undefined,
    },
    wrap: (control: ReactNode) => (
      <div>
        <label htmlFor={id} className={styles.label}>
          {label}
        </label>
        {hint !== undefined && (
          <p id={hintId} className="muted">
            {hint}
          </p>
        )}
        {/* Always in the page, so screen readers notice when the text arrives. */}
        <p id={errorId} role="alert" className={styles.error}>
          {error}
        </p>
        {control}
      </div>
    ),
  };
}

type FieldProps = FieldText & {
  /** For a few digits, such as a number of people. */
  short?: boolean;
} & Omit<ComponentProps<"input">, "aria-describedby" | "aria-invalid">;

export function Field({ label, hint, error, short, id, className, ...input }: FieldProps) {
  const { control, wrap } = useField({ label, hint, error }, id);
  return wrap(<input {...input} {...control} className={cx(styles.control, short && styles.short, className)} />);
}

type SelectProps = FieldText & Omit<ComponentProps<"select">, "aria-describedby" | "aria-invalid">;

/** Pass the choices as <option> children. */
export function Select({ label, hint, error, id, className, ...select }: SelectProps) {
  const { control, wrap } = useField({ label, hint, error }, id);
  return wrap(<select {...select} {...control} className={cx(styles.control, className)} />);
}
