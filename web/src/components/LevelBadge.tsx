import { cx } from "./cx";
import styles from "./LevelBadge.module.css";

export type Level = "low" | "medium" | "high";

const words: Record<Level, string> = { low: "Low", medium: "Medium", high: "High" };
const filled: Record<Level, number> = { low: 1, medium: 2, high: 3 };

/** The word carries the meaning. The blocks repeat it by count, never by colour. */
export function LevelBadge({ level, large = false }: { level: Level; large?: boolean }) {
  return (
    <span className={cx(styles.level, large && styles.large)}>
      <span className={styles.blocks} aria-hidden="true">
        {[1, 2, 3].map((block) => (
          <i key={block} className={cx(block <= filled[level] && styles.on)} />
        ))}
      </span>
      <b>{words[level]}</b>
    </span>
  );
}
