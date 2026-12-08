import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Meralar",
  description: "İstanbul Boğazı'ndaki 16 kıyı merasının bugünkü skorları, öne çıkan türler ve koşullar.",
};

export default function SpotsLayout({ children }: { children: React.ReactNode }) {
  return children;
}
