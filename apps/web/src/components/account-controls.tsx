"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import type { DemoAccount, Identity } from "@/lib/api";
import type { Locale, Messages } from "@/lib/i18n";

const accountLabels = {
  "student-a": "studentA",
  "student-b": "studentB",
  teacher: "teacher",
} as const;

export function LocaleControl({ locale, messages }: { locale: Locale; messages: Messages }) {
  const router = useRouter();
  function chooseLocale(nextLocale: Locale) {
    document.cookie = "learnmate_locale=" + nextLocale + "; Path=/; Max-Age=31536000; SameSite=Lax";
    router.refresh();
  }

  return (
    <div role="group" aria-label={messages.language} className="locale-control flex flex-wrap gap-1">
      <Button aria-pressed={locale === "zh"} onClick={() => chooseLocale("zh")}>中文</Button>
      <Button aria-pressed={locale === "en"} onClick={() => chooseLocale("en")}>English</Button>
    </div>
  );
}

export function AccountControls({ messages, current }: { messages: Messages; current: Identity | null }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);

  async function changeAccount(handle?: DemoAccount) {
    setPending(true);
    setError(false);
    try {
      const response = await fetch(handle ? "/api/auth/demo-login" : "/api/auth/logout", {
        method: "POST",
        headers: handle ? { "Content-Type": "application/json" } : undefined,
        body: handle ? JSON.stringify({ handle }) : undefined,
      });
      if (!response.ok) {
        setError(true);
        return;
      }
      if (!handle) {
        // Reload so protected pages cannot reuse data cached for the previous session.
        // eslint-disable-next-line @next/next/no-location-assign-relative-destination
        window.location.assign("/");
        return;
      }
      const user: Identity = await response.json();
      window.location.assign(user.role === "teacher" ? "/teacher" : "/dashboard");
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }

  const currentLabel = current ? accountLabels[current.handle as DemoAccount] : null;

  return (
    <section className="grid gap-3">
      {current && <p className="text-sm">{messages.identity}{currentLabel ? messages[currentLabel] : current.handle}</p>}
      <h2 className="text-sm font-semibold">{messages.choose}</h2>
      <div className="flex flex-wrap gap-2">
        {(Object.keys(accountLabels) as DemoAccount[]).map((handle) => (
          <Button key={handle} aria-pressed={current?.handle === handle} disabled={pending} onClick={() => changeAccount(handle)}>
            {messages[accountLabels[handle]]}
          </Button>
        ))}
        {current && <Button disabled={pending} onClick={() => changeAccount()}>{messages.signOut}</Button>}
      </div>
      {error && <p role="alert" className="text-sm">{messages.unavailable}</p>}
    </section>
  );
}
