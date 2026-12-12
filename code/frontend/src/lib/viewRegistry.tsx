import {
  FileStack,
  GitBranch,
  LayoutDashboard,
  Lightbulb,
  Network,
  TrendingUp,
  type LucideIcon,
} from "lucide-react";

import {
  ANALYSIS_VIEW_IDS,
  type AnalysisViewId,
} from "./analysisViewIds";

export interface AnalysisViewDefinition {
  id: AnalysisViewId;
  label: string;
  navigationLabel: string;
  description: string;
  icon: LucideIcon;
}

export interface ResultViewDefinition {
  id: AnalysisViewId;
  label: string;
  icon: LucideIcon;
}

type NonOverviewAnalysisViewId = Exclude<AnalysisViewId, "overview">;

const VIEW_DEFINITIONS: Record<
  AnalysisViewId,
  Omit<AnalysisViewDefinition, "id">
> = {
  overview: {
    label: "概览",
    navigationLabel: "结果概览",
    description: "核心指标、来源健康与代表性论文",
    icon: LayoutDashboard,
  },
  trends: {
    label: "趋势",
    navigationLabel: "趋势与增长",
    description: "年度论文量、新兴词与增长窗口",
    icon: TrendingUp,
  },
  keywords: {
    label: "关键词",
    navigationLabel: "关键词脉络",
    description: "高频词、共现关系与代表论文",
    icon: Network,
  },
  citations: {
    label: "引用",
    navigationLabel: "引用网络",
    description: "核心节点、引用方向与覆盖诊断",
    icon: GitBranch,
  },
  topics: {
    label: "选题",
    navigationLabel: "选题线索",
    description: "明示指标支撑的候选研究方向",
    icon: Lightbulb,
  },
  papers: {
    label: "论文",
    navigationLabel: "论文清单",
    description: "完整元数据、摘要与详情抽屉",
    icon: FileStack,
  },
};

export const VIEW_REGISTRY: AnalysisViewDefinition[] =
  ANALYSIS_VIEW_IDS.map((id) => ({
    id,
    ...VIEW_DEFINITIONS[id],
  }));

export const RESULT_VIEW_DEFINITIONS: ResultViewDefinition[] =
  VIEW_REGISTRY.map(({ id, label, icon }) => ({
    id,
    label,
    icon,
  }));

export const ANALYSIS_VIEWS = VIEW_REGISTRY.filter(
  (
    view,
  ): view is AnalysisViewDefinition & {
    id: NonOverviewAnalysisViewId;
  } => view.id !== "overview",
);
