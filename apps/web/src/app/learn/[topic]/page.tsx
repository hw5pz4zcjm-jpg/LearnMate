import { notFound, redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { isTopic } from "@/lib/topics";

type Props = {
  params: Promise<{ topic: string }>;
  searchParams: Promise<{ q?: string | string[] }>;
};

export default async function LearnTopic({ params, searchParams }: Props) {
  const { topic } = await params;
  if (!isTopic(topic)) notFound();
  const locale = await getLocale();
  const messages = getMessages(locale);
  const user = await getApi<Identity>("/api/auth/me");
  if (user.status === 401) redirect("/");
  const query = (await searchParams).q;
  const q = typeof query === "string" ? query.trim().slice(0, 240) : "";
  const url = "/api/topics/" + topic + "/evidence?" + new URLSearchParams({ q, locale });
  const result = q ? await getApi<components["schemas"]["Evidence"][]>(url) : null;
  return (
    <Shell user={user.data}>
      <h1 className="text-3xl font-semibold tracking-tight">{messages[topic]}</h1>
      <form className="grid gap-2">
        <label className="text-sm font-medium" htmlFor="query">{messages.searchMaterials}</label>
        <div className="flex flex-wrap gap-2">
          <input className="min-w-0 flex-1 rounded-md border border-border px-3 py-2" id="query"
            name="q" defaultValue={q} maxLength={240} required />
          <button className="rounded-md bg-primary px-4 py-2 text-primary-foreground">{messages.search}</button>
        </div>
      </form>
      {result && (result.data === null ? <StatusPanel message={messages.unavailable} />
        : !result.data.length ? <p>{messages.noEvidence}</p>
        : <ul className="grid gap-4">
            {result.data.map((item) => (
              <li key={item.id} className="rounded-lg border border-border p-4">
                <h2 className="font-semibold">{item.heading || item.title}</h2>
                <p className="mt-2 whitespace-pre-wrap wrap-anywhere text-sm">{item.body}</p>
                <a className="mt-3 inline-block text-sm underline" href={item.source_url} target="_blank" rel="noreferrer">
                  {item.title} · {item.line_start}–{item.line_end}
                </a>
              </li>
            ))}
          </ul>)}
    </Shell>
  );
}
