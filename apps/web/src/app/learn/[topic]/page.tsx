import Form from "next/form";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { CourseSearchButton } from "@/components/course-search";
import { Shell, StatusPanel } from "@/components/shell";
import { StartPractice } from "@/components/start-practice";
import { WorkspaceHero } from "@/components/workspace-hero";
import { WorkspaceIcon } from "@/components/workspace-icon";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { isTopic, topics } from "@/lib/topics";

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
  const route = "/learn/" + topic;
  const url = "/api/topics/" + topic + "/evidence?" + new URLSearchParams({ q, locale });
  const result = q ? await getApi<components["schemas"]["Evidence"][]>(url) : null;

  return (
    <Shell user={user.data} section={messages[topic]}>
      <nav className="topic-tabs" aria-label={messages.courseTopics}>
        {topics.map((item) => (
          <Link href={"/learn/" + item} key={item} aria-current={item === topic ? "page" : undefined}>
            <WorkspaceIcon name={item} size={16} />{messages[item]}
          </Link>
        ))}
      </nav>
      <WorkspaceHero title={messages[topic]} description={messages.topicDetails[topic].description} icon={topic} />
      {user.data?.role === "student" && <StartPractice topic={topic} locale={locale} messages={messages} />}
      <section className="surface search-panel enter">
        <Form action={route} className="grid gap-3">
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
            <Link key={example} href={route + "?" + new URLSearchParams({ q: example })}>{example}</Link>
          ))}
        </div>
      </section>
      {result && (result.data === null ? <StatusPanel message={messages.unavailable} />
        : !result.data.length ? <p className="surface status-panel enter" role="status">{messages.noEvidence}</p>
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
    </Shell>
  );
}
