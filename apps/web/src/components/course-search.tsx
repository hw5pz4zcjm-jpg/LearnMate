"use client";

import { useFormStatus } from "react-dom";
import { Button } from "./ui/button";

export function CourseSearchButton({ label, pendingLabel }: { label: string; pendingLabel: string }) {
  const { pending } = useFormStatus();
  return <Button type="submit" variant="default" disabled={pending}>{pending ? pendingLabel : label}</Button>;
}
