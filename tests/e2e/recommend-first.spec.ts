import { expect, test } from "../../apps/web/node_modules/@playwright/test";
import bank from "../../datasets/public-course-bank.json";

test("real local model recommends an activity even when the learner guessed", async ({ page }) => {
  test.setTimeout(90000);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/learn/preprocessing/modules/token-vocabulary");
  await page.getByRole("button", { name: "开始模块检测（3 题）", exact: true }).click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const session = page.url().split("/").pop()!;
  let question = (await (await page.request.get("/api/sessions/" + session)).json()).question;
  while (question) {
    const key = bank.questions.find((q) => q.id === question.id)!.correct_option;
    const wrong = question.options.find((o: { id: string }) => o.id !== key);
    await page.locator('input[type="radio"][value="' + wrong.id + '"]').check();
    const saved = page.waitForResponse((r) => r.url().endsWith("/api/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: /提交并继续|完成并查看评价/ }).click();
    question = (await (await saved).json()).next_question;
    if (question) await expect(page.getByRole("heading", { name: question.prompt, exact: true })).toBeVisible();
  }
  await expect(page).toHaveURL(/results$/);
  await page.getByLabel("可选：当时为什么这样选？", { exact: true }).fill("我是随便选的");
  const generated = page.waitForResponse((r) => r.url().endsWith("/learning-plan") && r.request().method() === "POST", { timeout: 40000 });
  await page.getByRole("button", { name: "生成学习计划", exact: true }).click();
  const response = await generated;
  expect(response.status()).toBe(201);
  const plan = await response.json();
  expect(plan.run.decision_source).toBe("local_model");
  expect(plan.run.decision.action).not.toBe("clarify");
  expect(plan.target || plan.run.retrieval.lesson_url || plan.run.retrieval.answer_review_url).toBeTruthy();
  expect(plan.run.recommendation_assessment.probability).toBeNull();
  expect(plan.run.recommendation_assessment.calibrated).toBe(false);
  await expect(page.getByRole("button", { name: "执行学习计划", exact: true })).toBeEnabled();
  await expect(page.getByTestId("recommendation-assessment")).toBeVisible();
  if (plan.run.recommendation_assessment.invite_more_context) await expect(page.getByTestId("optional-plan-context")).toBeVisible();
  await page.screenshot({ path: "../../.cache/recommend-first-mobile.png", fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.reload();
  await expect(page.getByTestId("recommendation-assessment")).toBeVisible();
  expect((await (await page.request.get("/api/sessions/" + session + "/learning-plan")).json()).id).toBe(plan.id);
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByTestId("recommendation-assessment")).toContainText("Recommendation confidence");
});

test("DEMO fallback offers optional context last and can open the saved explanation", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  const headers = { Origin: "http://127.0.0.1:3100" };
  const created = await page.request.post("/api/sessions", { headers, data: { topic: "preprocessing", kind: "mcq", use_test: true } });
  expect(created.status()).toBe(201);
  const state = await created.json();
  let question = state.question;
  while (question) {
    const result = await page.request.post("/api/attempts", { headers, data: { session_id: state.id, question_id: question.id, answer: question.options[0].id, locale: "zh", idempotency_key: crypto.randomUUID() } });
    expect(result.status()).toBe(200);
    question = (await result.json()).next_question;
  }
  await page.goto("/practice/" + state.id + "/results");
  const report = await (await page.request.get("/api/sessions/" + state.id + "/summary")).json();
  const anchor = report.items[report.items.length - 1].question_id;
  await page.getByRole("combobox").selectOption(anchor);
  await page.getByLabel("可选：当时为什么这样选？", { exact: true }).fill("随便选的");
  let planned = page.waitForResponse((r) => r.url().endsWith("/learning-plan") && r.request().method() === "POST");
  await page.getByRole("button", { name: "生成学习计划", exact: true }).click();
  let plan = await (await planned).json();
  expect(plan.run.decision.action).toBe("review");
  await expect(page.getByTestId("optional-plan-context")).toBeVisible();
  const execute = page.getByRole("button", { name: "执行学习计划", exact: true });
  expect((await execute.boundingBox())!.y).toBeLessThan((await page.getByTestId("optional-plan-context").boundingBox())!.y);
  await page.getByRole("button", { name: "补充一点思路", exact: true }).click();
  await page.getByLabel("补充作答思路", { exact: true }).fill("我把词元化和模型预测的步骤弄混了");
  planned = page.waitForResponse((r) => r.url().endsWith("/learning-plan") && r.request().method() === "POST");
  await page.getByRole("button", { name: "根据补充调整推荐", exact: true }).click();
  const changed = await (await planned).json();
  expect(changed.id).not.toBe(plan.id);
  plan = changed;
  await page.reload();
  await expect(page.getByTestId("optional-plan-context")).toBeVisible();
  await page.getByRole("button", { name: "执行学习计划", exact: true }).click();
  await expect(page).toHaveURL(new RegExp("results#review-" + anchor + "$"));
  await expect(page.locator('[id="review-' + anchor + '"]')).toHaveAttribute("open", "");
});
