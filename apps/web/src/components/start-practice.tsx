"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "./ui/button";
import type { Locale, Messages } from "@/lib/i18n";
import type { Topic } from "@/lib/topics";

export function StartPractice({ topic, kind, locale, messages }: {
  topic: Topic; kind: "mcq" | "short_answer"; locale: Locale; messages: Messages;
}) {
  const router = useRouter();
  const [error, setError] = useState(false);
  const [pending, setPending] = useState(false);

  async function start() {
    setError(false);
    setPending(true);
    try {
      const response = await fetch("/api/sessions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, kind, locale }),
      });
      if (!response.ok) throw new Error();
      const session = await response.json();
      router.push("/practice/" + session.id);
    } catch {
      setError(true);
      setPending(false);
    }
  }

  return (
    <div className="grid justify-items-start gap-3">
      <Button variant="default" disabled={pending} onClick={start}>
        {pending ? messages.practiceLoading : messages.practiceStarts[kind]}
      </Button>
      {error && <span role="alert" className="text-sm text-muted-foreground">{messages.practiceUnavailable}</span>}
    </div>
  );
}
