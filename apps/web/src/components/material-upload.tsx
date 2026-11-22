"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import type { Locale, Messages } from "@/lib/i18n";
import { topics } from "@/lib/topics";

const maxBytes = 128 * 1024;

export function MaterialUpload({ locale, messages }: { locale: Locale; messages: Messages }) {
  const router = useRouter();
  const [status, setStatus] = useState<"idle" | "loading" | "done" | "failed" | "invalid">("idle");

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const file = fields.get("file");
    if (!(file instanceof File) || !file.size || file.size > maxBytes || !/\.(md|txt)$/i.test(file.name)) {
      setStatus("invalid");
      return;
    }
    setStatus("loading");
    try {
      const body = JSON.stringify({
        filename: file.name,
        title: fields.get("title"),
        topic: fields.get("topic"),
        locale: fields.get("locale"),
        content: await file.text(),
      });
      if (new TextEncoder().encode(body).byteLength > maxBytes) {
        setStatus("invalid");
        return;
      }
      const response = await fetch("/api/teacher/materials", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
      });
      if (!response.ok) {
        setStatus("failed");
        return;
      }
      form.reset();
      setStatus("done");
      router.refresh();
    } catch {
      setStatus("failed");
    }
  }

  return (
    <form onSubmit={upload} className="grid gap-3 rounded-lg border border-border p-4">
      <h2 className="font-semibold">{messages.uploadMaterial}</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="grid gap-1 text-sm">{messages.materialTitle}
          <input className="rounded-md border border-border p-2" name="title" maxLength={180} required />
        </label>
        <label className="grid gap-1 text-sm">{messages.materialTopic}
          <select className="rounded-md border border-border p-2" name="topic">
            {topics.map((topic) => <option key={topic} value={topic}>{messages[topic]}</option>)}
          </select>
        </label>
        <label className="grid gap-1 text-sm">{messages.materialLanguage}
          <select className="rounded-md border border-border p-2" name="locale" defaultValue={locale}>
            <option value="zh">中文</option><option value="en">English</option>
          </select>
        </label>
        <label className="grid min-w-0 gap-1 text-sm">{messages.materialFile}
          <input className="min-w-0 rounded-md border border-border p-2" type="file"
            name="file" accept=".txt,.md,text/plain,text/markdown" required />
        </label>
      </div>
      <Button type="submit" variant="default" className="justify-self-start" disabled={status === "loading"}>
        {status === "loading" ? messages.uploading : messages.uploadMaterial}
      </Button>
      {status === "done" && <p role="status" className="text-sm">{messages.uploadSuccess}</p>}
      {status === "invalid" && <p role="alert" className="text-sm">{messages.invalidUpload}</p>}
      {status === "failed" && <p role="alert" className="text-sm">{messages.uploadFailed}</p>}
    </form>
  );
}
