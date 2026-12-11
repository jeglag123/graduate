import { useEffect, useId, useRef, useState } from "react";
import {
  ArrowRight,
  Hash,
  LoaderCircle,
  Search,
  SlidersHorizontal,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import type {
  SearchDraft,
  SearchRequestPayload,
  SourceId,
} from "../../types/api";
import { SourceSelector } from "./SourceSelector";
import { SearchOptions } from "./SearchOptions";
import {
  FieldMessage,
  INPUT_CLASS,
  YearField,
} from "./SearchFieldPrimitives";
import {
  fieldToErrorField,
  focusField,
  getFirstError,
  mapServerErrors,
  MAX_LIMIT,
  validateDraft,
  type FormErrors,
} from "./searchValidation";

interface SearchFormProps {
  value: SearchDraft;
  onChange: (next: SearchDraft) => void;
  onSubmit: (payload: SearchRequestPayload) => void | Promise<void>;
  isSubmitting: boolean;
  serverFieldErrors?: Record<string, string>;
}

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
  const timeoutRef = useRef<HTMLInputElement>(null);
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
        timeout: timeoutRef,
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
        timeout: timeoutRef,
      });
      return;
    }

    void onSubmit({
      topic: value.topic.trim(),
      start_year: Number(value.startYear),
      end_year: Number(value.endYear),
      sources: value.sources,
      limit_per_source: Number(value.limitPerSource),
      timeout_seconds: Number(value.timeoutSeconds),
      force_refresh: value.forceRefresh,
      include_references: value.includeReferences,
    });
  }

  const topicId = `${baseId}-topic`;
  const startYearId = `${baseId}-start-year`;
  const endYearId = `${baseId}-end-year`;
  const limitId = `${baseId}-limit`;
  const timeoutId = `${baseId}-timeout`;
  const sourcesErrorId = `${baseId}-sources-error`;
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
            <FieldMessage
              id={errors.topic ? `${topicId}-error` : `${topicId}-hint`}
              error={errors.topic}
            >
              支持英文主题；中文主题会在结果中保留原文。
            </FieldMessage>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <YearField
              id={startYearId}
              name="startYear"
              label="起始年份"
              value={value.startYear}
              error={errors.startYear}
              inputRef={startYearRef}
              onChange={(next) => updateField("startYear", next)}
            />
            <YearField
              id={endYearId}
              name="endYear"
              label="结束年份"
              value={value.endYear}
              error={errors.endYear}
              inputRef={endYearRef}
              onChange={(next) => updateField("endYear", next)}
            />
          </div>

          <SourceSelector
            selectedSources={value.sources}
            onToggle={toggleSource}
            error={errors.sources}
            errorId={sourcesErrorId}
            fieldsetRef={sourcesRef}
          />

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
            <FieldMessage
              id={errors.limit ? `${limitId}-error` : `${limitId}-hint`}
              error={errors.limit}
            >
              演示建议 20–50 篇；上限越高，外部 API 等待时间越长。
            </FieldMessage>
          </div>

          <SearchOptions
            value={value}
            onChange={(next) => {
              onChange(next);
              if (next.timeoutSeconds !== value.timeoutSeconds) {
                setErrors((current) => ({
                  ...current,
                  timeout: undefined,
                }));
              }
            }}
            timeoutId={timeoutId}
            timeoutError={errors.timeout}
            timeoutRef={timeoutRef}
          />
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
                <ArrowRight size={15} strokeWidth={2} aria-hidden="true" />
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
