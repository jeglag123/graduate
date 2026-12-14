import type { ReactNode } from "react";
import {
  CircleOff,
  FileText,
  GitFork,
  ListTodo,
  LoaderCircle,
  Search,
  Smartphone,
  Wifi,
} from "lucide-react";

import type { AnalysisViewId } from "../../types/api";
import type { ServiceHealthState } from "../../hooks/useServiceHealth";
import { RESULT_VIEW_DEFINITIONS } from "../../lib/viewRegistry";
import { BrandMark } from "./BrandMark";
import { StatusBadge } from "../ui/StatusBadge";

interface AppShellProps {
  health: ServiceHealthState;
  children: ReactNode;
  activeView: AnalysisViewId;
  analysisAvailable: boolean;
  onSelectView: (view: AnalysisViewId) => void;
  onNewSearch: () => void;
  todoCount?: number;
  onOpenTodos?: () => void;
}

export function AppShell({
  health,
  children,
  activeView,
  analysisAvailable,
  onSelectView,
  onNewSearch,
  todoCount = 0,
  onOpenTodos = () => {},
}: AppShellProps) {
  return (
    <div className="min-h-screen bg-canvas text-ink">
      <a href="#main-content" className="skip-link">
        跳到主要内容
      </a>
      <div className="min-h-screen lg:grid lg:grid-cols-[72px_minmax(0,1fr)]">
        <aside
          className="hidden border-r border-line bg-surface/85 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:items-center lg:py-4"
          aria-label="主导航"
        >
          <a
            href="/"
            onClick={(event) => {
              event.preventDefault();
              onNewSearch();
            }}
            className="grid h-11 w-11 place-items-center rounded-[8px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55 focus-visible:ring-offset-2 focus-visible:ring-offset-surface"
            aria-label="文脉 Research Atlas 首页"
            title="文脉 Research Atlas"
          >
            <BrandMark compact />
          </a>
          <nav className="mt-7 flex w-full flex-col items-center gap-1.5">
            {RESULT_VIEW_DEFINITIONS.map((item) => {
              const Icon = item.icon;
              const active = analysisAvailable && activeView === item.id;
              const disabled =
                !analysisAvailable && item.id !== "overview";
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectView(item.id)}
                  disabled={disabled}
                  className={[
                    "side-nav-item",
                    active ? "side-nav-item-active" : "",
                  ].join(" ")}
                  aria-current={active ? "page" : undefined}
                  aria-label={
                    disabled
                      ? `${item.label}将在结果生成后可用`
                      : `打开${item.label}视图`
                  }
                  title={
                    disabled
                      ? `${item.label} · 完成检索后可用`
                      : item.label
                  }
                >
                  <Icon size={18} strokeWidth={1.8} aria-hidden="true" />
                  <span className="sr-only">{item.label}</span>
                </button>
              );
            })}
          </nav>
          <nav
            className="mt-3 flex w-full flex-col items-center"
            aria-label="候选事项"
          >
            <button
              type="button"
              onClick={onOpenTodos}
              className="side-nav-item relative"
              aria-label="打开方向待办"
              title="方向待办"
            >
              <ListTodo size={18} strokeWidth={1.8} aria-hidden="true" />
              <span className="sr-only">待办</span>
              {todoCount > 0 ? (
                <span className="absolute right-0.5 top-0.5 grid min-h-4 min-w-4 place-items-center rounded-full bg-citation px-1 text-[9px] font-semibold leading-none text-white">
                  {todoCount > 99 ? "99+" : todoCount}
                </span>
              ) : null}
            </button>
          </nav>
          <div className="mt-auto flex flex-col items-center gap-1.5">
            <a
              href="/mobile"
              className="side-nav-item"
              aria-label="打开移动端自检"
              title="移动端自检"
            >
              <Smartphone size={18} strokeWidth={1.8} aria-hidden="true" />
              <span className="sr-only">移动端自检</span>
            </a>
            <a
              href="/docs"
              target="_blank"
              rel="noreferrer"
              className="side-nav-item"
              aria-label="打开 API 文档"
              title="API 文档"
            >
              <FileText size={18} strokeWidth={1.8} aria-hidden="true" />
              <span className="sr-only">API 文档</span>
            </a>
            <a
              href="https://github.com/jeglag123/graduate"
              target="_blank"
              rel="noreferrer"
              className="side-nav-item"
              aria-label="打开项目 GitHub 仓库"
              title="项目仓库"
            >
              <GitFork size={18} strokeWidth={1.8} aria-hidden="true" />
              <span className="sr-only">项目仓库</span>
            </a>
          </div>
        </aside>

        <div className="min-w-0">
          <header className="sticky top-0 z-30 border-b border-line bg-canvas">
            <div className="mx-auto flex min-h-16 w-full max-w-[1520px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
              <div className="flex min-w-0 items-center gap-2.5">
                <span className="lg:hidden">
                  <BrandMark />
                </span>
                <div className="min-w-0">
                  <a
                    href="/"
                    onClick={(event) => {
                      event.preventDefault();
                      onNewSearch();
                    }}
                    className="flex min-h-10 min-w-10 items-center truncate text-sm font-semibold tracking-[-0.01em] text-ink hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                  >
                    文脉
                    <span className="ml-2 hidden font-normal text-ink-muted sm:inline">
                      Research Atlas
                    </span>
                  </a>
                  <p className="mt-0.5 hidden text-[11px] text-ink-faint sm:block">
                    可核查的研究脉络工作台
                  </p>
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-2">
                <ServiceHealthBadge health={health} />
                <a
                  href="/mobile"
                  className="inline-flex min-h-10 min-w-10 items-center justify-center rounded-[6px] border border-line bg-surface text-ink-muted transition-colors duration-150 hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                  aria-label="打开移动端自检"
                  title="移动端自检"
                >
                  <Smartphone
                    size={15}
                    strokeWidth={1.9}
                    aria-hidden="true"
                  />
                </a>
                <button
                  type="button"
                  onClick={onOpenTodos}
                  className="relative inline-flex min-h-10 min-w-10 items-center justify-center gap-1.5 rounded-[6px] border border-line bg-surface px-2.5 text-xs font-medium text-ink-muted transition-colors duration-150 hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                  data-testid="mobile-direction-todo"
                  aria-label="打开方向待办"
                  title="方向待办"
                >
                  <ListTodo
                    size={14}
                    strokeWidth={1.9}
                    aria-hidden="true"
                  />
                  <span className="hidden sm:inline">待办</span>
                  {todoCount > 0 ? (
                    <span className="inline-flex min-h-4 min-w-4 items-center justify-center rounded-full bg-citation px-1 text-[9px] font-semibold leading-none text-white">
                      {todoCount > 99 ? "99+" : todoCount}
                    </span>
                  ) : null}
                </button>
                <button
                  type="button"
                  onClick={onNewSearch}
                  className="inline-flex min-h-10 min-w-10 items-center justify-center gap-1.5 rounded-[6px] border border-line bg-surface px-2.5 text-xs font-medium text-ink-muted transition-colors duration-150 hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                  aria-label="开始新的检索"
                  title="开始新的检索"
                >
                  <Search size={14} strokeWidth={1.9} aria-hidden="true" />
                  <span className="hidden sm:inline">新建检索</span>
                </button>
              </div>
            </div>

            <nav
              className="grid grid-cols-6 border-t border-line bg-surface/80 px-2 py-1.5 lg:hidden"
              aria-label="移动端结果导航"
            >
              {RESULT_VIEW_DEFINITIONS.map((item) => {
                const Icon = item.icon;
                const active = analysisAvailable && activeView === item.id;
                const disabled =
                  !analysisAvailable && item.id !== "overview";
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => onSelectView(item.id)}
                    disabled={disabled}
                    className={[
                      "mobile-nav-item",
                      active ? "mobile-nav-item-active" : "",
                    ].join(" ")}
                    aria-current={active ? "page" : undefined}
                    aria-label={
                      disabled
                        ? `${item.label}将在结果生成后可用`
                        : `打开${item.label}视图`
                    }
                  >
                    <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </nav>
          </header>

          <main
            id="main-content"
            tabIndex={-1}
            className="mx-auto w-full max-w-[1520px] px-4 py-5 sm:px-6 sm:py-6 lg:px-8 lg:py-6"
          >
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}

function ServiceHealthBadge({
  health,
}: {
  health: ServiceHealthState;
}) {
  if (health.status === "checking") {
    return (
      <StatusBadge
        label="检测中"
        tone="neutral"
        icon={
          <LoaderCircle
            size={11}
            strokeWidth={2}
            className="animate-spin"
            aria-hidden="true"
          />
        }
      />
    );
  }
  if (health.status === "online") {
    return (
      <button
        type="button"
        onClick={health.refresh}
        className="inline-flex min-h-10 items-center rounded-[6px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
        aria-label={`本地 API 在线，版本 ${health.data?.version ?? "未知"}。点击重新检测`}
        title={`本地 API 在线 · ${health.data?.version ?? ""}`}
      >
        <StatusBadge
          label="API 在线"
          tone="growth"
          icon={<Wifi size={11} strokeWidth={2} aria-hidden="true" />}
        />
      </button>
    );
  }
  return (
    <button
      type="button"
      onClick={health.refresh}
      className="inline-flex min-h-10 items-center rounded-[6px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/45"
      aria-label="本地 API 未连接，点击重新检测"
      title="本地 API 未连接"
    >
      <StatusBadge
        label="API 未连接"
        tone="danger"
        icon={<CircleOff size={11} strokeWidth={2} aria-hidden="true" />}
      />
    </button>
  );
}
