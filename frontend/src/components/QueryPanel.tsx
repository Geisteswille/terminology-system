/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

import { motion } from "framer-motion";

import { SITE_TITLE, SITE_TITLE_ZH } from "../siteMeta";
type Props = {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  loading: boolean;
  disabled?: boolean;
  centered?: boolean;
};

export function QueryPanel({
  value,
  onChange,
  onSubmit,
  loading,
  disabled,
  centered = true,
}: Props) {
  return (
    <motion.section
      id="query"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className={`relative mx-auto flex w-full flex-col overflow-hidden ${
        centered ? "min-h-0 flex-1 justify-center" : "shrink-0"
      }`}
    >
<motion.h2
        className="font-apple mb-2 text-balance text-center text-[clamp(1.25rem,3.5vw,1.875rem)] font-semibold leading-snug tracking-tight text-zinc-800 md:text-2xl"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.06, duration: 0.45 }}
      >
        {SITE_TITLE_ZH}
      </motion.h2>
      <motion.h1
        className="font-serif-display mb-10 text-balance text-center text-[clamp(1.75rem,5vw,2.75rem)] leading-[1.12] tracking-tight text-zinc-900 md:text-4xl"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.08, duration: 0.45 }}
      >
        {SITE_TITLE}
      </motion.h1>

      <motion.div
        className={`relative rounded-2xl${loading ? " query-panel-shell-loading" : ""}`}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.12, duration: 0.45 }}
      >
        {loading && (
          <div
            className="query-marquee-ring pointer-events-none absolute inset-0 z-10 rounded-2xl"
            aria-hidden
          />
        )}
        <div
          className={`query-panel-card relative overflow-hidden rounded-2xl bg-zinc-50 p-4 md:p-5 ${
            loading ? "border-2 border-transparent" : "border border-zinc-200/90"
          }`}
        >
          <div className="mb-2">
            <label htmlFor="q" className="font-apple text-xs font-medium text-zinc-600">
              输入术语或自然语言问题
            </label>
          </div>
          <textarea
            id="q"
            rows={2}
            maxLength={50}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key !== "Enter" || e.shiftKey) return;
              e.preventDefault();
              if (!disabled && !loading && value.trim()) onSubmit();
            }}
            disabled={disabled || loading}
            placeholder="eg：演示本草甲 / 演示本草甲的英文 / 演示本草甲的英语及解释"
            className="mb-4 w-full resize-none rounded-xl border border-zinc-200 bg-white px-4 py-2.5 text-base text-zinc-900 placeholder:text-zinc-400 md:text-sm focus:border-brand-red/45 focus:outline-none focus:ring-2 focus:ring-brand-red/20 disabled:opacity-50"
          />
          <div className="flex flex-wrap items-center justify-end gap-3">
            {loading && (
              <motion.div
                className="mr-auto flex items-center gap-2 text-sm text-zinc-500"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
              >
                <span className="relative flex h-2 w-2">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand-red/60 opacity-75" />
                  <span className="relative inline-flex h-2 w-2 rounded-full bg-brand-red" />
                </span>
                检索与推理中…
              </motion.div>
            )}
            <motion.button
              type="button"
              onClick={onSubmit}
              disabled={disabled || loading || !value.trim()}
              className="font-apple inline-flex w-full items-center justify-center rounded-xl bg-gradient-to-r from-brand-red to-brand-dark px-6 py-2.5 text-sm font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
              whileHover={{ scale: disabled || loading ? 1 : 1.02 }}
              whileTap={{ scale: disabled || loading ? 1 : 0.98 }}
            >
              {loading ? "查询中" : "查询"}
            </motion.button>
          </div>
        </div>
      </motion.div>

    </motion.section>
  );
}
