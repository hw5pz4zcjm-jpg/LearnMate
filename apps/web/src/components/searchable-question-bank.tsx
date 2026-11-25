"use client";

import { useEffect, useState } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { topics, type Topic } from "@/lib/topics";
import { StartPractice } from "./start-practice";
import { WorkspaceIcon } from "./workspace-icon";
import { Button } from "./ui/button";

type Directory = components["schemas"]["OpenDirectory"];
type Labels = Record<string, { en: string; zh: string }>;

export function SearchableQuestionBank({ directory, locale, messages, labels, canPractice, initialQuery, initialTopic }: {
  directory: Directory; locale: Locale; messages: Messages; labels: Labels; canPractice: boolean;
  initialQuery: string; initialTopic: Topic | "all";
}) {
  const [query, setQuery] = useState(initialQuery);
  const [topic, setTopic] = useState(initialTopic);
  useEffect(() => {
    const url = new URL(window.location.href);
    if (query) url.searchParams.set("q", query); else url.searchParams.delete("q");
    if (topic !== "all") url.searchParams.set("topic", topic); else url.searchParams.delete("topic");
    window.history.replaceState(null, "", url.pathname + url.search + url.hash);
  }, [query, topic]);
  const words = query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  const filtered = directory.skills.filter((skill) => {
    const searchable = [skill.id, skill.title, labels[skill.id]?.en, labels[skill.id]?.zh, messages[skill.topic]].join(" ").toLocaleLowerCase();
    return (topic === "all" || skill.topic === topic) && words.every((word) => searchable.includes(word));
  });
  function clear() { setQuery(""); setTopic("all"); }
  return <section className="grid gap-5" aria-label={messages.practiceSkillDirectory}>
    <div className="surface grid gap-4 p-4 sm:p-5">
      <label className="grid gap-2 text-sm font-medium" htmlFor="skill-search">{messages.searchSkills}<span className="flex items-center gap-3 rounded-xl border border-border bg-background px-3 py-2"><WorkspaceIcon name="search" size={18} /><input id="skill-search" type="search" className="min-w-0 w-full bg-transparent py-1 font-normal outline-none" value={query} maxLength={120} onChange={(event) => setQuery(event.target.value)} placeholder={messages.searchSkillsPlaceholder} aria-controls="skill-results" /></span></label>
      <div className="flex flex-wrap gap-2" role="group" aria-label={messages.filterTopic}>{(["all", ...topics] as const).map((value) => <Button key={value} variant="outline" aria-pressed={topic === value} onClick={() => setTopic(value)} className={topic === value ? "border-primary/50 bg-primary/10 text-primary" : ""}>{value === "all" ? messages.allTopics : messages[value]}</Button>)}</div>
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-muted-foreground"><p role="status">{filtered.length} {messages.fineSkills} · {filtered.reduce((total, skill) => total + skill.count, 0)} {messages.knowledgeQuestions}</p>{(query || topic !== "all") && <button className="text-primary underline" onClick={clear}>{messages.clearSkillFilters}</button>}</div>
    </div>
    <div id="skill-results" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{filtered.map((skill) => <article key={skill.id} className="surface grid content-between gap-5 p-5" data-testid="skill-card">
      <div className="grid gap-2"><p className="text-xs text-muted-foreground">{messages[skill.topic]}</p><h2 className="font-semibold">{labels[skill.id]?.[locale] ?? skill.title}</h2><p className="text-sm text-muted-foreground">{skill.count} {messages.knowledgeQuestions}</p></div>
      {canPractice && <StartPractice topic={skill.topic} kind="mcq" skill={skill.id} locale={locale} messages={messages} label={messages.startOpenRound} />}
    </article>)}</div>
    {!filtered.length && <div className="surface grid justify-items-start gap-3 p-6"><h2 className="font-semibold">{messages.noMatchingSkills}</h2><p className="text-sm text-muted-foreground">{messages.tryAnotherSkillSearch}</p><Button variant="outline" onClick={clear}>{messages.resetSkillDirectory}</Button></div>}
  </section>;
}
