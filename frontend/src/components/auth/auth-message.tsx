export function AuthMessage({ message, tone }: Readonly<{ message: string; tone: "error" | "success" }>) {
  return (
    <p
      className={
        tone === "error"
          ? "rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700"
          : "rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700"
      }
    >
      {message}
    </p>
  );
}
