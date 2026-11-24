import Link from "next/link";
import type { components } from "@/lib/api-schema";
import { getApi } from "@/lib/api";
import type { Locale, Messages } from "@/lib/i18n";
import type { Topic } from "@/lib/topics";
import { StatusPanel } from "./shell";
import { WorkspaceIcon } from "./workspace-icon";

export type Modules = components["schemas"]["ModuleList"];

export async function CourseModules({ topic, locale, messages }: { topic: Topic; locale: Locale; messages: Messages }) {
  const result = await getApi<Modules>("/api/topics/" + topic + "/modules?locale=" + locale);
  if (!result.data) return <StatusPanel message={messages.unavailable} />;
  const modules = result.data.modules;
  return (
    <section className="grid gap-5" aria-label={messages.learningModules}>
      <div className="grid gap-2">
        <h2 className="section-heading">{messages.learningModules}</h2>
        <p className="max-w-2xl text-sm leading-7 text-muted-foreground">{messages.modulePathIntro}</p>
      </div>
      <ol className="module-cards">
        {modules.map((module) => (
          <li key={module.id}>
            <Link className="surface module-card" href={module.url}>
              <span className="module-number" aria-hidden="true">{String(module.order).padStart(2, "0")}</span>
              <div className="grid min-w-0 gap-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <h3 className="font-semibold">{module.title}</h3>
                  <WorkspaceIcon name="arrow" size={18} />
                </div>
                <p className="text-sm leading-7 text-muted-foreground">{module.summary}</p>
                <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  <span>{messages.estimatedMinutes.replace("{count}", String(module.minutes))}</span>
                  <span>·</span><span>{module.counts.mcq} {messages.mcq}</span>
                  {(module.counts.short_answer ?? 0) > 0 && <><span>·</span><span>{module.counts.short_answer} {messages.short_answer}</span></>}
                </div>
                {module.progress && <div className="flex flex-wrap gap-2">
                  <span className="module-badge">{module.progress.reading_done ? messages.readingDone : messages.readingNotStarted}</span>
                  <span className={module.progress.passed ? "module-badge passed" : "module-badge"}>
                    {module.progress.assessment_score == null ? messages.moduleQuizPending
                      : messages.moduleQuizScore.replace("{score}", String(module.progress.assessment_score))}
                  </span>
                </div>}
              </div>
            </Link>
          </li>
        ))}
      </ol>
    </section>
  );
}
