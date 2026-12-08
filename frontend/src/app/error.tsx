"use client";

import { useEffect } from "react";
import InlineError from "@/components/ui/InlineError";

/** Beklenmeyen bir arayüz hatasında tüm sayfanın çökmesi yerine gösterilir. */
export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="mx-auto max-w-xl">
      <InlineError
        title="Bir şeyler ters gitti"
        message="Sayfa beklenmeyen bir hatayla karşılaştı. Tekrar denemek çoğu zaman sorunu çözer."
        actionLabel="Tekrar dene"
        onAction={reset}
      />
    </div>
  );
}
