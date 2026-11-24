import Link from "next/link";
import { redirect } from "next/navigation";
import type { Practice } from "@/components/practice-panel";
import { Shell, StatusPanel } from "@/components/shell";
import { WorkspaceHero } from "@/components/workspace-hero";
import { WorkspaceIcon } from "@/components/workspace-icon";
import { getApi, type Identity, type Progress } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { topics } from "@/lib/topics";

export default async function Dashboard() {
  const [user, progress, sessions] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<Progress>("/api/students/me/progress"),
    getApi<Practice[]>("/api/sessions"),
  ]);
  if (user.status === 401) redirect("/");
  const messages = getMessages(await getLocale());

  return (
    <Shell user={user.data} section={messages.studentDashboard}>
      <WorkspaceHero title={messages.studentDashboard} description={messages.studentIntro} icon="grid" />
      {user.data?.role === "student" && (
        <section className="grid gap-4 enter">
          <h2 className="section-heading">{messages.courseTopics}</h2>
          <nav className="topic-grid" aria-label={messages.courseTopics}>
            {topics.map((topic) => (
              <Link key={topic} href={"/learn/" + topic} className="surface topic-card" aria-label={messages[topic]}>
                <span className="tile-icon"><WorkspaceIcon name={topic} size={22} /></span>
                <span className="topic-arrow"><WorkspaceIcon name="arrow" size={19} /></span>
                <h3>{messages[topic]}</h3>
                <p>{messages.topicDetails[topic].description}</p>
              </Link>
            ))}
          </nav>
        </section>
      )}
      {sessions.data && sessions.data.length > 0 && (
        <section className="surface grid gap-3 p-5 enter">
          <h2 className="section-heading">{messages.resumeTitle}</h2>
          {sessions.data.map((session) => (
            <Link className="text-primary underline" href={"/practice/" + session.id} key={session.id}>
              {messages[session.topic]} · {session.kind ? messages[session.kind] : messages.legacyPractice}{session.is_test ? " · " + messages.testPractice : ""}
            </Link>
          ))}
        </section>
      )}
      {progress.status === 403 ? <StatusPanel message={messages.forbidden} />
        : !progress.data ? <StatusPanel message={messages.unavailable} retry={messages.retry} href="/dashboard" />
        : <section className="surface progress-panel enter">
            <h2 className="section-heading"><WorkspaceIcon name="evaluation" />{messages.progress}</h2>
            {!progress.data.mastery.length ? <p>{messages.empty}</p> : (
              <ul className="grid gap-3 text-sm">
                {progress.data.mastery.map((item) => (
                  <li key={item.concept_id}>
                    <div className="flex flex-wrap justify-between gap-2">
                      <span>{item.concept_id}</span><span>{item.score}%</span>
                    </div>
                    <progress value={item.score} max={100} aria-label={item.concept_id} />
                  </li>
                ))}
              </ul>
            )}
          </section>}
    </Shell>
  );
}
