interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className = "" }: SkeletonProps) {
  return (
    <span
      className={`skeleton-block block rounded-[5px] ${className}`}
      aria-hidden="true"
    />
  );
}
