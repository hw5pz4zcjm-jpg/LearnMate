import { cookies } from "next/headers";
import type { components } from "./api-schema";

export type Identity = components["schemas"]["Identity"];
export type Progress = components["schemas"]["Progress"];
export type DemoAccount = components["schemas"]["DemoLogin"]["handle"];

const apiOrigin = process.env.LEARNMATE_API_ORIGIN ?? "http://127.0.0.1:8000";

export async function getApi<T>(path: string): Promise<{ status: number; data: T | null }> {
  const token = (await cookies()).get("learnmate_session")?.value;
  try {
    const response = await fetch(apiOrigin + path, {
      headers: token ? { Cookie: "learnmate_session=" + encodeURIComponent(token) } : {},
      cache: "no-store",
      signal: AbortSignal.timeout(3500),
    });
    return { status: response.status, data: response.ok ? await response.json() : null };
  } catch {
    return { status: 503, data: null };
  }
}
