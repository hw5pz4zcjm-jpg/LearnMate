"use client";

import { LessonMarkdown } from "./lesson-markdown";
import { SourceNotice } from "./source-notice";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";

export type Practice = components["schemas"]["PracticeSession"];

export function PracticePanel({ session, messages, locale }: { session: Practice; messages: Messages; locale: Locale }) {
  const router = useRouter();
  const [question, setQuestion] = useState(session.question);
  const [completed, setCompleted] = useState(session.completed);
  const [hints, setHints] = useState(session.hints);
  const [hintEvidence, setHintEvidence] = useState(session.hint_evidence);
  const [hintText, setHintText] = useState(session.hint_text);
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState<"submit" | "hint" | null>(null);
  const [pending, setPending] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const previousQuestion = useRef(question?.id);
  const retry = useRef<{ question: string; answer: string; key: string } | null>(null);

  useEffect(() => {
    if (question?.id && previousQuestion.current !== question.id) {
      heading.current?.focus({ preventScroll: true });
      heading.current?.scrollIntoView({ block: "nearest" });
    }
    previousQuestion.current = question?.id;
  }, [question?.id]);

  async function synchronize() {
    const response = await fetch("/api/sessions/" + session.id + "?locale=" + locale, { cache: "no-store" });
    if (!response.ok) throw new Error();
    const current: Practice = await response.json();
    if (!current.question) {
      router.replace("/practice/" + session.id + "/results");
      return;
    }
    setQuestion(current.question);
    setCompleted(current.completed);
    setHints(current.hints);
    setHintEvidence(current.hint_evidence);
    setHintText(current.hint_text);
    setAnswer("");
    retry.current = null;
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question || !answer.trim() || pending) return;
    setError(null);
    setPending(true);
    const normalized = answer.trim();
    if (retry.current?.question !== question.id || retry.current.answer !== normalized) {
      retry.current = { question: question.id, answer: normalized, key: crypto.randomUUID() };
    }
    try {
      const response = await fetch("/api/attempts", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: session.id, question_id: question.id, answer: normalized,
          idempotency_key: retry.current.key, locale }),
      });
      if (response.status === 409) {
        await synchronize();
        return;
      }
      if (!response.ok) throw new Error();
      const result: components["schemas"]["AttemptResult"] = await response.json();
      if (!result.next_question) {
        router.replace("/practice/" + session.id + "/results");
        return;
      }
      setCompleted((count) => Math.min(session.total, count + 1));
      setQuestion(result.next_question);
      setAnswer("");
      setHints(0);
      setHintEvidence([]);
      setHintText(null);
      retry.current = null;
    } catch {
      setError("submit");
    } finally {
      setPending(false);
    }
  }

  async function hint() {
    if (!question || pending) return;
    setError(null);
    setPending(true);
    try {
      const response = await fetch("/api/sessions/" + session.id + "/hint", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: question.id, locale }),
      });
      if (response.status === 409) {
        await synchronize();
        return;
      }
      if (!response.ok) throw new Error();
      const result: components["schemas"]["PracticeHint"] = await response.json();
      setHints(result.hints);
      setHintEvidence(result.evidence);
      setHintText(result.text);
    } catch {
      setError("hint");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="surface practice-focus p-5 sm:p-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="mode-pill">{session.kind ? messages[session.kind] : messages.legacyPractice}</span>
        <p className="text-sm text-muted-foreground" role="status">
          {messages.practiceCount} {completed}/{session.total}
        </p>
      </div>
      <progress className="practice-progress" aria-label={messages.practiceCount} value={completed} max={session.total} />
      {session.is_test && <p className="text-xs text-muted-foreground">{messages.testPractice}</p>}
      {session.source === "public_course" && <div className="grid gap-2"><span className="mode-pill w-fit">{messages.publicCoursePractice}</span><p className="text-xs leading-6 text-muted-foreground">{messages.publicPracticeNote}</p></div>}
      {question?.origin && <details className="rounded-xl border border-border p-3 text-xs leading-6">
        <summary className="cursor-pointer">
          <span>{messages.englishOriginal}</span> · {question.origin.license} · {messages.upstreamAiChecked}
        </summary>
        <div className="mt-3"><SourceNotice origin={question.origin} messages={messages} /></div>
      </details>}
      {question && (
        <form className="grid gap-5" onSubmit={submit}>
          <div className="question-body enter" key={question.id}>
            <p className="mb-3 text-xs text-muted-foreground">
              {messages.questionNumber} {Math.min(completed + 1, session.total)} / {session.total} · {messages[question.difficulty]}
            </p>
            <h2 ref={heading} tabIndex={-1} className="question-title">{session.source === "open_bank" ? <span className="sr-only">{messages.questionNumber}</span> : question.prompt}</h2>
            {session.source === "open_bank" && <LessonMarkdown content={question.prompt} />}
            {question.kind === "mcq" ? (
              <fieldset className="mt-6 grid gap-3" disabled={pending}>
                <legend className="sr-only">{messages.yourAnswer}</legend>
                {question.options.map((option, index) => (
                  <label className="practice-option" key={question.id + option.id}>
                    <input type="radio" checked={answer === option.id} onChange={() => setAnswer(option.id)}
                      name="answer" value={option.id} />
                    <span className="option-letter" aria-hidden="true">{String.fromCharCode(65 + index)}</span>
                    {session.source === "open_bank" ? <LessonMarkdown content={option.text} /> : <span>{option.text}</span>}
                  </label>
                ))}
              </fieldset>
            ) : (
              <label className="mt-6 grid gap-3 text-sm">
                {messages.yourAnswer}
                <textarea className="min-h-36 rounded-xl border border-border bg-background p-4 leading-7"
                  value={answer} maxLength={2000} disabled={pending} onChange={(e) => setAnswer(e.target.value)} />
              </label>
            )}
          </div>
          {hints > 0 && <section className="practice-hint grid gap-3" aria-label={messages.hintSource}>
            <h3 className="text-sm font-semibold">{messages.hintSource}</h3>
            <p className="text-sm leading-7">{hintText?.[locale] ?? messages.noSpecificHint}</p>
            {hintEvidence.length > 0 && <details className="text-sm">
              <summary className="cursor-pointer text-muted-foreground">{messages.supportingSources}</summary>
              {hintEvidence.map((item) => (
                <article className="evidence-card" key={item.id}>
                  <p>{item.body}</p>
                  <a href={item.source_url} target="_blank" rel="noreferrer">{messages.source} · {item.title}</a>
                </article>
              ))}
            </details>}
          </section>}
          {error && <p role="alert" className="text-sm text-primary">
            {error === "submit" ? messages.submitRetryNote : messages.practiceUnavailable}
          </p>}
          <div className={session.source === "open_bank" ? "practice-controls open-question-controls" : "practice-controls"}>
            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" variant="default" disabled={pending || !answer.trim()}>
                {pending ? messages.savingAnswer : error === "submit" ? messages.retrySubmit
                  : completed + 1 >= session.total ? messages.finishAndReview : messages.submitAndContinue}
              </Button>
              <Button disabled={pending || hints >= 3} onClick={hint}>{messages.hint}</Button>
            </div>
            <p className="text-xs leading-6 text-muted-foreground">{completed ? messages.progressSaved : messages.reviewAtEnd}</p>
          </div>
        </form>
      )}
    </section>
  );
}
