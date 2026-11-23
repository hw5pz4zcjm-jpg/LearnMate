"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";
import { WorkspaceIcon } from "./workspace-icon";

type Workspace = components["schemas"]["ReviewWorkspace"];
type Decision = components["schemas"]["RecordReview"]["decision"];
type Status = components["schemas"]["ReviewItem"]["status"];
const endpoint = "/api/teacher/question-review";
const input = "rounded-lg border border-border bg-background px-3 py-2";

export function QuestionReview({ initial, locale, messages }: { initial: Workspace; locale: Locale; messages: Messages }) {
  const [workspace, setWorkspace] = useState(initial);
  const [index, setIndex] = useState(0);
  const [filter, setFilter] = useState<"all" | Status>("all");
  const [reviewer, setReviewer] = useState("");
  const [decision, setDecision] = useState<Decision | "">("");
  const [note, setNote] = useState("");
  const [pending, setPending] = useState(false);
  const [feedback, setFeedback] = useState<{ error: boolean; text: string } | null>(null);
  const published = workspace.published_count !== null;

  const positions = workspace.items.flatMap((item, position) =>
    filter === "all" || item.status === filter ? [position] : []);
  const position = positions.includes(index) ? index : positions[0];
  const current = position === undefined ? undefined : workspace.items[position];
  const offset = positions.indexOf(position);

  function select(position: number) {
    setIndex(position);
    setDecision("");
    setNote("");
    setFeedback(null);
  }

  async function request(path: string, method: "PUT" | "POST", body: object) {
    const result = await fetch(endpoint + path, {
      method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!result.ok) {
      const error = await result.json().catch(() => null);
      throw new Error(error?.detail === "draft_changed" ? messages.reviewDraftChanged
        : error?.detail === "publication_conflict" ? messages.reviewPublicationConflict
        : error?.detail === "invalid_reviewer" ? messages.reviewInvalidName
        : messages.reviewSaveError);
    }
    return result.json();
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!current || !reviewer.trim() || !decision || pending || published) return;
    setPending(true);
    setFeedback(null);
    try {
      const next: Workspace = await request("/" + current.id, "PUT", {
        version: workspace.version, digest: current.digest, reviewer, decision, note,
      });
      setWorkspace(next);
      setDecision("");
      setNote("");
      setFeedback({ error: false, text: messages.reviewSaved });
    } catch (error) {
      setFeedback({ error: true, text: error instanceof Error ? error.message : messages.reviewSaveError });
    } finally {
      setPending(false);
    }
  }

  async function publish() {
    if (!workspace.can_publish || pending) return;
    setPending(true);
    setFeedback(null);
    try {
      const result: components["schemas"]["PublishResult"] = await request("/publish", "POST", {
        version: workspace.version,
      });
      setWorkspace({ ...workspace, can_publish: false, published_count: result.published_count });
      setFeedback({ error: false, text: messages.reviewPublished });
    } catch (error) {
      setFeedback({ error: true, text: error instanceof Error ? error.message : messages.reviewSaveError });
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <section className="surface grid gap-4 p-5 enter">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="mode-pill">{workspace.version}</span>
          {published ? <Link href="/teacher/questions" className="text-sm text-primary underline">{messages.reviewPublished}</Link>
            : <Button variant="default" disabled={!workspace.can_publish || pending} onClick={publish}>
                {messages.reviewPublish}
              </Button>}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-lg border border-border p-3">
            <p className="text-xs text-muted-foreground">{messages.reviewApprovedCount}</p>
            <p className="mt-1 text-2xl font-semibold">{workspace.approved}/{workspace.total}</p>
          </div>
          <div className="rounded-lg border border-border p-3">
            <p className="text-xs text-muted-foreground">{messages.reviewDoubleCount}</p>
            <p className="mt-1 text-2xl font-semibold">{workspace.double_checked}</p>
          </div>
        </div>
        {!published && <p className="text-sm text-muted-foreground">{messages.reviewInstructions}</p>}
        {feedback && <p role={feedback.error ? "alert" : "status"} className="text-sm">{feedback.text}</p>}
      </section>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(240px,300px)]">
        <section className="surface grid min-w-0 content-start gap-5 p-5 enter">
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="grid min-w-0 gap-1 text-sm">
              {messages.reviewFilter}
              <select className={input} value={filter} disabled={pending} onChange={(event) => {
                setFilter(event.target.value as "all" | Status);
                select(0);
              }}>
                <option value="all">{messages.reviewAll}</option>
                {Object.entries(messages.reviewStatuses).map(([key, label]) =>
                  <option key={key} value={key}>{label}</option>)}
              </select>
            </label>
            <label className="grid min-w-0 gap-1 text-sm">
              {messages.reviewSelect}
              <select className={input + " min-w-0"} value={position ?? ""} disabled={pending || !positions.length}
                onChange={(event) => select(Number(event.target.value))}>
                {!positions.length && <option value="">{messages.noResults}</option>}
                {positions.map((value) => (
                  <option value={value} key={value}>{value + 1}. {workspace.items[value].prompt[locale]}</option>
                ))}
              </select>
            </label>
          </div>
          {current ? (
            <>
              <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                <span>{position + 1}/{workspace.total}</span>
                <span>· {messages[current.topic]}</span><span>· {messages[current.kind]}</span>
                <span>· {messages.reviewStatuses[current.status]}</span>
              </div>
              <div className="grid gap-2">
                <h2 className="wrap-anywhere text-xl font-semibold">{current.prompt[locale]}</h2>
                <p className="wrap-anywhere text-sm text-muted-foreground" lang={locale === "zh" ? "en" : "zh"}>
                  {current.prompt[locale === "zh" ? "en" : "zh"]}
                </p>
              </div>
              <ul className="grid gap-2">
                {current.kind === "mcq" ? current.options?.map((option) => (
                  <li key={option.id} className="rounded-md border border-border p-3 text-sm">
                    <p className={option.id === current.correct_option ? "text-primary" : undefined}>
                      {option.text[locale]} {option.id === current.correct_option && <strong>· {messages.correctAnswer}</strong>}
                    </p>
                    <p className="mt-1 text-muted-foreground">{option.text[locale === "zh" ? "en" : "zh"]}</p>
                  </li>
                )) : current.rubric?.map((criterion, itemIndex) => (
                  <li key={itemIndex} className="rounded-md border border-border p-3 text-sm">
                    <p>{criterion[locale]}</p>
                    <p className="mt-1 text-muted-foreground">{criterion[locale === "zh" ? "en" : "zh"]}</p>
                  </li>
                ))}
              </ul>
              <a href={current.citation_url} target="_blank" rel="noreferrer"
                className="flex w-fit items-center gap-1 text-sm text-primary underline">
                <WorkspaceIcon name="external" size={16} />{messages.source}
              </a>
              <div className="flex flex-wrap gap-2">
                <Button disabled={pending || offset <= 0} onClick={() => select(positions[offset - 1])}>{messages.previous}</Button>
                <Button disabled={pending || offset >= positions.length - 1} onClick={() => select(positions[offset + 1])}>{messages.next}</Button>
              </div>
            </>
          ) : <p className="text-sm text-muted-foreground">{messages.noResults}</p>}
        </section>

        {current && <aside className="surface grid min-w-0 content-start gap-4 p-5 enter">
          <h2 className="section-heading">{messages.reviewDecisionTitle}</h2>
          {!published && <form className="grid gap-3" onSubmit={save}>
            <label className="grid gap-1 text-sm">
              {messages.reviewName}
              <input className={input} value={reviewer} maxLength={80} autoComplete="name" required
                onChange={(event) => setReviewer(event.target.value)} />
            </label>
            <label className="grid gap-1 text-sm">
              {messages.reviewDecision}
              <select className={input} value={decision} required onChange={(event) => setDecision(event.target.value as Decision | "")}>
                <option value="" disabled>{messages.reviewSelectDecision}</option>
                <option value="approved">{messages.reviewDecisions.approved}</option>
                <option value="needs_changes">{messages.reviewDecisions.needs_changes}</option>
              </select>
            </label>
            <label className="grid gap-1 text-sm">
              {messages.reviewNote}
              <textarea className={input + " min-h-20"} value={note} maxLength={500}
                onChange={(event) => setNote(event.target.value)} />
            </label>
            <Button type="submit" variant="default" disabled={pending || !reviewer.trim() || !decision}>{messages.reviewSave}</Button>
          </form>}
          {current.reviews.length > 0 && <ul className="grid gap-2">
            {current.reviews.map((review) => (
              <li className="wrap-anywhere border-t border-border pt-2 text-sm" key={review.reviewer}>
                <p>{review.reviewer} · {messages.reviewDecisions[review.decision]}</p>
                <p className="text-xs text-muted-foreground">{review.reviewed_on}</p>
                {review.note && <p className="mt-1 text-xs">{review.note}</p>}
              </li>
            ))}
          </ul>}
        </aside>}
      </div>
    </>
  );
}
