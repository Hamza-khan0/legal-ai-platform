import { Plus } from "lucide-react";
import Link from "next/link";

import { env } from "@/lib/env";
import { getJurisdictionLabel } from "@/lib/jurisdiction";

export function Sidebar() {
  const jurisdictionLabel = getJurisdictionLabel(env.defaultJurisdiction);

  return (
    <aside className="hidden w-72 shrink-0 border-r border-slate-200 bg-slate-950 text-white md:flex md:flex-col">
      <div className="border-b border-white/10 px-5 py-5">
        <p className="text-lg font-semibold">Legal AI Platform</p>
        <p className="mt-1 text-sm text-slate-300">{jurisdictionLabel}</p>
      </div>

      <div className="p-4">
        <Link
          className="flex h-11 w-full items-center justify-center gap-2 rounded-md bg-white text-sm font-semibold text-slate-950 transition hover:bg-slate-100"
          href="/matters/new"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          New matter
        </Link>
      </div>

      <div className="flex flex-1 flex-col gap-2 px-4 text-sm text-slate-300">
        <Link className="rounded-md px-3 py-2 hover:bg-white/10" href="/matters">
          Matters
        </Link>
        <Link className="rounded-md px-3 py-2 hover:bg-white/10" href="/organizations">
          Organizations
        </Link>
        <div className="mt-auto pb-5 text-center text-slate-400">Workspace foundation</div>
      </div>
    </aside>
  );
}
