/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

export type QueryResult = Record<string, unknown>;

const FETCH_OPTIONS: RequestInit = { credentials: "include" };

export const GENERIC_USER_ERROR = "程序出现未知问题，请联系管理员处理";
export const TIMEOUT_USER_ERROR =
  "查询耗时较长，服务暂时无响应，请稍后重试";
export const RATE_LIMIT_USER_ERROR = "请求过于频繁，请稍后再试";
export const USER_VALIDATION_ERROR = "问题不能为空";
export const USER_QUESTION_TOO_LONG = "问题长度不能超过50字";
export const MAX_QUESTION_LENGTH = 50;

export async function postQuery(question: string): Promise<{
  ok: boolean;
  result?: QueryResult;
  error?: string;
}> {
  const res = await fetch("/api/query", {
    ...FETCH_OPTIONS,
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) {
    await res.text().catch(() => {});
    if (res.status === 429) {
      return { ok: false, error: RATE_LIMIT_USER_ERROR };
    }
    if (res.status === 502 || res.status === 503 || res.status === 504) {
      return { ok: false, error: TIMEOUT_USER_ERROR };
    }
    return { ok: false, error: GENERIC_USER_ERROR };
  }
  try {
    return (await res.json()) as {
      ok: boolean;
      result?: QueryResult;
      error?: string;
    };
  } catch {
    return { ok: false, error: GENERIC_USER_ERROR };
  }
}
