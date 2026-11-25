import { expect, test } from "../../apps/web/node_modules/@playwright/test";
import courseBank from "../../datasets/public-course-bank.json";
import openBank from "../../datasets/open-bank/questions.json";

test("mobile learner opens the public bank and gets a different question after a mistake", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/question-bank");
  await expect(page.getByRole("heading", { name: "扩展知识题库", exact: true })).toBeVisible();
  await expect(page.getByTestId("open-bank-count")).toContainText(String(openBank.questions.length));
  await expect(page.getByText("英文原题", { exact: true }).first()).toBeVisible();
  await page.goto("/learn/preprocessing/modules/token-vocabulary");
  await page.getByRole("button", { name: "开始模块检测（3 题）", exact: true }).click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const sourceSession = page.url().split("/").pop()!;
  let state = await (await page.request.get("/api/sessions/" + sourceSession)).json();
  const originalIds: string[] = [];
  while (state.question) {
    const question = state.question;
    originalIds.push(question.id);
    const key = courseBank.questions.find((q) => q.id === question.id)!.correct_option;
    const wrong = question.options.find((o: { id: string }) => o.id !== key);
    await page.locator('input[type="radio"][value="' + wrong.id + '"]').check();
    const saved = page.waitForResponse((r) => r.url().endsWith("/api/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: /提交并继续|完成并查看评价/ }).click();
    const result = await (await saved).json();
    state = { question: result.next_question };
    if (state.question) await expect(page.getByRole("heading", { name: state.question.prompt, exact: true })).toBeVisible();
  }
  await expect(page).toHaveURL(/results$/);
  const report = await (await page.request.get("/api/sessions/" + sourceSession + "/summary")).json();
  const recommendation = report.items.find((i: { recommendation: { status: string } }) => i.recommendation.status === "available").recommendation;
  await page.getByTestId("rule-alternatives").locator("summary").first().click();
  await page.getByRole("button", { name: "练一道不同的同类题", exact: true }).first().click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const nextId = page.url().split("/").pop()!;
  const next = await (await page.request.get("/api/sessions/" + nextId)).json();
  expect(next.total).toBe(1);
  expect(next.question.id).toBe(recommendation.question_id);
  expect(originalIds).not.toContain(next.question.id);
  await page.reload();
  await expect(page.getByText("英文原题", { exact: true }).first()).toBeVisible();
  const answer = openBank.questions.find((q) => q.id === next.question.id)!.correct_option;
  await expect(page.getByTestId("source-details")).not.toHaveAttribute("open", "");
  await page.getByTestId("source-details").locator("summary").first().click();
  await expect(page.getByText("固定版本题目", { exact: false })).toBeVisible();
  await page.locator('input[type="radio"][value="' + answer + '"]').check();
  await page.getByRole("button", { name: "完成并查看评价", exact: true }).click();
  await expect(page.getByTestId("report-accuracy")).toContainText("100%");
  const lesson = await (await page.request.get("/api/learning/modules/token-vocabulary")).json();
  expect(lesson.progress.assessment_score).toBe(0);
  await page.screenshot({ path: "../../.cache/remediation-mobile.png", fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});


test("extended English practice renders source math and keeps a bounded round", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "\u5b66\u751f A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.getByRole("button", { name: "English", exact: true }).click();
  const response = await page.request.post("/api/sessions", { headers: { Origin: "http://127.0.0.1:3100" }, data: { topic: "evaluation", source: "open_bank", skill: "probability", kind: "mcq", locale: "en" } });
  expect(response.status()).toBe(201);
  const state = await response.json();
  expect(state.total).toBeLessThanOrEqual(10);
  let question = state.question;
  while (question && !question.prompt.includes("$")) {
    const key = openBank.questions.find((q) => q.id === question.id)!.correct_option;
    const result = await page.request.post("/api/attempts", { headers: { Origin: "http://127.0.0.1:3100" }, data: { session_id: state.id, question_id: question.id, answer: key, idempotency_key: crypto.randomUUID(), locale: "en" } });
    question = (await result.json()).next_question;
  }
  expect(question).toBeTruthy();
  await page.goto("/practice/" + state.id);
  await expect(page.getByText("English original", { exact: true }).first()).toBeVisible();
  await expect(page.locator(".katex").first()).toBeVisible();
  await expect(page.locator(".katex-error")).toHaveCount(0);
  const promptBox = await page.locator(".question-body > .lesson-prose").boundingBox();
  const controlsBox = await page.locator(".practice-controls").boundingBox();
  expect(promptBox && controlsBox && (promptBox.y + promptBox.height <= controlsBox.y || promptBox.y >= controlsBox.y + controlsBox.height)).toBeTruthy();

  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.screenshot({ path: "../../.cache/open-bank-math-mobile.png", fullPage: true });
});
