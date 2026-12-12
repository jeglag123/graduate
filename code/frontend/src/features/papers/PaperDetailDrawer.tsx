import {
  useEffect,
  useRef,
} from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";

import type { Paper } from "../../types/api";
import { PaperDetailContent } from "./PaperDetailContent";

export { PaperDetailContent } from "./PaperDetailContent";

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

        <PaperDetailContent paper={paper} />
      </aside>
    </div>,
    document.body,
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
