import {
  useEffect,
  useRef,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";
import {
  ExternalLink,
  FileText,
  Quote,
  X,
} from "lucide-react";

import { formatNumber } from "../../lib/format";
import {
  doiUrl,
  formatAuthors,
  sourceSummary,
} from "../../lib/paper";
import type { Paper } from "../../types/api";

interface PaperDetailDrawerProps {
  paper: Paper | null;
  onClose: () => void;
}

export function PaperDetailDrawer({
  paper,
  onClose,
}: PaperDetailDrawerProps) {
  const drawerRef = useRef<HTMLElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!paper) {
      return;
    }
    const previousFocus =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const previousOverflow = document.body.style.overflow;
    const appRoot = document.getElementById("root");
    const previousInert = appRoot?.inert ?? false;
    document.body.style.overflow = "hidden";
    if (appRoot) {
      appRoot.inert = true;
    }
    closeRef.current?.focus();

    function handleKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key === "Tab") {
        trapFocus(event, drawerRef.current);
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = previousOverflow;
      if (appRoot) {
        appRoot.inert = previousInert;
      }
      previousFocus?.focus();
    };
  }, [paper, onClose]);

  if (!paper) {
    return null;
  }

  return createPortal(
    <div className="fixed inset-0 z-50">
      <button
        type="button"
        className="absolute inset-0 cursor-default bg-ink/25"
        onClick={onClose}
        aria-label="关闭论文详情"
      />
      <aside
        ref={drawerRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="paper-detail-title"
        className="paper-detail-drawer absolute inset-x-0 bottom-0 max-h-[90vh] overflow-y-auto border-t border-line bg-surface shadow-[0_-18px_50px_rgba(23,34,29,0.16)] sm:inset-y-0 sm:left-auto sm:right-0 sm:w-[min(560px,92vw)] sm:max-h-none sm:border-l sm:border-t-0 sm:shadow-[-18px_0_50px_rgba(23,34,29,0.14)]"
      >
        <div className="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-line bg-surface/95 px-5 py-4 backdrop-blur-[2px] sm:px-6">
          <div className="min-w-0">
            <p className="text-[11px] font-medium text-ink-faint">论文详情</p>
            <h2
              id="paper-detail-title"
              className="mt-1 break-words text-[18px] font-semibold leading-7 tracking-[-0.02em] text-ink"
            >
              {paper.title}
            </h2>
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            className="grid h-10 w-10 shrink-0 place-items-center rounded-[7px] border border-line bg-surface text-ink-muted transition-colors hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55"
            aria-label="关闭论文详情"
          >
            <X size={17} strokeWidth={1.9} aria-hidden="true" />
          </button>
        </div>

        <div className="space-y-6 px-5 py-5 sm:px-6">
          <dl className="grid gap-x-5 gap-y-4 text-xs sm:grid-cols-2">
            <Detail label="作者" value={formatAuthors(paper.authors, 8)} />
            <Detail label="期刊 / 会议" value={paper.venue ?? "未记录"} />
            <Detail
              label="年份"
              value={paper.year ? String(paper.year) : "年份缺失"}
            />
            <Detail label="来源" value={sourceSummary(paper.source)} />
            <Detail
              label="被引次数"
              value={`${formatNumber(paper.citation_count)} 次`}
              icon={<Quote size={13} strokeWidth={1.8} />}
            />
            <Detail
              label="DOI"
              value={paper.doi ?? "未记录"}
              action={
                paper.doi ? (
                  <a
                    href={doiUrl(paper.doi)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex min-h-8 items-center gap-1 text-citation-strong underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-citation/45"
                    aria-label={`在新窗口打开 DOI：${paper.doi}`}
                  >
                    打开 DOI
                    <ExternalLink
                      size={12}
                      strokeWidth={1.9}
                      aria-hidden="true"
                    />
                  </a>
                ) : undefined
              }
            />
          </dl>

          <section aria-labelledby="paper-abstract-heading">
            <h3
              id="paper-abstract-heading"
              className="flex items-center gap-1.5 text-sm font-semibold text-ink"
            >
              <FileText
                size={15}
                strokeWidth={1.8}
                aria-hidden="true"
              />
              摘要
            </h3>
            <p className="mt-3 break-words text-sm leading-7 text-ink-muted">
              {paper.abstract || "当前来源未提供摘要。"}
            </p>
          </section>

          {paper.keywords.length > 0 ? (
            <section aria-labelledby="paper-keywords-heading">
              <h3
                id="paper-keywords-heading"
                className="text-sm font-semibold text-ink"
              >
                关键词
              </h3>
              <ul className="mt-3 flex flex-wrap gap-1.5">
                {paper.keywords.map((keyword) => (
                  <li
                    key={keyword}
                    className="rounded-[5px] border border-line bg-surface-strong px-2 py-1 text-[11px] text-ink-muted"
                  >
                    {keyword}
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
        </div>
      </aside>
    </div>,
    document.body,
  );
}

function Detail({
  label,
  value,
  icon,
  action,
}: {
  label: string;
  value: string;
  icon?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="min-w-0">
      <dt className="text-ink-faint">{label}</dt>
      <dd className="mt-1 break-words leading-6 text-ink">
        <span className="inline-flex min-w-0 max-w-full items-start gap-1.5 break-all">
          {icon}
          {value}
        </span>
        {action ? <span className="mt-1 block">{action}</span> : null}
      </dd>
    </div>
  );
}

function trapFocus(
  event: globalThis.KeyboardEvent,
  container: HTMLElement | null,
) {
  if (!container) {
    return;
  }
  const focusable = Array.from(
    container.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((element) => !element.hasAttribute("hidden"));
  if (focusable.length === 0) {
    return;
  }
  const first = focusable[0];
  const last = focusable[focusable.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}
