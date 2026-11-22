import Link from "next/link";
import { redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import { getApi, type Identity, type Progress } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { topics } from "@/lib/topics";

export default async function Dashboard() {
  const [user, progress] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<Progress>("/api/students/me/progress"),
  ]);
  if (user.status === 401) redirect("/");
  const messages = getMessages(await getLocale());

  return (
    <Shell user={user.data}>
      <h1 className="text-3xl font-semibold tracking-tight">{messages.studentDashboard}</h1>
      {user.data?.role === "student" && (
        <nav className="grid gap-3 sm:grid-cols-3">
          {topics.map((topic) => (
            <Link key={topic} href={"/learn/" + topic} className="rounded-lg border border-border p-4 font-medium">
              {messages[topic]}
            </Link>
          ))}
        </nav>
      )}
      {progress.status === 403 ? <StatusPanel message={messages.forbidden} />
        : !progress.data ? <StatusPanel message={messages.unavailable} retry={messages.retry} href="/dashboard" />
        : <section className="grid gap-3 rounded-lg border border-border p-5">
            <h2 className="font-semibold">{messages.progress}</h2>
            {!progress.data.mastery.length ? <p>{messages.empty}</p> : (
              <ul className="grid gap-2 text-sm">
                {progress.data.mastery.map((item) => (
                  <li className="flex flex-wrap justify-between gap-2" key={item.concept_id}>
                    <span>{item.concept_id}</span><span>{item.score}%</span>
                  </li>
                ))}
              </ul>
            )}
          </section>}
    </Shell>
  );
}
