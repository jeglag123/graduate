import type { RefObject } from "react";

import type {
  SearchDraft,
  SearchRequestPayload,
} from "../../types/api";

export type FieldName =
  | "topic"
  | "startYear"
  | "endYear"
  | "sources"
  | "limit"
  | "timeout";
export type FormErrors = Partial<Record<FieldName, string>>;

export const MIN_YEAR = 1900;
export const MAX_YEAR = 2100;
export const MAX_LIMIT = 1000;
export const MIN_TIMEOUT = 0.1;
export const MAX_TIMEOUT = 300;

export function validateDraft(draft: SearchDraft): FormErrors {
  const errors: FormErrors = {};
  const topic = draft.topic.trim();
  const startYear = parseInteger(draft.startYear);
  const endYear = parseInteger(draft.endYear);
  const limit = parseInteger(draft.limitPerSource);
  const timeout = parseNumber(draft.timeoutSeconds);

  if (!topic) {
    errors.topic = "请输入研究主题";
  } else if (topic.length > 240) {
    errors.topic = "研究主题不能超过 240 个字符";
  }

  if (startYear === null || startYear < MIN_YEAR || startYear > MAX_YEAR) {
    errors.startYear = `起始年份必须是 ${MIN_YEAR}–${MAX_YEAR} 的整数`;
  }
  if (endYear === null || endYear < MIN_YEAR || endYear > MAX_YEAR) {
    errors.endYear = `结束年份必须是 ${MIN_YEAR}–${MAX_YEAR} 的整数`;
  } else if (startYear !== null && startYear > endYear) {
    errors.endYear = "结束年份不能早于起始年份";
  }
  if (draft.sources.length === 0) {
    errors.sources = "至少选择一个数据来源";
  }
  if (limit === null || limit < 1 || limit > MAX_LIMIT) {
    errors.limit = `每源上限必须是 1–${MAX_LIMIT} 的整数`;
  }
  if (
    timeout === null ||
    timeout < MIN_TIMEOUT ||
    timeout > MAX_TIMEOUT
  ) {
    errors.timeout = `总超时必须是 ${MIN_TIMEOUT}–${MAX_TIMEOUT} 秒`;
  }

  return errors;
}

export function fieldToErrorField(
  field: keyof SearchDraft,
): FieldName | null {
  const map: Record<keyof SearchDraft, FieldName | null> = {
    topic: "topic",
    startYear: "startYear",
    endYear: "endYear",
    sources: "sources",
    limitPerSource: "limit",
    timeoutSeconds: "timeout",
    forceRefresh: null,
    includeReferences: null,
    includeLowQuality: null,
  };
  return map[field] ?? null;
}

export function draftToSearchRequest(
  draft: SearchDraft,
): SearchRequestPayload {
  return {
    topic: draft.topic.trim(),
    start_year: Number(draft.startYear),
    end_year: Number(draft.endYear),
    sources: [...draft.sources],
    limit_per_source: Number(draft.limitPerSource),
    timeout_seconds: Number(draft.timeoutSeconds),
    force_refresh: draft.forceRefresh,
    include_references: draft.includeReferences,
    include_low_quality: draft.includeLowQuality,
  };
}

export function mapServerErrors(
  serverFieldErrors: Record<string, string>,
): FormErrors {
  return {
    topic: serverFieldErrors.topic,
    startYear: serverFieldErrors.start_year,
    endYear: serverFieldErrors.end_year,
    sources: serverFieldErrors.sources,
    limit: serverFieldErrors.limit_per_source,
    timeout: serverFieldErrors.timeout_seconds,
  };
}

export function getFirstError(errors: FormErrors): FieldName | null {
  const order: FieldName[] = [
    "topic",
    "startYear",
    "endYear",
    "sources",
    "limit",
    "timeout",
  ];
  return order.find((field) => Boolean(errors[field])) ?? null;
}

export function focusField(
  field: FieldName,
  refs: Record<
    FieldName,
    RefObject<HTMLInputElement | HTMLFieldSetElement | null>
  >,
) {
  refs[field].current?.focus();
}

function parseInteger(value: string): number | null {
  if (!/^\d+$/.test(value.trim())) {
    return null;
  }
  const parsed = Number(value);
  return Number.isSafeInteger(parsed) ? parsed : null;
}

function parseNumber(value: string): number | null {
  if (!value.trim()) {
    return null;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}
