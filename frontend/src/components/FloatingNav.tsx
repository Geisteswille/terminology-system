/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

import { useState } from "react";
import { SITE_TITLE_ZH } from "../siteMeta";
import {
  AnimatePresence,
  motion,
  useMotionValueEvent,
  useScroll,
} from "framer-motion";
import { useScrollSpy } from "../hooks/useScrollSpy";

type SectionNavLink = {
  id: string;
  label: string;
};

const SECTION_IDS = ["query"] as const;

const navLinks: SectionNavLink[] = [
  { id: "query", label: "查询" },
];

const navBtnClass =
  "header-nav-btn rounded-full px-3.5 py-1.5 font-apple text-[13px] font-medium";

function scrollToId(id: string) {
  const el = document.getElementById(id);
  el?.scrollIntoView({ behavior: "smooth", block: "start" });
}

export function FloatingNav() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { scrollY } = useScroll();
  const activeId = useScrollSpy(SECTION_IDS);

  useMotionValueEvent(scrollY, "change", (y) => {
    setScrolled(y > 24);
  });

  const goToSection = (id: string) => {
    setMenuOpen(false);
    scrollToId(id);
  };

  return (
    <div className="pointer-events-none fixed inset-x-0 top-0 z-50 flex justify-center pt-3 sm:pt-4">
      <div className="pointer-events-auto relative w-full max-w-5xl px-3 sm:px-5">
        <motion.div
          layout
          className={`site-header-bar flex items-center justify-between gap-2 rounded-[1.35rem] px-2.5 py-2 sm:gap-4 sm:px-3 sm:py-2.5 ${
            scrolled ? "is-scrolled" : ""
          }`}
          transition={{ type: "spring", stiffness: 420, damping: 36 }}
        >
          <button
            type="button"
            onClick={() => goToSection("query")}
            className="flex min-w-0 flex-1 items-center text-left sm:flex-initial"
          >
            <div className="min-w-0 px-1.5 sm:px-2">
              <div className="font-apple text-[0.95rem] font-semibold leading-tight tracking-tight text-[#1d1d1f] sm:text-[1.05rem]">
                {SITE_TITLE_ZH}
              </div>
            </div>
          </button>

          <nav className="hidden items-center gap-0.5 md:flex">
            {navLinks.map((link) => (
              <button
                key={link.id}
                type="button"
                onClick={() => goToSection(link.id)}
                className={`${navBtnClass} ${activeId === link.id ? "is-active" : ""}`}
              >
                {link.label}
              </button>
            ))}
          </nav>

          <button
            type="button"
            className="header-icon-btn inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-[#1d1d1f] md:hidden"
            aria-expanded={menuOpen}
            aria-label="菜单"
            onClick={() => setMenuOpen((v) => !v)}
          >
            <span className="sr-only">菜单</span>
            <div className="flex flex-col gap-1.5">
              <motion.span
                className="block h-px w-4 bg-current"
                animate={menuOpen ? { rotate: 45, y: 5 } : { rotate: 0, y: 0 }}
                transition={{ duration: 0.22 }}
              />
              <motion.span
                className="block h-px w-4 bg-current"
                animate={menuOpen ? { opacity: 0 } : { opacity: 1 }}
                transition={{ duration: 0.15 }}
              />
              <motion.span
                className="block h-px w-4 bg-current"
                animate={menuOpen ? { rotate: -45, y: -5 } : { rotate: 0, y: 0 }}
                transition={{ duration: 0.22 }}
              />
            </div>
          </button>
        </motion.div>

        <AnimatePresence>
          {menuOpen && (
            <motion.div
              initial={{ opacity: 0, y: -6, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -6, scale: 0.98 }}
              transition={{ duration: 0.22, ease: [0.25, 0.1, 0.25, 1] }}
              className="site-header-menu-glass absolute left-3 right-3 top-[calc(100%+0.5rem)] overflow-hidden rounded-2xl py-1 sm:left-5 sm:right-5 md:hidden"
            >
              {navLinks.map((link) => (
                <button
                  key={link.id}
                  type="button"
                  onClick={() => goToSection(link.id)}
                  className={`header-menu-item w-[calc(100%-1rem)] px-4 py-3 text-left font-apple text-[15px] ${
                    activeId === link.id ? "is-active" : "text-[#424245]"
                  }`}
                >
                  {link.label}
                </button>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
