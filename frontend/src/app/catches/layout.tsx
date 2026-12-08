import type { Metadata } from "next";

export const metadata: Metadata = { title: "Av Günlüğü" };

export default function CatchesLayout({ children }: { children: React.ReactNode }) {
  return children;
}
