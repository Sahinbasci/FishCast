interface SkeletonProps {
  className?: string;
}

/** İçerik yüklenirken yerini tutan gri blok (düzen kaymasını önler). */
export function Skeleton({ className = "" }: SkeletonProps) {
  return <div aria-hidden="true" className={`skeleton rounded-[var(--radius-md)] ${className}`} />;
}

/** Kart ızgarası için hazır iskelet. */
export function SkeletonCards({ count = 3, className = "h-40" }: { count?: number; className?: string }) {
  return (
    <>
      {Array.from({ length: count }, (_, index) => (
        <Skeleton key={index} className={className} />
      ))}
    </>
  );
}

/** Tam sayfa iskeleti (rota geçişlerinde ve ilk yüklemede). */
export function PageSkeleton() {
  return (
    <div role="status" aria-label="Yükleniyor" className="space-y-6">
      <Skeleton className="h-56 rounded-[var(--radius-xl)]" />
      <div className="grid gap-4 md:grid-cols-3">
        <SkeletonCards count={3} className="h-36 rounded-[var(--radius-xl)]" />
      </div>
      <Skeleton className="h-72 rounded-[var(--radius-xl)]" />
    </div>
  );
}
