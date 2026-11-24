"use client";

import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { PracticeFeedback, type Attempt } from "./practice-feedback";
import { Button } from "./ui/button";

export type Practice = components["schemas"]["PracticeSession"];

export function PracticePanel({ session, messages, locale }: { session: Practice; messages: Messages; locale: Locale }) {
  const [question, setQuestion] = useState(session.question);
  const [completed, setCompleted] = useState(session.completed);
  const [hints, setHints] = useState(session.hints);
  const [hintEvidence, setHintEvidence] = useState(session.hint_evidence);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<Attempt | null>(null);
  const [error, setError] = useState(false);
  const [pending, setPending] = useState(false);
  const retry = useRef<{ question: string; answer: string; key: string } | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question || !answer.trim() || pending || result) return;
    setError(false);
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
      if (!response.ok) throw new Error();
      setResult(await response.json());
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }

  async function hint() {
    if (!question || pending) return;
    setError(false);
    setPending(true);
    try {
      const response = await fetch("/api/sessions/" + session.id + "/hint", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: question.id }),
      });
      if (!response.ok) throw new Error();
      const hint: components["schemas"]["PracticeHint"] = await response.json();
      setHints(hint.hints);
      setHintEvidence(hint.evidence);
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }

  function advance() {
    if (!result) return;
    setCompleted((count) => result.next_action === "clarify" ? count : Math.min(session.total, count + 1));
    setQuestion(result.next_question);
    setResult(null);
    setAnswer("");
    setHints(0);
    setHintEvidence([]);
    retry.current = null;
  }

  const correctOption = question?.options.find((item) => item.id === result?.correct_option);
  return (
    <section className="surface grid gap-5 p-5 sm:p-7 enter">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {session.is_test && <p className="mode-pill">{messages.testPractice}</p>}
        <p className="text-sm text-muted-foreground">
          {session.kind ? messages[session.kind] : messages.legacyPractice} · {messages.practiceCount} {completed}/{session.total}
        </p>
      </div>
      {question ? (
        <form className="grid gap-4" onSubmit={submit}>
          <h2 className="text-xl font-semibold">{question.prompt}</h2>
          <p className="text-sm text-muted-foreground">{messages[question.difficulty]}</p>
          {question.kind === "mcq" ? (
            <fieldset className="grid gap-2" disabled={pending || !!result}>
              <legend className="sr-only">{messages.yourAnswer}</legend>
              {question.options.map((option) => (
                <label className="surface flex cursor-pointer items-start gap-3 p-3 has-checked:border-primary" key={option.id}>
                  <input className="mt-1 accent-primary" type="radio" checked={answer === option.id}
                    onChange={() => setAnswer(option.id)} name="answer" value={option.id} />
                  <span>{option.text}</span>
                </label>
              ))}
            </fieldset>
          ) : (
            <label className="grid gap-2">
              {messages.yourAnswer}
              <textarea className="min-h-28 rounded-lg border border-border bg-background p-3"
                value={answer} maxLength={2000} disabled={pending || !!result} onChange={(e) => setAnswer(e.target.value)} />
            </label>
          )}
          {!result && <div className="flex flex-wrap gap-3">
            <Button type="submit" variant="default" disabled={pending || !answer.trim()}>{messages.submitAnswer}</Button>
            <Button disabled={pending || hints >= 3} onClick={hint}>{messages.hint}</Button>
          </div>}
          {hints > 0 && !result && <section className="grid gap-3" aria-label={messages.hintSource}>
            <p className="text-sm text-muted-foreground" role="status">
              {question.kind === "mcq" ? messages.choiceHint : messages.rubricHint}
            </p>
            {hintEvidence.map((item) => (
              <article className="surface evidence-card" key={item.id}>
                <h3>{messages.hintSource}</h3>
                <p>{item.body}</p>
                <a href={item.source_url} target="_blank" rel="noreferrer">
                  {item.title} · {item.line_start}–{item.line_end}
                </a>
              </article>
            ))}
          </section>}
        </form>
      ) : <p>{messages.practiceComplete}</p>}

      {error && <p role="alert" className="text-sm">{messages.practiceUnavailable}</p>}
      {result && (
        <section className="grid gap-4 border-t border-border pt-5 enter" aria-live="polite">
          <h2 className="section-heading">{messages.feedback}</h2>
          {correctOption && <p className="text-sm">{messages.correctAnswer} · {correctOption.text}</p>}
          <PracticeFeedback result={result} messages={messages} locale={locale} />
          <Button className="justify-self-start" variant="default" onClick={advance}>
            {result.next_question ? messages.continuePractice : messages.finishPractice}
          </Button>
        </section>
      )}
      {!question && <Link className="text-primary underline" href={"/learn/" + session.topic + "?view=" + (session.kind ?? "overview")}>{messages[session.topic]}</Link>}
    </section>
  );
}
