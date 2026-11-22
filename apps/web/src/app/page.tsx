import { Shell, StatusPanel } from "@/components/shell";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Home() {
  const messages = getMessages(await getLocale());
  const [health, user] = await Promise.all([
    getApi("/api/health"),
    getApi<Identity>("/api/auth/me"),
  ]);
  return (
    <Shell user={user.data}>
      <header className="max-w-xl">
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{messages.subtitle}</h1>
        <p className="mt-3 text-muted-foreground">{messages.intro}</p>
      </header>
      {health.status !== 200 && <StatusPanel message={messages.unavailable} retry={messages.retry} href="/" />}
    </Shell>
  );
}
