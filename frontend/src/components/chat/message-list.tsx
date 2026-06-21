export function MessageList() {
  return (
    <div className="flex flex-1 items-center justify-center py-10">
      <div className="max-w-2xl text-center">
        <p className="text-sm font-medium uppercase tracking-wide text-slate-500">
          Country-agnostic legal workspace
        </p>
        <h1 className="mt-3 text-3xl font-semibold text-slate-950 md:text-4xl">
          Start with facts, questions, or a drafting goal.
        </h1>
        <p className="mt-4 text-base leading-7 text-slate-600">
          The active jurisdiction is selected through configuration and a jurisdiction
          knowledge-base boundary while the core platform remains portable across countries.
        </p>
      </div>
    </div>
  );
}
