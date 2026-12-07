/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

import { useCallback, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

import {
  postQuery,
  GENERIC_USER_ERROR,
  MAX_QUESTION_LENGTH,
  USER_QUESTION_TOO_LONG,
  type QueryResult,
} from "./api";

import { FloatingNav } from "./components/FloatingNav";
import { QueryPanel } from "./components/QueryPanel";
import { ResultView } from "./components/ResultView";
import { CandidateList } from "./components/CandidateList";

function getCandidates(r: QueryResult | null): string[] {
  if (!r || !("candidates" in r)) return [];
  const c = r.candidates;
  return Array.isArray(c) ? (c as string[]).filter(Boolean) : [];
}

function HeroScrollBackdrop() {
  return (
    <div className="pointer-events-none absolute inset-0 z-0" aria-hidden>
      <div className="absolute inset-x-0 top-[100svh] bottom-0 bg-gradient-to-b from-[#f3f3f3] via-white to-[#f4f4f5]" />
    </div>
  );
}

export default function App() {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResult | null>(null);
  const [pendingOriginal, setPendingOriginal] = useState<string | null>(null);
  const lastSubmittedQuestionRef = useRef("");

  const runQuery = useCallback(async (question: string, storeOriginal?: string) => {
    const q = question.trim();
    if (!q) return;

    if (q.length > MAX_QUESTION_LENGTH) {
      setError(USER_QUESTION_TOO_LONG);
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const res = await postQuery(q);

      if (!res.ok) {
        setError(res.error ?? GENERIC_USER_ERROR);
        setResult(null);
        return;
      }

      setResult(res.result ?? null);

      if (storeOriginal !== undefined) {
        setPendingOriginal(storeOriginal);
        lastSubmittedQuestionRef.current = storeOriginal;
      }
    } catch {
      setError(GENERIC_USER_ERROR);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleCandidatePick = useCallback(
    (term: string) => {
      const selected = term.trim();
      if (!selected) return;

      const original = (
        lastSubmittedQuestionRef.current ||
        pendingOriginal ||
        input
      ).trim();

      const question =
        original && !original.startsWith(selected)
          ? `${selected} ${original}`
          : original || selected;

      void runQuery(question, original || selected);
    },
    [pendingOriginal, input, runQuery],
  );

  const handleGraphNodeSelect = useCallback(
    (term: string) => {
      const nextTerm = term.trim();
      if (!nextTerm) return;

      setInput(nextTerm);
      setPendingOriginal(nextTerm);
      void runQuery(nextTerm, nextTerm);
    },
    [runQuery],
  );

  const handleSubmit = () => {
    const q = input.trim();
    lastSubmittedQuestionRef.current = q;
    void runQuery(q, q);
  };

  const candidates = getCandidates(result);
  const showCandidates = candidates.length > 0 && !loading;
  const hasResults = Boolean(error || result || loading);

  return (
    <div className="app-shell flex min-h-dvh flex-col">
      <FloatingNav />

      <section className="relative flex min-h-0 flex-1 flex-col">
        <HeroScrollBackdrop />

        <div
          className={`relative z-10 mx-auto flex w-full max-w-5xl flex-col px-4 pt-28 sm:pt-32 md:px-6 ${
            hasResults ? "pb-10 md:pb-16" : "min-h-0 flex-1 pb-28 sm:pb-32"
          }`}
        >
          <QueryPanel
            value={input}
            onChange={setInput}
            onSubmit={handleSubmit}
            loading={loading}
            centered={!hasResults}
          />

          {hasResults && (
            <div className="mt-6 w-full">
              <AnimatePresence>
                {error && (
                  <motion.div
                    role="alert"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: "auto" }}
                    exit={{ opacity: 0, height: 0 }}
                    className="overflow-hidden rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
                  >
                    {error}
                  </motion.div>
                )}
              </AnimatePresence>

              <ResultView
                result={result}
                candidatesOpen={showCandidates}
                onGraphNodeSelect={handleGraphNodeSelect}
              />

              {showCandidates && (
                <CandidateList
                  candidates={candidates}
                  disabled={loading}
                  onSelect={handleCandidatePick}
                />
              )}
            </div>
          )}
        </div>
      </section>

    </div>
  );
}
