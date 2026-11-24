"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import type { Topic } from "@/lib/topics";
import { StartPractice } from "./start-practice";
import { Button } from "./ui/button";

type Detail = components["schemas"]["ModuleDetail"];
type Progress = components["schemas"]["ModuleProgress"];

export function ModuleActions({ module, passScore, locale, messages }: {
  module: Pick<Detail, "id" | "topic" | "version" | "progress" | "counts">;
  passScore: number; locale: Locale; messages: Messages;
}) {
  const router = useRouter();
  const [progress, setProgress] = useState<Progress | null>(module.progress);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  async function markRead() {
    if (pending || progress?.reading_done) return;
    setPending(true);
    setError(false);
    try {
      const response = await fetch("/api/learning/modules/" + module.id + "/read", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ curriculum_version: module.version }),
      });
      if (!response.ok) throw new Error();
      setProgress(await response.json());
      router.refresh();
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }
  return (
    <section className="surface module-checkpoint grid gap-5">
      <div className="grid gap-3">
        <h2 className="section-heading">{messages.moduleCheckpoint}</h2>
        <p className="text-sm leading-7 text-muted-foreground">
          {messages.moduleAssessmentNote.replace("{score}", String(passScore))}
        </p>
        {progress?.passed && <p className="text-sm font-medium text-primary">{messages.modulePassed}</p>}
        {progress?.assessment_score != null && <p className="text-sm text-muted-foreground">
          {messages.fullModuleScore} · {progress.assessment_score}/100 · {progress.assessment_correct}/{progress.assessment_total}
        </p>}
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={pending || progress?.reading_done} onClick={markRead}>
          {pending ? messages.savingReading : progress?.reading_done ? messages.markReadDone : messages.markRead}
        </Button>
        <span className="text-xs text-muted-foreground">{messages.readingRecordNote}</span>
      </div>
      {error && <p role="alert" className="text-sm text-primary">{messages.unavailable}</p>}
      <div className="flex flex-wrap items-start gap-5">
        {(module.counts.mcq ?? 0) > 0 && <StartPractice
          topic={module.topic as Topic} kind="mcq" moduleId={module.id} curriculumVersion={module.version}
          locale={locale} messages={messages}
          label={messages.startModuleQuiz.replace("{count}", String(module.counts.mcq))} />}
        {(module.counts.short_answer ?? 0) > 0 && <div className="grid gap-2">
          <StartPractice topic={module.topic as Topic} kind="short_answer" moduleId={module.id}
            curriculumVersion={module.version} locale={locale} messages={messages} label={messages.moduleWriting} />
          <p className="text-xs text-muted-foreground">{messages.writingReferenceNote}</p>
        </div>}
      </div>
    </section>
  );
}
