import Link from "next/link";
import type { components } from "@/lib/api-schema";
import { getApi } from "@/lib/api";
import type { Locale, Messages } from "@/lib/i18n";
import type { Topic } from "@/lib/topics";
import { StatusPanel } from "./shell";
import { WorkspaceIcon } from "./workspace-icon";

type Material = components["schemas"]["MaterialSummary"];
type PassagePage = components["schemas"]["PassagePage"];
const pageSize = 6;

export async function CourseReader({ topic, locale, messages, material, page }: {
  topic: Topic; locale: Locale; messages: Messages; material?: string; page: number;
}) {
  const sources = await getApi<Material[]>("/api/topics/" + topic + "/materials?locale=" + locale);
  if (!sources.data) return <StatusPanel message={messages.unavailable} />;
  const current = sources.data.find((source) => source.id === material) ?? sources.data[0];
  if (!current) return <p className="surface status-panel">{messages.noEvidence}</p>;
  const result = await getApi<PassagePage>(
    "/api/topics/" + topic + "/materials/" + current.id + "/passages?" +
    new URLSearchParams({ locale, offset: String((page - 1) * pageSize), limit: String(pageSize) }),
  );

  function href(id: string, nextPage = 1) {
    return "/learn/" + topic + "?" + new URLSearchParams({ view: "materials", material: id, page: String(nextPage), library: "1" });
  }

  const totalPages = Math.ceil((result.data?.total ?? 0) / pageSize);
  return (
    <section className="grid min-w-0 gap-5">
      <nav className="surface grid gap-2 p-4" aria-label={messages.chapterDirectory}>
        <h2 className="section-heading mb-1">{messages.chapterDirectory}</h2>
        {sources.data.map((source) => (
          <Link className="flex min-w-0 items-start justify-between gap-3 rounded-md border border-border p-3 text-sm aria-[current=page]:border-primary"
            key={source.id} href={href(source.id)} aria-current={source.id === current.id ? "page" : undefined}>
            <span className="wrap-anywhere">{source.title}</span>
            <span className="shrink-0 text-xs text-muted-foreground">{source.evidence_count} {messages.passageUnit}</span>
          </Link>
        ))}
      </nav>
      {!result.data ? <StatusPanel message={messages.unavailable} />
        : <section className="grid min-w-0 gap-4 enter" key={current.id + ":" + page}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="section-heading">{messages.readingOriginal}</h2>
              <a className="text-sm text-primary underline" href={current.source_url} target="_blank" rel="noreferrer">
                {messages.openFullCourse}
              </a>
            </div>
            <p className="text-xs text-muted-foreground">{current.license} · {messages.pageLabel} {page}/{Math.max(1, totalPages)}</p>
            {result.data.items.length === 0 ? <p>{messages.readingPageEmpty}</p>
              : <ul className="grid gap-3">
                  {result.data.items.map((item) => (
                    <li className="surface evidence-card" key={item.id}>
                      <h3>{item.heading || item.title}</h3>
                      <p>{item.body}</p>
                      <a href={item.source_url} target="_blank" rel="noreferrer">
                        <WorkspaceIcon name="external" size={16} />{messages.source} · {item.line_start}–{item.line_end}
                      </a>
                    </li>
                  ))}
                </ul>}
            <nav className="flex flex-wrap items-center gap-4 text-sm text-primary underline" aria-label={messages.readingPages}>
              {page > 1 && <Link href={href(current.id, page - 1)}>{messages.previous}</Link>}
              {page < totalPages && <Link href={href(current.id, page + 1)}>{messages.next}</Link>}
              {page > totalPages && <Link href={href(current.id)}>{messages.backToChapterStart}</Link>}
            </nav>
          </section>}
    </section>
  );
}
