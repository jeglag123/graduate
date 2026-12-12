import { useMemo } from "react";
import {
  CircleHelp,
  Layers3,
  Network,
  TrendingUp,
} from "lucide-react";

import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import {
  buildDirectionCsv,
  buildTopicCsv,
  csvFileName,
} from "../../lib/csv";
import type { DirectionPaperScope } from "../../lib/directionScope";
import {
  buildDirectionTodo,
  directionTodoKey,
  type DirectionTodo,
} from "../../lib/directionTodos";
import { indexPapers } from "../../lib/paperCollection";
import type {
  DirectionRecommendation,
  DirectionType,
  Paper,
  SearchResult,
} from "../../types/api";
import { DirectionCard } from "./DirectionCard";
import { LegacyTopicList } from "./LegacyTopicList";

interface TopicsViewProps {
  result: SearchResult;
  jobId?: string;
  onSelectPaper: (paper: Paper) => void;
  onExploreDirection?: (scope: DirectionPaperScope) => void;
  directionTodos?: readonly DirectionTodo[];
  onAddDirectionTodo?: (todo: DirectionTodo) => void;
  onRemoveDirectionTodo?: (id: string) => void;
}

const DIRECTION_GROUPS: Array<{
  type: DirectionType;
  label: string;
  description: string;
  icon: typeof TrendingUp;
}> = [
  {
    type: "emerging",
    label: "新兴方向",
    description: "由近期增长与关键词覆盖驱动的阅读线索。",
    icon: TrendingUp,
  },
  {
    type: "bridging",
    label: "交叉方向",
    description: "由高中心性关键词共现形成的相邻主题连接。",
    icon: Network,
  },
  {
    type: "foundational",
    label: "基础方向",
    description: "由稳定覆盖、图中位置和引用证据支撑。",
    icon: Layers3,
  },
];

export function TopicsView({
  result,
  jobId,
  onSelectPaper,
  onExploreDirection = () => {},
  directionTodos = [],
  onAddDirectionTodo = () => {},
  onRemoveDirectionTodo = () => {},
}: TopicsViewProps) {
  const paperIndex = useMemo(
    () => indexPapers(result.papers),
    [result.papers],
  );
  const directions = Array.isArray(
    result.direction_recommendations,
  )
    ? result.direction_recommendations
    : [];
  const suggestions = Array.isArray(result.suggestions)
    ? result.suggestions
    : [];
  const readinessMessages = Array.isArray(
    result.diagnostics?.direction_readiness_messages,
  )
    ? result.diagnostics.direction_readiness_messages
    : [];
  const csvContent =
    directions.length > 0
      ? buildDirectionCsv(directions)
      : buildTopicCsv(suggestions);
  const todoDirectionIds = new Set(
    directionTodos
      .filter((todo) => todo.jobId === result.job_id)
      .map((todo) => todo.directionId),
  );

  function toggleDirectionTodo(direction: DirectionRecommendation) {
    const key = directionTodoKey(
      result.job_id,
      direction.direction_id,
    );
    if (todoDirectionIds.has(direction.direction_id)) {
      onRemoveDirectionTodo(key);
      return;
    }
    onAddDirectionTodo(
      buildDirectionTodo({
        jobId: result.job_id,
        query: result.query,
        direction,
        paperIndex,
      }),
    );
  }

  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="topics-view-heading"
    >
      <div className="flex flex-col gap-3 border-b border-line px-5 py-5 sm:flex-row sm:items-start sm:justify-between sm:px-6">
        <div className="min-w-0">
          <h2
            id="topics-view-heading"
            className="text-[17px] font-semibold text-ink"
          >
            方向发现
          </h2>
          <p className="mt-1 max-w-[76ch] text-sm leading-6 text-ink-muted">
            从当前检索样本组织新兴、交叉与基础方向。每张卡片都保留趋势、图中心性、引用和代表论文依据。
          </p>
          <p className="mt-1 max-w-[76ch] text-[11px] leading-5 text-ink-faint">
            三类方向均为候选阅读线索，不是对未研究领域的断言。
          </p>
        </div>
        {jobId ? (
          <CsvDownloadButton
            content={csvContent}
            filename={csvFileName(
              jobId,
              result.query.topic,
              "topics",
            )}
            label="选题"
          />
        ) : null}
      </div>

      <div className="grid divide-y divide-line lg:grid-cols-3 lg:divide-x lg:divide-y-0">
        {DIRECTION_GROUPS.map((group) => (
          <DirectionGroup
            key={group.type}
            type={group.type}
            label={group.label}
            description={group.description}
            icon={group.icon}
            directions={directions.filter(
              (direction) =>
                direction.direction_type === group.type,
            )}
            readinessMessages={readinessMessages}
            paperIndex={paperIndex}
            onSelectPaper={onSelectPaper}
            onExploreDirection={onExploreDirection}
            todoDirectionIds={todoDirectionIds}
            onToggleDirectionTodo={toggleDirectionTodo}
          />
        ))}
      </div>

      {directions.length === 0 && suggestions.length > 0 ? (
        <div className="border-t border-line">
          <div className="border-b border-line bg-surface-strong px-5 py-3 sm:px-6">
            <h3 className="text-xs font-semibold text-ink">
              旧版关键词线索
            </h3>
            <p className="mt-1 text-[11px] leading-5 text-ink-muted">
              当前结果尚无方向卡片字段，继续展示原有单关键词线索。
            </p>
          </div>
          <LegacyTopicList
            suggestions={suggestions}
            paperIndex={paperIndex}
            onSelectPaper={onSelectPaper}
          />
        </div>
      ) : null}

      {directions.length === 0 && suggestions.length === 0 ? (
        <EmptyDirections messages={readinessMessages} />
      ) : null}
    </section>
  );
}

