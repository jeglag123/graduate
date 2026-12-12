import type { RefObject } from "react";
import {
  FileSearch,
  RefreshCw,
  SlidersHorizontal,
  Timer,
  TriangleAlert,
} from "lucide-react";

import type { SearchDraft } from "../../types/api";
import { FieldMessage, INPUT_CLASS } from "./SearchFieldPrimitives";

interface SearchOptionsProps {
  value: SearchDraft;
  onChange: (next: SearchDraft) => void;
  timeoutId: string;
  timeoutError?: string;
  timeoutRef: RefObject<HTMLInputElement | null>;
}

export function SearchOptions({
  value,
  onChange,
  timeoutId,
  timeoutError,
  timeoutRef,
}: SearchOptionsProps) {
  function update<K extends keyof SearchDraft>(
    field: K,
    next: SearchDraft[K],
  ) {
    onChange({ ...value, [field]: next });
  }

  return (
    <details className="group rounded-[7px] border border-line bg-surface-strong/55">
      <summary className="flex min-h-11 cursor-pointer list-none items-center gap-2 px-3 text-sm font-medium text-ink outline-none transition-colors hover:bg-surface-strong focus-visible:ring-2 focus-visible:ring-accent/35">
        <SlidersHorizontal
          size={15}
          strokeWidth={1.8}
          aria-hidden="true"
        />
        高级设置
        <span className="ml-auto text-[11px] font-normal text-ink-faint">
          缓存、引用与质量
        </span>
      </summary>
      <div className="space-y-4 border-t border-line px-3 py-3">
      <div>
        <label
          htmlFor={timeoutId}
          className="mb-2 flex items-center gap-1.5 text-sm font-medium text-ink"
        >
          <Timer size={15} strokeWidth={1.8} aria-hidden="true" />
          总超时
        </label>
        <div className="relative">
          <input
            ref={timeoutRef}
            id={timeoutId}
            name="timeoutSeconds"
            type="number"
            inputMode="decimal"
            min={0.1}
            max={300}
            step={1}
            value={value.timeoutSeconds}
            onChange={(event) =>
              update("timeoutSeconds", event.target.value)
            }
            aria-invalid={Boolean(timeoutError)}
            aria-describedby={
              timeoutError
                ? `${timeoutId}-error`
                : `${timeoutId}-hint`
            }
            className={`${INPUT_CLASS} pr-14`}
          />
          <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-ink-muted">
            秒
          </span>
        </div>
        <FieldMessage
          id={
            timeoutError
              ? `${timeoutId}-error`
              : `${timeoutId}-hint`
          }
          error={timeoutError}
        >
          默认 30 秒；超时会停止等待并保留已生成的任务状态。
        </FieldMessage>
      </div>

      <div className="grid gap-2 sm:grid-cols-2">
        <label className="flex min-h-[58px] cursor-pointer items-start gap-3 rounded-[7px] border border-line bg-surface px-3 py-2.5 transition-colors hover:border-line-strong focus-within:ring-2 focus-within:ring-accent/25">
          <input
            type="checkbox"
            checked={value.forceRefresh}
            onChange={(event) =>
              update("forceRefresh", event.target.checked)
            }
            className="mt-1 h-4 w-4 accent-accent"
          />
          <span>
            <span className="flex items-center gap-1.5 text-sm font-medium text-ink">
              <RefreshCw size={13} strokeWidth={1.8} aria-hidden="true" />
              强制刷新
            </span>
            <span className="mt-1 block text-[11px] leading-5 text-ink-muted">
              跳过本次响应缓存，适合验证最新数据。
            </span>
          </span>
        </label>
        <label className="flex min-h-[58px] cursor-pointer items-start gap-3 rounded-[7px] border border-line bg-surface px-3 py-2.5 transition-colors hover:border-line-strong focus-within:ring-2 focus-within:ring-accent/25">
          <input
            type="checkbox"
            checked={value.includeReferences}
            onChange={(event) =>
              update("includeReferences", event.target.checked)
            }
            className="mt-1 h-4 w-4 accent-accent"
          />
          <span>
            <span className="flex items-center gap-1.5 text-sm font-medium text-ink">
              <FileSearch
                size={13}
                strokeWidth={1.8}
                aria-hidden="true"
              />
              引用元数据
            </span>
            <span className="mt-1 block text-[11px] leading-5 text-ink-muted">
              会请求 Semantic Scholar 嵌套引用；关闭可降低成本。
            </span>
          </span>
        </label>
        <label className="flex min-h-[58px] cursor-pointer items-start gap-3 rounded-[7px] border border-line bg-surface px-3 py-2.5 transition-colors hover:border-line-strong focus-within:ring-2 focus-within:ring-accent/25">
          <input
            type="checkbox"
            name="includeLowQuality"
            checked={value.includeLowQuality}
            onChange={(event) =>
              update("includeLowQuality", event.target.checked)
            }
            className="mt-1 h-4 w-4 accent-accent"
          />
          <span>
            <span className="flex items-center gap-1.5 text-sm font-medium text-ink">
              <TriangleAlert
                size={13}
                strokeWidth={1.8}
                aria-hidden="true"
              />
              包含低质量记录
            </span>
            <span className="mt-1 block text-[11px] leading-5 text-ink-muted">
              默认关闭；开启后保留封面、目录等被质量门过滤的记录。
            </span>
          </span>
        </label>
      </div>
      <p className="text-[11px] leading-5 text-ink-faint">
        引用元数据会增加响应体和外部请求耗时；关闭后仍可查看其他分析，但引用图可能为空。
      </p>
      </div>
    </details>
  );
}
