import { useEffect, useState } from "react";

/** Picks the section whose top is closest above the viewport marker. */
export function useScrollSpy(
  sectionIds: readonly string[],
  markerFraction = 0.32,
) {
  const [activeId, setActiveId] = useState<string>(sectionIds[0] ?? "");

  useEffect(() => {
    const onScroll = () => {
      const doc = document.documentElement;
      const atBottom =
        window.scrollY + window.innerHeight >= doc.scrollHeight - 2;
      if (atBottom) {
        for (let i = sectionIds.length - 1; i >= 0; i -= 1) {
          const id = sectionIds[i];
          if (document.getElementById(id)) {
            setActiveId(id);
            return;
          }
        }
      }

      const marker = window.scrollY + window.innerHeight * markerFraction;
      let current = sectionIds[0] ?? "";
      for (const id of sectionIds) {
        const el = document.getElementById(id);
        if (!el) continue;
        const top = el.getBoundingClientRect().top + window.scrollY;
        if (top - 8 <= marker) current = id;
      }
      setActiveId(current);
    };

    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [sectionIds, markerFraction]);

  return activeId;
}
