import type {
  PaperCompletenessFilter,
  PaperSortOption,
} from "../../lib/paperCollection";

export interface PaperFilterState {
  year: string;
  source: string;
  minCitations: string;
  completeness: PaperCompletenessFilter;
  sort: PaperSortOption;
}

interface PaperFiltersProps {
  value: PaperFilterState;
  years: number[];
  sources: Array<{ value: string; label: string }>;
  onChange: (patch: Partial<PaperFilterState>) => void;
  directionSortAvailable?: boolean;
}

const SELECT_CLASS =
  "mt-1.5 min-h-10 w-full min-w-0 rounded-[7px] border border-line bg-surface px-3 text-sm text-ink outline-none transition-[border-color,box-shadow] hover:border-line-strong focus:border-accent focus:ring-2 focus:ring-accent/20";

export function PaperFilters({
  value,
  years,
  sources,
  onChange,
  directionSortAvailable = false,
}: PaperFiltersProps) {
  return (
    <div className="grid min-w-0 gap-3 border-b border-line px-5 py-4 sm:grid-cols-2 sm:px-6 xl:grid-cols-5">
      <label className="min-w-0 text-[11px] font-medium text-ink-muted">
        筛选年份
        <select
          value={value.year}
          onChange={(event) => onChange({ year: event.target.value })}
          className={SELECT_CLASS}
        >
          <option value="all">全部年份</option>
          {years.map((year) => (
            <option key={year} value={year}>
              {year}
            </option>
          ))}
        </select>
      </label>

      <label className="min-w-0 text-[11px] font-medium text-ink-muted">
        筛选来源
        <select
          value={value.source}
          onChange={(event) => onChange({ source: event.target.value })}
          className={SELECT_CLASS}
        >
          <option value="all">全部来源</option>
          {sources.map((source) => (
            <option key={source.value} value={source.value}>
              {source.label}
            </option>
          ))}
        </select>
      </label>

      <label className="min-w-0 text-[11px] font-medium text-ink-muted">
        最低被引
        <select
          value={value.minCitations}
          onChange={(event) =>
            onChange({ minCitations: event.target.value })
          }
          className={SELECT_CLASS}
        >
          <option value="0">不限引用</option>
          <option value="10">至少 10 次</option>
          <option value="50">至少 50 次</option>
          <option value="100">至少 100 次</option>
        </select>
      </label>

      <label className="min-w-0 text-[11px] font-medium text-ink-muted">
        筛选元数据
        <select
          value={value.completeness}
          onChange={(event) =>
            onChange({
              completeness: event.target
                .value as PaperCompletenessFilter,
            })
          }
          className={SELECT_CLASS}
        >
          <option value="all">全部完整度</option>
          <option value="complete">元数据完整</option>
          <option value="partial">部分缺失</option>
        </select>
      </label>

      <label className="min-w-0 text-[11px] font-medium text-ink-muted">
        排序方式
        <select
          value={value.sort}
          aria-describedby="paper-direction-sort-help"
          onChange={(event) =>
            onChange({
              sort: event.target.value as PaperSortOption,
            })
          }
          className={SELECT_CLASS}
        >
          <option value="citations_desc">引用数从高到低</option>
          <option value="year_desc">年份从新到旧</option>
          <option value="completeness_desc">完整度优先</option>
          <option value="title_asc">题名顺序</option>
          <option
            value="direction_relevance"
            disabled={!directionSortAvailable}
          >
            与当前方向相关度
          </option>
        </select>
        <span
          id="paper-direction-sort-help"
          className="mt-1 block text-[10px] font-normal leading-4 text-ink-faint"
        >
          {directionSortAvailable
            ? "按关键词、题名/摘要命中、图邻接、引用、年份与完整度排序"
            : "从方向卡片筛选到论文后可用"}
        </span>
      </label>
    </div>
  );
}
