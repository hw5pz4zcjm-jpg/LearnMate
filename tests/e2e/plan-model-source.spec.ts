import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("a mode change requires confirmation and the old plan keeps its source", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  const headers = { Origin: "http://127.0.0.1:3100" };
  const settings = "/api/ai-settings";
  expect((await page.request.post(settings, { headers, data: { mode: "rules" } })).ok()).toBeTruthy();
  const started = await page.request.post("/api/sessions", { headers, data: {
    topic: "preprocessing", kind: "mcq", module_id: "token-vocabulary",
  } });
  expect(started.status()).toBe(201);
  const session = await started.json();
  let question = session.question;
  while (question) {
    const answer = await page.request.post("/api/attempts", { headers, data: {
      session_id: session.id, question_id: question.id, answer: question.options[0].id,
      idempotency_key: crypto.randomUUID(),
    } });
    expect(answer.ok()).toBeTruthy();
    question = (await answer.json()).next_question;
  }
  await page.goto("/practice/" + session.id + "/results");
  await expect(page.getByTestId("next-plan-mode")).toContainText("离线规则");
  const generate = page.getByRole("button", { name: "生成学习计划", exact: true });
  await generate.click();
  await expect(page.getByTestId("plan-source")).toHaveText("规则降级");

  expect((await page.request.post(settings, { headers, data: { mode: "configured" } })).ok()).toBeTruthy();
  const blocked = page.waitForResponse((r) => r.url().endsWith("/learning-plan") && r.request().method() === "POST");
  await generate.click();
  expect((await blocked).status()).toBe(409);
  await expect(page.getByTestId("next-plan-mode")).toContainText("本地模型");
  await expect(page.getByRole("status")).toContainText("AI 设置已变化");
  await expect(page.getByTestId("plan-source")).toHaveText("规则降级");
  await expect(page.getByTestId("plan-prior-mode")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("link", { name: "AI 设置", exact: true }).click();
  await expect(page.getByRole("link", { name: "返回答题报告", exact: true }))
    .toHaveAttribute("href", "/practice/" + session.id + "/results#personalized-plan");
  await page.getByRole("link", { name: "返回答题报告", exact: true }).click();
  await expect(page.getByTestId("next-plan-mode")).toContainText("本地模型");
  await expect(page.getByTestId("plan-source")).toHaveText("规则降级");
});
