interface FormMessageProps {
  kind: "error" | "success";
  children: React.ReactNode;
}

/** Form altındaki hata/başarı mesajı (ekran okuyucular için canlı bölge). */
export default function FormMessage({ kind, children }: FormMessageProps) {
  const isError = kind === "error";
  return (
    <div
      role={isError ? "alert" : "status"}
      className="rounded-[var(--radius-md)] p-3.5 text-sm"
      style={{
        background: isError ? "rgba(217,106,96,0.08)" : "rgba(34,197,94,0.08)",
        border: `1px solid ${isError ? "rgba(217,106,96,0.22)" : "rgba(34,197,94,0.22)"}`,
        color: isError ? "var(--red-light)" : "var(--green-light)",
      }}
    >
      {children}
    </div>
  );
}
