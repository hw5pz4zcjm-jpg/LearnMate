import { redirect } from "next/navigation";
import { MaterialUpload } from "@/components/material-upload";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Materials() {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, result] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["MaterialSummary"][]>("/api/teacher/materials"),
  ]);
  if (user.status === 401) redirect("/");
  return (
    <Shell user={user.data}>
      <h1 className="text-3xl font-semibold tracking-tight">{messages.materials}</h1>
      {user.data?.role === "teacher" && <MaterialUpload locale={locale} messages={messages} />}
      {result.status === 403 ? <StatusPanel message={messages.forbidden} />
        : result.data === null ? <StatusPanel message={messages.unavailable} />
        : !result.data.length ? <p>{messages.noEvidence}</p>
        : <ul className="grid gap-3">
            {result.data.map((item) => (
              <li key={item.id} className="rounded-lg border border-border p-4">
                <a href={item.source_url} target="_blank" rel="noreferrer" className="font-semibold underline">
                  {item.title}
                </a>
                <p className="mt-2 text-sm text-muted-foreground">
                  {item.locale} · {item.license} · {messages.indexedPassages} {item.evidence_count}
                </p>
              </li>
            ))}
          </ul>}
    </Shell>
  );
}
