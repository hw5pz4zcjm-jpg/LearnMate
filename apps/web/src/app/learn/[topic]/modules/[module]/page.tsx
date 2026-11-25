import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { isTopic } from "@/lib/topics";
import type { Modules } from "@/components/course-modules";
import { LessonMarkdown } from "@/components/lesson-markdown";
import { ModuleActions } from "@/components/module-actions";
import { Shell, StatusPanel } from "@/components/shell";

type Detail = components["schemas"]["ModuleDetail"];

export default async function ModulePage({ params, searchParams }: {
  params: Promise<{ topic: string; module: string }>;
  searchParams: Promise<{ curriculum?: string }>;
}) {
  const { topic, module } = await params;
  if (!isTopic(topic)) notFound();
  const search = await searchParams;
  const locale = await getLocale();
  const messages = getMessages(locale);
  const query = new URLSearchParams({ locale });
  if (search.curriculum) query.set("curriculum_version", search.curriculum);
  const [user, lesson, list] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<Detail>("/api/learning/modules/" + encodeURIComponent(module) + "?" + query),
    getApi<Modules>("/api/topics/" + topic + "/modules?" + query),
  ]);
  if (user.status === 401) redirect("/");
  if (lesson.status === 404 || lesson.status === 422 || (lesson.data && lesson.data.topic !== topic)) notFound();
  const content = lesson.data;
  return (
    <Shell user={user.data} section={content?.title ?? messages.learningModules}>
      <Link href={"/learn/" + topic} className="w-fit text-sm text-primary underline">{messages.backToCourse}</Link>
      {!content ? <StatusPanel message={messages.unavailable} /> : (
        <div className="module-layout">
          <aside className="surface module-outline" aria-label={messages.moduleOutline}>
            <p className="mb-4 text-xs text-muted-foreground">{messages.moduleOutline}</p>
            {list.data?.modules.map((item) => (
              <Link key={item.id} href={item.url} aria-current={item.id === content.id ? "page" : undefined}>
                <span className="text-xs text-muted-foreground">{String(item.order).padStart(2, "0")}</span>{item.title}
              </Link>
            ))}
            <a href="#module-sources">{messages.moduleSources}</a>
            <a href="#module-checkpoint">{messages.moduleCheckpoint}</a>
          </aside>
          <article className="module-content">
            <header className="grid gap-4">
              <p className="text-xs font-medium text-primary">{messages.learningModules} · {String(content.order).padStart(2, "0")}</p>
              <h1 className="text-3xl font-semibold tracking-tight leading-snug">{content.title}</h1>
              <p className="text-sm leading-7 text-muted-foreground">{content.summary}</p>
              {content.prerequisites.length > 0 && <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-muted-foreground">{messages.suggestedPrerequisite}</span>
                {content.prerequisites.map((p) => <Link className="text-primary underline" href={p.url} key={p.id}>{p.title}</Link>)}
              </div>}
            </header>
            <section className="surface lesson-objectives">
              <h2 className="section-heading">{messages.learningObjectives}</h2>
              <ul className="mt-3 grid gap-2 text-sm leading-7">
                {content.objectives.map((objective) => <li className="flex gap-3" key={objective}><span className="text-primary" aria-hidden="true">✓</span>{objective}</li>)}
              </ul>
            </section>
            <section id="lesson" className="surface lesson-body" aria-label={messages.moduleNotes}>
              <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
                <h2 className="section-heading">{messages.moduleNotes}</h2>
                <a className="text-xs text-primary underline" href="#module-sources">{messages.compareSource}</a>
              </div>
              <LessonMarkdown content={content.markdown} />
            </section>
            <section id="module-sources" className="grid gap-4">
              <h2 className="section-heading">{messages.moduleSources}</h2>
              <p className="text-xs leading-6 text-muted-foreground">{messages.moduleSourceNote}</p>
              {content.sources.map((source, index) => (
                <details className="surface lesson-source" open={index === 0} key={source.id}>
                  <summary className="cursor-pointer p-5 text-sm font-medium">{source.note}</summary>
                  <div className="border-t border-border p-5 sm:p-7">
                    <p className="mb-5 text-xs text-muted-foreground">{locale === "zh" ? "中文" : "English"} · {messages.sourceLines} {source.line_start}–{source.line_end}</p>
                    <LessonMarkdown content={source.markdown} />
                    <a href={source.source_url} target="_blank" rel="noreferrer" className="mt-5 inline-block text-xs text-primary underline">{messages.source}</a>
                  </div>
                </details>
              ))}
            </section>
            <div id="module-checkpoint">
              {user.data?.role === "student" && <ModuleActions
                key={content.id + locale} module={content} passScore={list.data?.pass_score ?? 80} locale={locale} messages={messages} />}
            </div>
            {content.next_module && content.next_module.id !== content.id && (
              <Link href={content.next_module.url} className="surface flex items-center justify-between gap-5 p-5 text-sm">
                <span className="grid gap-2"><span className="text-xs text-muted-foreground">{messages.nextLearningModule}</span>
                  <strong>{content.next_module.title}</strong></span><span className="text-primary" aria-hidden="true">↗</span>
              </Link>
            )}
            <details className="text-xs leading-6 text-muted-foreground"><summary className="cursor-pointer">{messages.courseContentDetails}</summary><p className="mt-2">{messages.moduleReviewNote}</p></details>
          </article>
        </div>
      )}
    </Shell>
  );
}
