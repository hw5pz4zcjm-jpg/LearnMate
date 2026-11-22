import { cookies } from "next/headers";
import en from "../../messages/en.json";
import zh from "../../messages/zh.json";

export type Locale = "zh" | "en";
export type Messages = typeof en;

export async function getLocale(): Promise<Locale> {
  return (await cookies()).get("learnmate_locale")?.value === "en" ? "en" : "zh";
}

export function getMessages(locale: Locale): Messages {
  return locale === "en" ? en : zh;
}
