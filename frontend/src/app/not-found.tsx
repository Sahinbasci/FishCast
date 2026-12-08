import Link from "next/link";

export const metadata = { title: "Sayfa bulunamadı" };

/** 404 — olmayan adres. */
export default function NotFound() {
  return (
    <section className="card mx-auto max-w-xl p-8 text-center">
      <p className="eyebrow">404</p>
      <h1 className="mt-4 text-4xl font-extrabold tracking-[-0.05em] text-[var(--text-primary)]">Bu kıyıda mera yok</h1>
      <p className="mt-4 text-sm leading-6 text-[var(--text-secondary)]">
        Aradığın sayfa taşınmış ya da hiç var olmamış olabilir. Bugünün kararına ya da mera listesine dönebilirsin.
      </p>
      <div className="mt-6 flex flex-wrap justify-center gap-3">
        <Link href="/" className="rounded-full px-5 py-3 text-sm font-semibold text-[var(--text-primary)]" style={{ background: "var(--gradient-ocean)" }}>
          Karar masasına dön
        </Link>
        <Link href="/spots" className="rounded-full border border-white/10 px-5 py-3 text-sm font-semibold text-[var(--text-secondary)] transition-colors hover:bg-white/[0.04] hover:text-[var(--text-primary)]">
          Meraları gör
        </Link>
      </div>
    </section>
  );
}
