/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

import { motion } from "framer-motion";

type Props = {
  candidates: string[];
  disabled?: boolean;
  onSelect: (term: string) => void;
};

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.06, delayChildren: 0.05 },
  },
};

const item = {
  hidden: { opacity: 0, y: 10, scale: 0.98 },
  show: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 380, damping: 28 },
  },
};

export function CandidateList({ candidates, disabled, onSelect }: Props) {
  if (!candidates.length) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="mt-6 rounded-2xl border border-amber-200 bg-amber-50/80 p-4 shadow-sm md:p-5"
    >
      <p className="font-serif-display mb-1 text-base font-semibold text-zinc-900">
        库内标准中文术语（请点选一项）
      </p>
      <p className="mb-4 text-sm leading-relaxed text-zinc-600">
        您输入的表述可能与数据库中的规范名称不完全一致。点击下方候选后，系统会按该标准名重新查询并给出结果。
      </p>
      <motion.ul
        variants={container}
        initial="hidden"
        animate="show"
        className="grid gap-2 sm:grid-cols-2"
      >
        {candidates.map((c, i) => (
          <motion.li key={`${c}-${i}`} variants={item} layout>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onSelect(c)}
              className="group flex w-full items-center gap-3 rounded-xl border border-zinc-200 bg-white px-4 py-3.5 text-left text-sm text-zinc-900 shadow-sm transition hover:border-brand-red/50 hover:bg-red-50/50 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-red/10 text-xs font-semibold text-brand-red">
                {i + 1}
              </span>
              <span className="min-w-0 flex-1 font-medium leading-snug">{c}</span>
              <motion.span
                className="text-zinc-400 opacity-0 transition group-hover:opacity-100"
                initial={false}
              >
                →
              </motion.span>
            </button>
          </motion.li>
        ))}
      </motion.ul>
    </motion.div>
  );
}
