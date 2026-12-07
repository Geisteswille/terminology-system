/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

import { AnimatePresence, motion } from "framer-motion";
import type { QueryResult } from "../api";
import { KnowledgeGraph } from "./KnowledgeGraph";

function isArabicHeavy(text: string): boolean {
  return /[\u0600-\u06FF]/.test(text);
}

type RowProps = { label: string; value: string; rtl?: boolean; mono?: boolean };

function Row({ label, value, rtl, mono }: RowProps) {
  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-xl border border-zinc-200 bg-zinc-50/80 p-4"
    >
      <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-zinc-500">
        {label}
      </p>
      <div
        dir={rtl ? "rtl" : "ltr"}
        className={`text-[15px] leading-relaxed text-zinc-900 ${rtl ? "font-arabic text-right" : ""} ${mono ? "font-mono text-sm text-zinc-700" : ""}`}
      >
        {value}
      </div>
    </motion.div>
  );
}

const hiddenKeys = new Set(["_concept_label", "graph"]);

type Props = {
  result: QueryResult | null;
  candidatesOpen?: boolean;
  onGraphNodeSelect?: (term: string) => void;
};

export function ResultView({ result, candidatesOpen, onGraphNodeSelect }: Props) {
  if (!result) return null;

  const entries = Object.entries(result).filter(([k]) => !hiddenKeys.has(k));

  const status = result.status;
  const hint = result.message;
  const term = result.term;
  const category = result.category;
  const explanation = result.explanation;
  const graph = result.graph;
  const conceptLabel =
    typeof result["_concept_label"] === "string" && result["_concept_label"].trim()
      ? String(result["_concept_label"]).trim()
      : null;

  const isYes = status === "found";
  const isAmbiguous = status === "ambiguous";
  const isNo = status === "not_found";
  const statusLabel =
    status === "found"
      ? "是"
      : status === "ambiguous"
        ? "不确定"
        : status === "not_found"
          ? "否"
          : String(status ?? "");

  const termStr = typeof term === "string" ? term.trim() : "";
  const showTermRow =
    !!termStr && !(conceptLabel && termStr === conceptLabel);
  const termRowLabel =
    conceptLabel && termStr !== conceptLabel ? "当前输出（译名 / 显示用语）" : "术语";

  if (candidatesOpen) {
    return (
      <AnimatePresence mode="wait">
        <motion.div
          key={`ambiguous-${JSON.stringify(result)}`}
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
          className="mt-8 space-y-4"
        >
          {typeof status === "string" && (
            <div
              className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ${
                isYes
                  ? "bg-emerald-100 text-emerald-800 ring-1 ring-emerald-200"
                  : isAmbiguous
                    ? "bg-amber-100 text-amber-900 ring-1 ring-amber-200"
                    : isNo
                      ? "bg-zinc-100 text-zinc-700 ring-1 ring-zinc-200"
                      : "bg-red-50 text-red-800 ring-1 ring-red-200"
              }`}
            >
              数据库中是否存在：{statusLabel}
            </div>
          )}
          <p className="text-sm leading-relaxed text-zinc-600">
            {typeof hint === "string" && hint.trim()
              ? hint
              : "系统根据语义检索到多个相近的标准术语，请在下方点选与您意图一致的一项。"}
          </p>
        </motion.div>
      </AnimatePresence>
    );
  }

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={JSON.stringify(result)}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -8 }}
        transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
        className="mt-8 space-y-4"
      >
        {typeof status === "string" && (
          <div
            className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ${
              isYes
                ? "bg-emerald-100 text-emerald-800 ring-1 ring-emerald-200"
                : isAmbiguous
                  ? "bg-amber-100 text-amber-900 ring-1 ring-amber-200"
                  : isNo
                    ? "bg-zinc-100 text-zinc-700 ring-1 ring-zinc-200"
                    : "bg-red-50 text-red-800 ring-1 ring-red-200"
            }`}
          >
            数据库中是否存在：{statusLabel}
          </div>
        )}

        {conceptLabel && (
          <motion.div
            layout
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className={`rounded-2xl border p-5 shadow-sm ${
              isYes
                ? "border-emerald-200/80 bg-emerald-50/70"
                : "border-brand-red/25 bg-red-50/60"
            }`}
          >
            <p
              className={`mb-2 text-xs font-semibold uppercase tracking-wide ${
                isYes ? "text-emerald-800/90" : "text-brand-dark/90"
              }`}
            >
              标准术语（数据库中文名）
            </p>
            <p className="font-serif-display text-2xl tracking-tight text-zinc-900 md:text-[1.65rem]">
              {conceptLabel}
            </p>
            <p className="mt-2 text-sm text-zinc-600">
              即知识库中的规范名称；您输入的检索词可能与该名称表述不同，但指向同一概念。
            </p>
          </motion.div>
        )}

        {typeof category === "string" && category && (
          <Row label="类别" value={String(category)} />
        )}

        {showTermRow && (
          <Row
            label={termRowLabel}
            value={termStr}
            rtl={isArabicHeavy(termStr)}
          />
        )}

        {typeof explanation === "string" && explanation && (
          <Row
            label="解释"
            value={String(explanation)}
            rtl={isArabicHeavy(String(explanation))}
          />
        )}

        <KnowledgeGraph graph={graph} onNodeSelect={onGraphNodeSelect} />

        {typeof hint === "string" && hint && !isYes && (
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950"
          >
            {hint}
          </motion.p>
        )}

        {entries
          .filter(
            ([k]) =>
              ![
                "status",
                "term",
                "category",
                "explanation",
                "message",
                "candidates",
                "graph",
              ].includes(k),
          )
          .map(([k, v]) => (
            <Row
              key={k}
              label={k}
              value={
                typeof v === "object" && v !== null
                  ? JSON.stringify(v, null, 2)
                  : String(v)
              }
              mono={typeof v === "object"}
            />
          ))}
      </motion.div>
    </AnimatePresence>
  );
}
