import type { ReactNode } from "react";
import {
  CircleOff,
  FileText,
  GitBranch,
  GitFork,
  LayoutDashboard,
  Lightbulb,
  LoaderCircle,
  Search,
  TrendingUp,
  Wifi,
} from "lucide-react";

import { BrandMark } from "./BrandMark";
import { StatusBadge } from "../ui/StatusBadge";
import type { ServiceHealthState } from "../../hooks/useServiceHealth";

interface AppShellProps {
  health: ServiceHealthState;
  children: ReactNode;
}

const FUTURE_NAV_ITEMS = [
  { label: "趋势", icon: TrendingUp },
  { label: "关键词", icon: LayoutDashboard },
  { label: "引用", icon: GitBranch },
  { label: "选题", icon: Lightbulb },
];

export function AppShell({ health, children }: AppShellProps) {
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
            className="rounded-[8px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55 focus-visible:ring-offset-2 focus-visible:ring-offset-surface"
            aria-label="文脉 Research Atlas 首页"
            title="文脉 Research Atlas"
          >
            <BrandMark compact />
          </a>
          <nav className="mt-7 flex w-full flex-col items-center gap-1.5">
            <a
              href="/"
              className="side-nav-item side-nav-item-active"
              aria-current="page"
              aria-label="检索工作台"
              title="检索工作台"
            >
              <Search size={19} strokeWidth={1.8} aria-hidden="true" />
              <span className="sr-only">检索工作台</span>
            </a>
            {FUTURE_NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.label}
                  type="button"
                  disabled
                  className="side-nav-item"
                  aria-label={`${item.label}将在 Batch 17 接入`}
                  title={`${item.label} · Batch 17`}
                >
                  <Icon size={18} strokeWidth={1.8} aria-hidden="true" />
                  <span className="sr-only">{item.label}</span>
                </button>
              );
            })}
          </nav>
          <div className="mt-auto flex flex-col items-center gap-1.5">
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
                    className="block truncate text-sm font-semibold tracking-[-0.01em] text-ink hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                  >
                    文脉
                    <span className="ml-2 font-normal text-ink-muted">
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
                  href="/"
                  className="inline-flex min-h-9 items-center gap-1.5 rounded-[6px] border border-line bg-surface px-2.5 text-xs font-medium text-ink-muted transition-colors duration-150 hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                  aria-label="开始新的检索"
                  title="开始新的检索"
                >
                  <Search size={14} strokeWidth={1.9} aria-hidden="true" />
                  <span className="hidden sm:inline">新建检索</span>
                </a>
              </div>
            </div>

            <nav
              className="grid grid-cols-5 border-t border-line bg-surface/80 px-2 py-1.5 lg:hidden"
              aria-label="移动端主导航"
            >
              <a
                href="/"
                className="mobile-nav-item mobile-nav-item-active"
                aria-current="page"
                aria-label="检索工作台"
              >
                <Search size={18} strokeWidth={1.9} aria-hidden="true" />
                <span>检索</span>
              </a>
              {FUTURE_NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.label}
                    type="button"
                    disabled
                    className="mobile-nav-item"
                    aria-label={`${item.label}将在 Batch 17 接入`}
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
        className="inline-flex min-h-9 items-center rounded-[6px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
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
      className="inline-flex min-h-9 items-center rounded-[6px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/45"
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
