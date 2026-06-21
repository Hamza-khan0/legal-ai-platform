import { getBackendReadiness } from "@/lib/api-client";
import { AppShell } from "@/components/layout/app-shell";

export default async function ApiHealthPage() {
  const readiness = await getBackendReadiness();

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-6 py-10">
      <div>
        <p className="text-sm font-medium uppercase tracking-wide text-slate-500">
          Backend readiness
        </p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-950">
          API health status
        </h1>
      </div>

      {readiness.ok ? (
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="text-sm text-slate-500">{readiness.data.service}</p>
              <p className="text-2xl font-semibold text-slate-950">
                {readiness.data.status}
              </p>
            </div>
            <span className="rounded-full bg-emerald-50 px-3 py-1 text-sm font-medium text-emerald-700">
              v{readiness.data.version}
            </span>
          </div>
          <dl className="mt-6 grid gap-3 sm:grid-cols-2">
            {Object.entries(readiness.data.integrations).map(([name, integration]) => (
              <div key={name} className="rounded-md border border-slate-200 p-4">
                <dt className="font-medium capitalize text-slate-900">
                  {name.replaceAll("_", " ")}
                </dt>
                <dd className="mt-2 text-sm text-slate-600">
                  <span className="font-medium">{integration.status}</span>
                  <span className="block">{integration.detail}</span>
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ) : (
        <section className="rounded-lg border border-amber-200 bg-amber-50 p-5 text-amber-900">
          <h2 className="text-lg font-semibold">Backend unavailable</h2>
          <p className="mt-2 text-sm">{readiness.error}</p>
        </section>
      )}
      </main>
    </AppShell>
  );
}
