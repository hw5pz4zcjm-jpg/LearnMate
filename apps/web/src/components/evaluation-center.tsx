"use client";

import { useEffect, useState, type FormEvent } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";

type Overview = components["schemas"]["Overview"];
type Run = components["schemas"]["RunDetail"];
type Mode = components["schemas"]["EvaluationRequest"]["mode"];

const api = "/api/teacher/evaluations";

export function EvaluationCenter({ overview, locale, messages }: { overview: Overview; locale: Locale; messages: Messages }) {
  const [version, setVersion] = useState(overview.datasets[0]?.version ?? "");
  const [mode, setMode] = useState<Mode>("ABC");
  const [perLabel, setPerLabel] = useState(1);
  const [sampleCount, setSampleCount] = useState(6);
  const [demo, setDemo] = useState(!overview.real_model_configured);
  const [id, setId] = useState(overview.runs[0]?.id ?? "");
  const [updatedRun, setUpdatedRun] = useState<Run | null>(null);
  const [runs, setRuns] = useState(overview.runs);
  const [pending, setPending] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [formError, setFormError] = useState(false);
  const [expandedRun, setExpandedRun] = useState("");
  const run = updatedRun?.id === id ? updatedRun : null;
  const busy = run?.status === "queued" || run?.status === "running";
  const selected = overview.datasets.find((item) => item.version === version);
  const number = new Intl.NumberFormat(locale);
  const percent = new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 1 });

  useEffect(() => {
    if (!id) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;

    async function load() {
      try {
        const response = await fetch(api + "/" + id, { signal: controller.signal, cache: "no-store" });
        if (!response.ok) throw new Error();
        const next: Run = await response.json();
        if (controller.signal.aborted) return;
        setLoadError("");
        setUpdatedRun(next);
        setRuns((current) => current.some((item) => item.id === next.id)
          ? current.map((item) => item.id === next.id ? next : item)
          : [next, ...current]);
        if (next.status === "queued" || next.status === "running") timer = setTimeout(load, 1500);
      } catch {
        if (!controller.signal.aborted) setLoadError(id);
      }
    }

    void load();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [id]);

  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(false);
    setPending(true);
    try {
      const response = await fetch(api, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_version: version, mode, per_label: perLabel, sample_count: sampleCount, demo }),
      });
      if (!response.ok) throw new Error();
      setId((await response.json()).id);
    } catch {
      setFormError(true);
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <section className="surface grid gap-5 p-5 enter">
        {selected ? (
          <>
            <div>
              <h2 className="section-heading">{selected.task === "teaching" ? messages.teachingEvaluation : selected.name}</h2>
              {selected.annotation_source && <p className="mode-pill mt-2">{messages.annotations[selected.annotation_source]}</p>}
              <p className="mt-1 text-sm text-muted-foreground">
                {number.format(selected.counts.train)} {messages.trainingRows} · {number.format(selected.counts.test)} {messages.testRows}
              </p>
              <a href={selected.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-sm text-primary underline">
                {selected.version} · {selected.license}
              </a>
            </div>
            <form onSubmit={start} className="grid gap-4 sm:grid-cols-2">
              <label className="grid min-w-0 gap-1 text-sm">
                {messages.dataset}
                <select className="min-w-0 w-full rounded-lg border border-border bg-background p-2" value={version} onChange={(e) => setVersion(e.target.value)}>
                  {overview.datasets.map((item) => <option key={item.version} value={item.version}>{item.version}</option>)}
                </select>
              </label>
              <label className="grid min-w-0 gap-1 text-sm">
                {messages.evaluationMode}
                <select className="min-w-0 w-full rounded-lg border border-border bg-background p-2" value={mode} onChange={(e) => setMode(e.target.value as Mode)}>
                  <option value="ABC">{messages.compareAll}</option>
                  <option value="A">A · {selected.task === "teaching" ? messages.teachingVariants.A : messages.variants.A}</option>
                  <option value="B">B · {selected.task === "teaching" ? messages.teachingVariants.B : messages.variants.B}</option>
                  <option value="C">C · {selected.task === "teaching" ? messages.teachingVariants.C : messages.variants.C}</option>
                </select>
              </label>
              <label className="grid min-w-0 gap-1 text-sm">
                {selected.task === "teaching" ? messages.teachingSampleCount : messages.samplesPerIntent}
                <input className="min-w-0 w-full rounded-lg border border-border bg-background p-2" type="number" min={1} max={selected.task === "teaching" ? Math.min(36, selected.counts.test) : 6} required
                  value={selected.task === "teaching" ? sampleCount : perLabel} onChange={(e) =>
                    selected.task === "teaching" ? setSampleCount(Number(e.target.value)) : setPerLabel(Number(e.target.value))} />
              </label>
              <label className="flex items-center gap-2 text-sm sm:self-end sm:pb-3">
                <input type="checkbox" checked={demo} disabled={!overview.real_model_configured} onChange={(e) => setDemo(e.target.checked)} />
                {messages.demoEvaluation}
              </label>
              <div className="flex flex-wrap items-center gap-3 sm:col-span-2">
                <Button type="submit" variant="default" disabled={pending || busy}>{messages.runEvaluation}</Button>
                {!demo && <span className="mode-pill">{overview.model}</span>}
                {formError && <span role="alert" className="text-sm">{messages.evaluationError}</span>}
              </div>
            </form>
          </>
        ) : <p>{messages.noEvaluationDataset}</p>}
      </section>
      {runs.length > 0 && (
        <label className="grid min-w-0 gap-2 text-sm">
          {messages.recentEvaluations}
          <select className="min-w-0 w-full rounded-lg border border-border bg-background p-2" value={id} onChange={(e) => setId(e.target.value)}>
            {runs.map((item) => <option value={item.id} key={item.id}>
              {item.version} · {item.config.variants.join("/")} · {item.config.model} · {new Date(item.created_at).toLocaleString(locale)}
            </option>)}
          </select>
        </label>
      )}
      {loadError === id && id && <p role="alert">{messages.evaluationError}</p>}
      {id && !run && loadError !== id && <p role="status">{messages.runStatuses.queued}</p>}
      {run && (
        <section className="surface grid gap-5 p-5 enter">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="section-heading">{messages.runResults}</h2>
              <p className="mt-1 text-sm text-muted-foreground" role="status">
                {messages.runStatuses[run.status]} · {run.config.model} · {run.sample_count} {messages.testRows}
              </p>
              {run.config.model_mode === "DEMO" && <p className="mt-1 text-sm text-muted-foreground">{messages.demoNoMetrics}</p>}
              {run.dataset.annotation_source && <p className="mode-pill mt-2">{messages.annotations[run.dataset.annotation_source]}</p>}
              {run.error && <p role="alert" className="mt-1 text-sm">{messages.evaluationError}</p>}
            </div>
            {!busy && (
              <div className="flex gap-3 text-sm text-primary underline">
                <a href={api + "/" + run.id + "/export?format=csv"}>CSV</a>
                <a href={api + "/" + run.id + "/export?format=json"}>JSON</a>
              </div>
            )}
          </div>
          <div className="topic-grid">
            {run.metrics.map((item) => (
              <article className="surface grid gap-1 p-4" key={item.variant}>
                <h3 className="text-sm font-semibold">{item.variant} · {run.config.task === "teaching" ? messages.teachingVariants[item.variant] : messages.variants[item.variant]}</h3>
                {run.config.task === "teaching" ? (
                  <dl className="grid gap-2 py-2 text-sm">
                    <div><dt className="text-muted-foreground">{messages.teachingMae}</dt><dd>{item.score_mae == null ? "N/A" : number.format(item.score_mae)}</dd></div>
                    <div><dt className="text-muted-foreground">{messages.teachingF1}</dt><dd>{item.diagnosis_macro_f1 == null ? "N/A" : number.format(item.diagnosis_macro_f1)}</dd></div>
                    <div><dt className="text-muted-foreground">{messages.teachingAction}</dt><dd>{item.action_accuracy == null ? "N/A" : percent.format(item.action_accuracy)}</dd></div>
                    {run.dataset.annotation_source === "synthetic" && (
                      <div><dt className="text-muted-foreground">{messages.syntheticMatches}</dt><dd>{item.reference_matches ?? 0}/{item.total}</dd></div>
                    )}
                  </dl>
                ) : <p className="text-2xl font-semibold">{item.accuracy === null ? "N/A" : percent.format(item.accuracy)}</p>}
                <p className="text-xs text-muted-foreground">{messages.validPredictions} {item.valid}/{item.total}</p>
              </article>
            ))}
          </div>
          <p className="text-sm text-muted-foreground">{run.config.task === "teaching" ? messages.teachingMetricNote : messages.unavailableMetrics}</p>
          {run.records.length > 0 && (
            <details>
              <summary className="cursor-pointer font-semibold">{messages.predictionDetails}</summary>
              <ul className="mt-3 grid gap-2 text-sm">
                {run.records.slice(0, expandedRun === run.id ? undefined : 12).map((row) => (
                  <li className="surface grid gap-1 p-3" key={row.variant + ":" + row.item_number}>
                    <span className="text-muted-foreground">{row.variant} · #{row.item_number}</span>
                    <span className="wrap-anywhere">{formatInput(row.text, run.config.task, locale)}</span>
                    <span className="wrap-anywhere">{messages.predicted}: {formatPrediction(row.prediction, run.config.task, messages)} · {messages.gold}: {formatPrediction(row.gold, run.config.task, messages)}</span>
                  </li>
                ))}
              </ul>
              {run.records.length > 12 && expandedRun !== run.id &&
                <Button className="mt-3" onClick={() => setExpandedRun(run.id)}>{messages.morePredictions}</Button>}
            </details>
          )}
        </section>
      )}
    </>
  );
}

function formatInput(value: string, task: string | undefined, locale: Locale): string {
  if (task !== "teaching") return value;
  try {
    const input = JSON.parse(value);
    return input.question.prompt[locale] + " · " + input.answer;
  } catch {
    return value;
  }
}

function formatPrediction(value: string | null, task: string | undefined, messages: Messages): string {
  if (value === null) return "N/A";
  if (task !== "teaching") return value;
  try {
    const output: { score: number; error_label: keyof Messages["diagnosis"]; next_action: keyof Messages["actions"] } = JSON.parse(value);
    return output.score + "% · " + messages.diagnosis[output.error_label] + " · " + messages.actions[output.next_action];
  } catch {
    return value;
  }
}
