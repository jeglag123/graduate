import { Skeleton } from "../../components/ui/Skeleton";

export function ResultsSkeleton() {
  return (
    <div className="space-y-5" aria-label="正在加载检索结果">
      <section className="workspace-panel px-5 py-6 sm:px-6">
        <Skeleton className="h-4 w-28" />
        <Skeleton className="mt-4 h-8 w-3/5 max-w-lg" />
        <Skeleton className="mt-3 h-4 w-2/5 max-w-sm" />
        <div className="mt-6 grid gap-4 border-t border-line pt-5 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((item) => (
            <div key={item}>
              <Skeleton className="h-3 w-20" />
              <Skeleton className="mt-3 h-7 w-16" />
            </div>
          ))}
        </div>
      </section>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.55fr)_minmax(280px,0.8fr)]">
        <section className="workspace-panel px-5 py-5 sm:px-6">
          <Skeleton className="h-5 w-28" />
          <div className="mt-5 space-y-5">
            {[0, 1, 2, 3].map((item) => (
              <div key={item} className="border-t border-line pt-4">
                <Skeleton className="h-4 w-4/5" />
                <Skeleton className="mt-2 h-3 w-3/5" />
              </div>
            ))}
          </div>
        </section>
        <section className="workspace-panel px-5 py-5 sm:px-6">
          <Skeleton className="h-5 w-24" />
          <div className="mt-5 space-y-4">
            {[0, 1, 2, 3].map((item) => (
              <div key={item} className="flex gap-3">
                <Skeleton className="h-8 w-8 shrink-0" />
                <div className="min-w-0 flex-1">
                  <Skeleton className="h-3 w-2/3" />
                  <Skeleton className="mt-2 h-3 w-full" />
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
      <span className="sr-only" role="status" aria-live="polite">
        正在加载检索结果
      </span>
    </div>
  );
}