function DirectionGroup({
  type,
  label,
  description,
  icon: Icon,
  directions,
  readinessMessages,
  paperIndex,
  onSelectPaper,
  onExploreDirection,
  todoDirectionIds,
  onToggleDirectionTodo,
}: {
  type: DirectionType;
  label: string;
  description: string;
  icon: typeof TrendingUp;
  directions: DirectionRecommendation[];
  readinessMessages: string[];
  paperIndex: Map<string, Paper>;
  onSelectPaper: (paper: Paper) => void;
  onExploreDirection: (scope: DirectionPaperScope) => void;
  todoDirectionIds: Set<string>;
  onToggleDirectionTodo: (direction: DirectionRecommendation) => void;
}) {
  const message = readinessMessages.find((item) =>
    item.startsWith(`${label}数据不足`),
  );
  return (
    <section
      className="min-w-0 p-5 sm:p-6"
      aria-labelledby={`direction-group-${type}`}
      data-direction-type={type}
    >
      <div className="flex items-start gap-3">
        <span className="grid h-8 w-8 shrink-0 place-items-center rounded-[6px] border border-line bg-surface-strong text-ink-muted">
          <Icon size={15} strokeWidth={1.8} aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3
              id={`direction-group-${type}`}
              className="text-sm font-semibold text-ink"
            >
              {label}
            </h3>
            <span className="rounded-[4px] border border-line bg-surface px-1.5 py-0.5 text-[10px] tabular-nums text-ink-faint">
              {directions.length}
            </span>
          </div>
          <p className="mt-1 text-[11px] leading-5 text-ink-muted">
            {description}
          </p>
        </div>
      </div>

      <div className="mt-4 space-y-3">
        {directions.length > 0 ? (
          directions.map((direction) => (
            <DirectionCard
              key={direction.direction_id}
              direction={direction}
              paperIndex={paperIndex}
              onSelectPaper={onSelectPaper}
              onExploreDirection={onExploreDirection}
              todoState={
                todoDirectionIds.has(direction.direction_id)
                  ? "added"
                  : "available"
              }
              onToggleTodo={() => onToggleDirectionTodo(direction)}
            />
          ))
        ) : (
          <div className="border border-dashed border-line-strong px-3 py-4">
            <p className="text-xs font-medium text-ink">
              当前数据未形成此类方向
            </p>
            <p className="mt-1 text-[10px] leading-5 text-ink-muted">
              {message ??
                "需要更多一致的趋势、关键词图节点和可追溯代表论文。"}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

function EmptyDirections({ messages }: { messages: string[] }) {
  return (
    <div className="border-t border-line px-5 py-8 sm:px-6">
      <CircleHelp
        size={25}
        strokeWidth={1.6}
        className="text-ink-faint"
        aria-hidden="true"
      />
      <h3 className="mt-3 text-sm font-semibold text-ink">
        暂无候选方向
      </h3>
      <ul className="mt-3 space-y-2 text-xs leading-5 text-ink-muted">
        {messages.length > 0 ? (
          messages.map((message) => (
            <li key={message}>{message}</li>
          ))
        ) : (
          <li>
            可以扩大年份范围、增加来源或提高返回上限后重新检索。
          </li>
        )}
      </ul>
    </div>
  );
}
