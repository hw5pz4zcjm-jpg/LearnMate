"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";
import { LessonMarkdown } from "./lesson-markdown";

type Recommendation = components["schemas"]["Recommendation"];

export function RemediationCard({ recommendation: rec, sessionId, questionId, locale, messages }: {
  recommendation: Recommendation; sessionId: string; questionId: string; locale: Locale; messages: Messages;
}) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  async function start() {
    setPending(true);
    setError(false);
    try {
      const response = await fetch("/api/sessions/" + sessionId + "/recommendation", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: questionId, locale }),
      });
      if (!response.ok) throw new Error();
      const session: components["schemas"]["PracticeSession"] = await response.json();
      router.push("/practice/" + session.id);
    } catch {
      setError(true);
      setPending(false);
    }
  }
  return <article className="grid gap-3 rounded-xl border border-primary/20 bg-primary/5 p-4" data-testid="different-question-recommendation">
    <h4 className="text-sm font-semibold">{messages.differentQuestionTitle}</h4>
    {rec.diagnosis && <details>
      <summary className="cursor-pointer text-xs text-muted-foreground">{messages.possibleMisconception}</summary>
      <LessonMarkdown content={rec.diagnosis[locale]} />
    </details>}
    {rec.status === "available" && rec.prompt ? <>
      <p className="text-xs text-muted-foreground">{rec.skill_title} · {messages.englishOriginal}</p>
      <LessonMarkdown content={rec.prompt[locale]} />
      <p className="text-xs leading-6 text-muted-foreground">
        {rec.match_basis === "option_explanation" ? messages.optionMatchingReason : messages.skillMatchingReason}
        {rec.matched_terms.length > 0 && <span className="block">{messages.matchingTerms} · {rec.matched_terms.join(", ")}</span>}
      </p>
      <Button disabled={pending} onClick={start}>
        {pending ? messages.practiceLoading : rec.resume_session_id ? messages.resumeDifferentQuestion : messages.startDifferentQuestion}
      </Button>
    </> : <p className="text-sm leading-7 text-muted-foreground">
      {rec.status === "unsupported" ? messages.unsupportedDifferentQuestion : messages.noUnseenQuestion}
    </p>}
    {error && <p role="alert" className="text-xs text-primary">{messages.recommendationUnavailable}</p>}
  </article>;
}
