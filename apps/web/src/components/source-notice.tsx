import type { components } from "@/lib/api-schema";
import type { Messages } from "@/lib/i18n";

type Origin = components["schemas"]["QuestionOrigin"];

export function SourceNotice({ origin, messages }: { origin: Origin; messages: Messages }) {
  return <details className="rounded-xl border border-border p-3 text-xs leading-6" data-testid="source-details">
    <summary className="cursor-pointer text-muted-foreground"><span>{messages.englishOriginal}</span> · {messages.sourceDetails} · {origin.review_status === "upstream_ai_checked" ? messages.reviewPendingShort : messages.upstreamHumanChecked}</summary>
    <div className="mt-3 grid gap-3">
    <div className="flex flex-wrap gap-2">
      <span className="module-badge">{messages.englishOriginal}</span>
      <a className="module-badge" href={"https://spdx.org/licenses/" + encodeURIComponent(origin.license) + ".html"} target="_blank" rel="noreferrer noopener">{origin.license} ↗</a>
      <span>{origin.review_status === "upstream_ai_checked" ? messages.upstreamAiChecked : messages.upstreamHumanChecked}</span>
    </div>
    <p className="text-muted-foreground">{messages.openReviewNote}</p>
    <div className="flex flex-wrap gap-4 text-primary">
      <a href={origin.source_url} target="_blank" rel="noreferrer noopener">{messages.originalQuestionSource} · {origin.source_id} ↗</a>
      <a href={origin.snapshot_url} target="_blank" rel="noreferrer noopener">{messages.pinnedQuestionSource} ↗</a>
    </div>
    <details>
      <summary className="cursor-pointer text-muted-foreground">{messages.supportingSources}</summary>
      <ul className="mt-2 grid gap-2">
        {origin.references.map((reference, index) => <li key={index}>
          {reference.url?.startsWith("https://") ? <a className="text-primary underline" href={reference.url} target="_blank" rel="noreferrer noopener">
            {reference.source} · {reference.locator ?? reference.url}
          </a> : <span>{reference.source} · {reference.locator}</span>}
        </li>)}
      </ul>
    </details>
    </div>
  </details>;
}
