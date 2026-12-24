import type { SectionId } from "@/navigation";
import { SectionLinks } from "./SectionLinks";
import styles from "./TabBar.module.css";

/** Fixed to the bottom of the screen until the header has room for the same links. */
export function TabBar({ current }: { current?: SectionId }) {
  return <SectionLinks className={styles.tabs} withIcons current={current} />;
}
