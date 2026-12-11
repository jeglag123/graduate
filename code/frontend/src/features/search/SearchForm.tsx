import { useEffect, useId, useRef, useState } from "react";
import {
  ArrowRight,
  CalendarDays,
  Check,
  Hash,
  LoaderCircle,
  Search,
  SlidersHorizontal,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { SOURCE_DEFINITIONS } from "../../lib/sources";
import {
  type SearchDraft,
  type SearchRequestPayload,
  type SourceId,
} from "../../types/api";

interface SearchFormProps {
  value: SearchDraft;
  onChange: (next: SearchDraft) => void;
  onSubmit: (payload: SearchRequestPayload) => void | Promise<void>;
  isSubmitting: boolean;
  serverFieldErrors?: Record<string, string>;
}

type FieldName = "topic" | "startYear" | "endYear" | "sources" | "limit";
type FormErrors = Partial<Record<FieldName, string>>;

const MIN_YEAR = 1900;
const MAX_YEAR = 2100;
const MAX_LIMIT = 1000;

const INPUT_CLASS =
  "h-11 w-full rounded-[7px] border border-line bg-surface px-3 text-sm text-ink shadow-[0_1px_1px_rgba(23,34,29,0.03)] outline-none transition-[border-color,box-shadow,background-color] duration-200 placeholder:text-ink-faint hover:border-line-strong focus:border-accent focus:ring-2 focus:ring-accent/20 disabled:cursor-not-allowed disabled:bg-surface-strong disabled:text-ink-muted";

export function SearchForm({
  value,
  onChange,
  onSubmit,
  isSubmitting,
  serverFieldErrors,
}: SearchFormProps) {
  const baseId = useId();
  const [errors, setErrors] = useState<FormErrors>({});
  const topicRef = useRef<HTMLInputElement>(null);
  const startYearRef = useRef<HTMLInputElement>(null);
  const endYearRef = useRef<HTMLInputElement>(null);
  const limitRef = useRef<HTMLInputElement>(null);
  const sourcesRef = useRef<HTMLFieldSetElement>(null);

  useEffect(() => {
    if (!serverFieldErrors) {
      return;
    }
    const mapped = mapServerErrors(serverFieldErrors);
    setErrors((current) => ({ ...current, ...mapped }));
    const firstError = getFirstError(mapped);
    if (firstError) {
      focusField(firstError, {
        topic: topicRef,
        startYear: startYearRef,
        endYear: endYearRef,
        sources: sourcesRef,
        limit: limitRef,
      });
    }
  }, [serverFieldErrors]);

  function updateField<K extends keyof SearchDraft>(
    field: K,
    nextValue: SearchDraft[K],
  ) {
    onChange({ ...value, [field]: nextValue });
    const errorField = fieldToErrorField(field);
    if (errorField) {
      setErrors((current) => ({ ...current, [errorField]: undefined }));
    }
  }

  function toggleSource(source: SourceId) {
    const selected = value.sources.includes(source);
    updateField(
      "sources",
      selected
        ? value.sources.filter((item) => item !== source)
        : [...value.sources, source],
    );
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateDraft(value);
    setErrors(nextErrors);

    const firstError = getFirstError(nextErrors);
    if (firstError) {
      focusField(firstError, {
        topic: topicRef,
        startYear: startYearRef,
        endYear: endYearRef,
        sources: sourcesRef,
        limit: limitRef,
      });
      return;
    }

    const payload: SearchRequestPayload = {
      topic: value.topic.trim(),
      start_year: Number(value.startYear),
      end_year: Number(value.endYear),
      sources: value.sources,
      limit_per_source: Number(value.limitPerSource),
      timeout_seconds: 30,
      force_refresh: false,
    };
    void onSubmit(payload);
  }

  const topicId = `${baseId}-topic`;
  const startYearId = `${baseId}-start-year`;
  const endYearId = `${baseId}-end-year`;
  const limitId = `${baseId}-limit`;
  const errorSummary = Object.values(errors).filter(Boolean);

  return (
    <section className="workspace-panel overflow-hidden">
      <div className="flex flex-col gap-3 border-b border-line px-5 py-4 sm:flex-row sm:items-start sm:justify-between sm:px-6">
        <div className="min-w-0">
          <h2 className="text-[17px] font-semibold tracking-[-0.015em] text-ink">
            检索配置
          </h2>
          <p className="mt-1 max-w-[62ch] text-sm leading-6 text-ink-muted">
            选择一个明确的研究方向。系统会并行检索所选来源，再统一去重和分析。
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2 self-start rounded-[6px] border border-line bg-surface-strong px-2.5 py-1.5 text-xs text-ink-muted">
          <SlidersHorizontal
            size={14}
            strokeWidth={1.8}
            aria-hidden="true"
          />
          <span>本地任务</span>
        </div>
      </div>

      <form
        className="px-5 py-5 sm:px-6"
        onSubmit={handleSubmit}
        noValidate
        aria-busy={isSubmitting}
      >
        <fieldset
          disabled={isSubmitting}
          className="min-w-0 space-y-4 disabled:opacity-80"
        >
          <div>
            <label
              htmlFor={topicId}
              className="mb-2 flex items-center justify-between gap-3 text-sm font-medium text-ink"
            >
              <span>
                研究主题 <span className="text-danger">*</span>
              </span>
              <span className="text-[11px] font-normal tabular-nums text-ink-faint">
                {value.topic.length}/240
              </span>
            </label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint"
                size={17}
                strokeWidth={1.8}
                aria-hidden="true"
              />
              <input
                ref={topicRef}
                id={topicId}
                name="topic"
                type="text"
                value={value.topic}
                onChange={(event) => updateField("topic", event.target.value)}
                maxLength={240}
                autoComplete="off"
                placeholder="例如：microservice reliability"
                aria-invalid={Boolean(errors.topic)}
                aria-describedby={
                  errors.topic ? `${topicId}-error` : `${topicId}-hint`
                }
                className={`${INPUT_CLASS} pl-10`}
              />
            </div>
            {errors.topic ? (
              <p
                id={`${topicId}-error`}
                className="mt-2 text-xs font-medium text-danger"
              >
                {errors.topic}
              </p>
            ) : (
              <p
                id={`${topicId}-hint`}
                className="mt-2 text-xs leading-5 text-ink-muted"
              >
                支持英文主题；中文主题会在结果中保留原文。
              </p>
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor={startYearId}
                className="mb-2 flex items-center gap-1.5 text-sm font-medium text-ink"
              >
                <CalendarDays
                  size={15}
                  strokeWidth={1.8}
                  aria-hidden="true"
                />
                起始年份
              </label>
              <input
                ref={startYearRef}
                id={startYearId}
                name="startYear"
                type="number"
                inputMode="numeric"
                min={MIN_YEAR}
                max={MAX_YEAR}
                value={value.startYear}
                onChange={(event) =>
                  updateField("startYear", event.target.value)
                }
                aria-invalid={Boolean(errors.startYear)}
                aria-describedby={
                  errors.startYear ? `${startYearId}-error` : undefined
                }
                className={INPUT_CLASS}
              />
              {errors.startYear ? (
                <p
                  id={`${startYearId}-error`}
                  className="mt-2 text-xs font-medium text-danger"
                >
                  {errors.startYear}
                </p>
              ) : null}
            </div>
            <div>
              <label
                htmlFor={endYearId}
                className="mb-2 flex items-center gap-1.5 text-sm font-medium text-ink"
              >
                <CalendarDays
                  size={15}
                  strokeWidth={1.8}
                  aria-hidden="true"
                />
                结束年份
              </label>
              <input
                ref={endYearRef}
                id={endYearId}
                name="endYear"
                type="number"
                inputMode="numeric"
                min={MIN_YEAR}
                max={MAX_YEAR}
                value={value.endYear}
                onChange={(event) =>
                  updateField("endYear", event.target.value)
                }
                aria-invalid={Boolean(errors.endYear)}
                aria-describedby={
                  errors.endYear ? `${endYearId}-error` : undefined
                }
                className={INPUT_CLASS}
              />
              {errors.endYear ? (
                <p
                  id={`${endYearId}-error`}
                  className="mt-2 text-xs font-medium text-danger"
                >
                  {errors.endYear}
                </p>
              ) : null}
            </div>
          </div>

          <fieldset
            ref={sourcesRef}
            tabIndex={-1}
            aria-describedby={
              errors.sources ? `${baseId}-sources-error` : undefined
            }
            className="min-w-0"
          >
            <legend className="mb-2 flex w-full items-center justify-between gap-3 text-sm font-medium text-ink">
              <span>
                数据来源 <span className="text-danger">*</span>
              </span>
              <span className="text-[11px] font-normal text-ink-faint">
                已选 {value.sources.length}/4
              </span>
            </legend>
            <div className="grid gap-2 sm:grid-cols-2">
              {SOURCE_DEFINITIONS.map((source) => {
                const selected = value.sources.includes(source.id);
                return (
                  <label
                    key={source.id}
                    className={[
                      "group flex min-h-[58px] cursor-pointer items-center gap-3 rounded-[7px] border px-3 py-2.5 transition-[border-color,background-color,box-shadow] duration-200 focus-within:ring-2 focus-within:ring-accent/25",
                      selected
                        ? "border-accent/30 bg-accent-soft"
                        : "border-line bg-surface hover:border-line-strong hover:bg-surface-strong",
                    ].join(" ")}
                  >
                    <input
                      type="checkbox"
                      name="sources"
                      value={source.id}
                      checked={selected}
                      onChange={() => toggleSource(source.id)}
                      className="sr-only"
                    />
                    <span
                      className={[
                        "grid h-5 w-5 shrink-0 place-items-center rounded-[5px] border transition-colors duration-200",
                        selected
                          ? "border-accent bg-accent text-white"
                          : "border-line-strong bg-surface text-transparent",
                      ].join(" ")}
                      aria-hidden="true"
                    >
                      <Check size={13} strokeWidth={2.4} />
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium text-ink">
                        {source.label}
                      </span>
                      <span className="mt-0.5 block truncate text-[11px] text-ink-muted">
                        {source.description}
                      </span>
                    </span>
                  </label>
                );
              })}
            </div>
            {errors.sources ? (
              <p
                id={`${baseId}-sources-error`}
                className="mt-2 text-xs font-medium text-danger"
              >
                {errors.sources}
              </p>
            ) : null}
          </fieldset>

          <div>
            <label
              htmlFor={limitId}
              className="mb-2 flex items-center gap-1.5 text-sm font-medium text-ink"
            >
              <Hash size={15} strokeWidth={1.8} aria-hidden="true" />
              每源上限
            </label>
            <div className="relative">
              <input
                ref={limitRef}
                id={limitId}
                name="limitPerSource"
                type="number"
                inputMode="numeric"
                min={1}
                max={MAX_LIMIT}
                value={value.limitPerSource}
                onChange={(event) =>
                  updateField("limitPerSource", event.target.value)
                }
                aria-invalid={Boolean(errors.limit)}
                aria-describedby={
                  errors.limit ? `${limitId}-error` : `${limitId}-hint`
                }
                className={`${INPUT_CLASS} pr-24`}
              />
              <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-ink-muted">
                篇 / 来源
              </span>
            </div>
            {errors.limit ? (
              <p
                id={`${limitId}-error`}
                className="mt-2 text-xs font-medium text-danger"
              >
                {errors.limit}
              </p>
            ) : (
              <p
                id={`${limitId}-hint`}
                className="mt-2 text-xs leading-5 text-ink-muted"
              >
                演示建议 20–50 篇；上限越高，外部 API 等待时间越长。
              </p>
            )}
          </div>
        </fieldset>

        <div
          className="mt-4 flex flex-col gap-3 border-t border-line pt-4 sm:flex-row sm:items-center sm:justify-between"
          aria-live="polite"
        >
          <p className="max-w-[54ch] text-xs leading-5 text-ink-muted">
            {errorSummary.length > 0
              ? `有 ${errorSummary.length} 个字段需要修改。`
              : "提交后会在本地创建后台任务，可随时取消。"}
          </p>
          <Button
            type="submit"
            variant="primary"
            disabled={isSubmitting}
            className="w-full sm:w-auto"
            leadingIcon={
              isSubmitting ? (
                <LoaderCircle
                  className="animate-spin"
                  size={16}
                  strokeWidth={2}
                  aria-hidden="true"
                />
              ) : (
                <Search size={16} strokeWidth={2} aria-hidden="true" />
              )
            }
            trailingIcon={
              isSubmitting ? undefined : (
                <ArrowRight
                  size={15}
                  strokeWidth={2}
                  aria-hidden="true"
                />
              )
            }
          >
            {isSubmitting ? "正在创建任务" : "开始检索"}
          </Button>
        </div>
      </form>
    </section>
  );
}

function validateDraft(draft: SearchDraft): FormErrors {
  const errors: FormErrors = {};
  const topic = draft.topic.trim();
  const startYear = parseInteger(draft.startYear);
  const endYear = parseInteger(draft.endYear);
  const limit = parseInteger(draft.limitPerSource);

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

  return errors;
}

function parseInteger(value: string): number | null {
  if (!/^\d+$/.test(value.trim())) {
    return null;
  }
  const parsed = Number(value);
  return Number.isSafeInteger(parsed) ? parsed : null;
}

function fieldToErrorField(
  field: keyof SearchDraft,
): FieldName | null {
  const map: Record<keyof SearchDraft, FieldName> = {
    topic: "topic",
    startYear: "startYear",
    endYear: "endYear",
    sources: "sources",
    limitPerSource: "limit",
  };
  return map[field] ?? null;
}

function mapServerErrors(
  serverFieldErrors: Record<string, string>,
): FormErrors {
  return {
    topic: serverFieldErrors.topic,
    startYear: serverFieldErrors.start_year,
    endYear: serverFieldErrors.end_year,
    sources: serverFieldErrors.sources,
    limit: serverFieldErrors.limit_per_source,
  };
}

function getFirstError(errors: FormErrors): FieldName | null {
  const order: FieldName[] = [
    "topic",
    "startYear",
    "endYear",
    "sources",
    "limit",
  ];
  return order.find((field) => Boolean(errors[field])) ?? null;
}

function focusField(
  field: FieldName,
  refs: Record<
    FieldName,
    React.RefObject<HTMLInputElement | HTMLFieldSetElement | null>
  >,
) {
  refs[field].current?.focus();
}
