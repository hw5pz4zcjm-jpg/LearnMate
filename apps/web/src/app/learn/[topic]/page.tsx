import Form from "next/form";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { CourseModules } from "@/components/course-modules";
import { CourseReader } from "@/components/course-reader";
import { CourseSearchButton } from "@/components/course-search";
import { Shell, StatusPanel } from "@/components/shell";
import { StartPractice } from "@/components/start-practice";
import { WorkspaceIcon } from "@/components/workspace-icon";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { isTopic, topics } from "@/lib/topics";

type View = "overview" | "mcq" | "short_answer" | "materials";
const views: View[] = ["overview", "mcq", "short_answer", "materials"];
type Props = {
  params: Promise<{ topic: string }>;
  searchParams: Promise<{ q?: string | string[]; view?: string; material?: string; page?: string; library?: string }>;
};

export default async function LearnTopic({ params, searchParams }: Props) {
  const { topic } = await params;
  if (!isTopic(topic)) notFound();
  const locale = await getLocale();
  const messages = getMessages(locale);
  const user = await getApi<Identity>("/api/auth/me");
  if (user.status === 401) redirect("/");
  const search = await searchParams;
  const pageValue = Number(search.page);
  const page = Number.isSafeInteger(pageValue) && pageValue > 0 && pageValue < 1000 ? pageValue : 1;
  const q = typeof search.q === "string" ? search.q.trim().slice(0, 240) : "";
  const view: View = views.includes(search.view as View) ? search.view as View : q ? "materials" : "overview";
  const route = "/learn/" + topic;
  const result = view === "materials" && q
    ? await getApi<components["schemas"]["Evidence"][]>(
      "/api/topics/" + topic + "/evidence?" + new URLSearchParams({ q, locale }))
    : null;

  return (
    <Shell user={user.data} section={messages[topic]}>
      <div className="course-layout">
        <aside className="course-outline surface">
          <p className="px-3 pb-3 text-xs text-muted-foreground">{messages.courseTopics}</p>
          {topics.map((item) => (
            <Link href={"/learn/" + item} key={item} aria-current={item === topic ? "page" : undefined}>
              <WorkspaceIcon name={item} size={17} />{messages[item]}
            </Link>
          ))}
        </aside>
        <div className="course-main">
          <header className="grid gap-3 enter">
            <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{messages[topic]}</h1>
            <p className="max-w-2xl text-sm leading-7 text-muted-foreground">{messages.topicDetails[topic].description}</p>
          </header>
          <nav className="learning-tabs" aria-label={messages.learningModes}>
            {views.map((item) => (
              <Link href={route + "?view=" + item} key={item} aria-current={view === item ? "page" : undefined}>
                {messages.learningViews[item]}
              </Link>
            ))}
          </nav>
          {view === "overview" && (
            <section className="grid gap-5 enter">
              <CourseModules topic={topic} locale={locale} messages={messages} />
              <Link className="surface grid gap-2 p-5 text-sm" href="/question-bank"><strong className="text-primary">{messages.openBankTitle} ↗</strong><span className="text-muted-foreground">{messages.openBankIntro}</span></Link>
              <h2 className="section-heading mt-3">{messages.topicPractice}</h2>
              <div className="grid gap-4 sm:grid-cols-2">
                {(["mcq", "short_answer"] as const).map((kind) => (
                  <article className="surface activity-card" key={kind}>
                    <span className="tile-icon"><WorkspaceIcon name={kind === "mcq" ? "grid" : "book"} size={22} /></span>
                    <h3 className="text-lg font-semibold">{messages[kind]}</h3>
                    <p>{messages.practiceDescriptions[kind]}</p>
                    <Link href={route + "?view=" + kind} className="flex w-fit items-center gap-2 text-sm font-medium text-primary">
                      {messages.practiceStarts[kind]}<WorkspaceIcon name="arrow" size={17} />
                    </Link>
                  </article>
                ))}
              </div>
              <Link className="surface flex items-center justify-between gap-4 p-5" href={route + "?view=materials"}>
                <span className="grid gap-1">
                  <strong>{messages.learningViews.materials}</strong>
                  <span className="text-sm text-muted-foreground">{messages.readBeforePractice}</span>
                </span>
                <WorkspaceIcon name="arrow" />
              </Link>
            </section>
          )}
          {(view === "mcq" || view === "short_answer") && (
            <section key={view} className="surface grid gap-5 p-6 enter">
              <h2 className="text-xl font-semibold">{messages[view]}</h2>
              <p className="text-sm leading-7 text-muted-foreground">{messages.practiceDescriptions[view]}</p>
              {user.data?.role === "student" && <StartPractice topic={topic} kind={view} locale={locale} messages={messages} />}
            </section>
          )}
          {view === "materials" && (
            <section className="grid gap-5 enter">
              <div className="surface search-panel">
                <Form action={route} className="grid gap-3">
                  <input type="hidden" name="view" value="materials" />
                  <label className="font-semibold" htmlFor="query">{messages.searchMaterials}</label>
                  <div className="search-field">
                    <WorkspaceIcon name="search" size={20} />
                    <input key={q} id="query" name="q" defaultValue={q} maxLength={240} required
                      placeholder={messages.topicDetails[topic].examples[0]} />
                    <CourseSearchButton label={messages.search} pendingLabel={messages.searching} />
                  </div>
                </Form>
                <div className="query-suggestions">
                  {messages.topicDetails[topic].examples.map((example) => (
                    <Link key={example} href={route + "?" + new URLSearchParams({ view, q: example })}>{example}</Link>
                  ))}
                </div>
              </div>
              {!q && <>
                <CourseModules topic={topic} locale={locale} messages={messages} />
                <details className="surface p-5" open={search.library === "1"}>
                  <summary className="cursor-pointer text-sm text-muted-foreground">{messages.sourceLibrary}</summary>
                  <div className="mt-5"><CourseReader topic={topic} locale={locale} messages={messages} material={search.material} page={page} /></div>
                </details>
              </>}
              {q && <Link className="w-fit text-sm text-primary underline" href={route + "?view=materials"}>{messages.backToReading}</Link>}
              {result && (result.data === null ? <StatusPanel message={messages.unavailable} />
                : !result.data.length ? <p className="surface status-panel" role="status">{messages.noEvidence}</p>
                : <section key={q} className="grid gap-4 enter">
                    <h2 className="section-heading">{messages.evidenceResults}</h2>
                    <ul className="grid gap-3">
                      {result.data.map((item) => (
                        <li key={item.id} className="surface evidence-card">
                          <h3>{item.heading || item.title}</h3>
                          <p>{item.body}</p>
                          <a href={item.source_url} target="_blank" rel="noreferrer">
                            <WorkspaceIcon name="external" size={16} />
                            {item.title} · {item.line_start}–{item.line_end}
                          </a>
                        </li>
                      ))}
                    </ul>
                  </section>)}
            </section>
          )}
        </div>
      </div>
    </Shell>
  );
}
