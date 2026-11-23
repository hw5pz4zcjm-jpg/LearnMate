import Link from "next/link";
import { redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Questions({ searchParams }: { searchParams: Promise<{ page?: string }> }) {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const requested = Number((await searchParams).page);
  const page = Number.isSafeInteger(requested) && requested > 0 && requested <= 1000 ? requested : 1;
  const limit = 25;
  const [user, result] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["TeacherQuestion"][]>(
      "/api/teacher/questions?locale=" + locale + "&limit=" + limit + "&offset=" + ((page - 1) * limit),
    ),
  ]);
  if (user.status === 401) redirect("/");
  return (
    <Shell user={user.data} section={messages.questions}>
      <h1 className="text-4xl font-semibold tracking-tight enter">{messages.questions}</h1>
      {user.data?.role === "teacher" && (
        <Link href="/teacher/questions/review"
          className="w-fit rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground">
          {messages.reviewOpen}
        </Link>
      )}
      {result.status === 403 ? <StatusPanel message={messages.forbidden} />
        : result.data === null ? <StatusPanel message={messages.unavailable} />
        : !result.data.length ? <p>{page === 1 ? messages.noReviewedQuestions : messages.noResults}</p>
        : <ul className="grid gap-3 enter">
            {result.data.map((item) => (
              <li key={item.version + "/" + item.id} className="surface p-5">
                <p className="font-semibold">{item.title}</p>
                <p className="my-2 text-sm text-muted-foreground">
                  {item.version} · {messages[item.kind]} · {messages[item.difficulty]} · {messages.reviewed}
                </p>
                <a className="text-sm underline" href={item.source_url} target="_blank" rel="noreferrer">
                  {messages.source}
                </a>
              </li>
            ))}
          </ul>}
      <nav className="flex gap-4 text-sm underline">
        {page > 1 && <Link href={"/teacher/questions?page=" + (page - 1)}>{messages.previous}</Link>}
        {result.data?.length === limit && <Link href={"/teacher/questions?page=" + (page + 1)}>{messages.next}</Link>}
      </nav>
    </Shell>
  );
}
