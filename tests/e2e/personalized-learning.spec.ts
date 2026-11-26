import { expect, test } from "../../apps/web/node_modules/@playwright/test";
import courseBank from "../../datasets/public-course-bank.json";
import openBank from "../../datasets/open-bank/questions.json";

test("learner saves goals, gets a persistent Agent plan and can execute it", async ({ page }) => {
  test.setTimeout(90000);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/learning-profile");
  await expect(page.getByRole("heading", { name: "我的学习画像", exact: true })).toBeVisible();
  await page.getByLabel("学习目标", { exact: true }).selectOption("practice");
  await page.getByLabel("本次时间预算（分钟）", { exact: true }).fill("10");
  await page.getByLabel("接受英文原题", { exact: true }).check();
  await page.getByRole("button", { name: "保存学习偏好", exact: true }).click();
  await expect(page.getByRole("status")).toContainText("已保存");
  await page.reload();
  await expect(page.getByLabel("学习目标", { exact: true })).toHaveValue("practice");
  await page.goto("/learn/preprocessing/modules/token-vocabulary");
  await page.getByRole("button", { name: "开始模块检测（3 题）", exact: true }).click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const source = page.url().split("/").pop()!;
  let question = (await (await page.request.get("/api/sessions/" + source)).json()).question;
  while (question) {
    const key = courseBank.questions.find((q) => q.id === question.id)!.correct_option;
    const wrong = question.options.find((o: { id: string }) => o.id !== key);
    await page.locator('input[type="radio"][value="' + wrong.id + '"]').check();
    const saved = page.waitForResponse((r) => r.url().endsWith("/api/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: /提交并继续|完成并查看评价/ }).click();
    question = (await (await saved).json()).next_question;
    if (question) await expect(page.getByRole("heading", { name: question.prompt, exact: true })).toBeVisible();
  }
  await expect(page).toHaveURL(/results$/);
  await expect(page.getByRole("heading", { name: "个性化下一步", exact: true })).toBeVisible();
  await page.getByLabel("可选：当时为什么这样选？", { exact: true }).fill("我以为每个词都必须有完整词元。");
  let posts = 0;
  page.on("request", (r) => { if (r.method() === "POST" && r.url().endsWith("/learning-plan")) posts++; });
  const planned = page.waitForResponse((r) => r.url().endsWith("/learning-plan") && r.request().method() === "POST", { timeout: 60000 });
  await page.getByRole("button", { name: "生成学习计划", exact: true }).click();
  const response = await planned;
  expect(response.status()).toBe(201);
  const plan = await response.json();
  await expect(page.getByTestId("plan-action")).toBeVisible();
  await expect(page.getByTestId("plan-source")).toContainText(plan.run.decision_source === "local_model" ? "本地模型建议" : "规则降级");
  expect(plan.run.context.preferences.minutes).toBe(10);
  expect(plan.run.trace).toEqual(["collect_state", "retrieve_evidence", "diagnose_plan", "validate_plan", "assess_recommendation"]);
  await page.reload();
  await expect(page.getByTestId("plan-action")).toBeVisible();
  expect(posts).toBe(1);
  expect((await (await page.request.get("/api/sessions/" + source + "/learning-plan")).json()).id).toBe(plan.id);
  await page.screenshot({ path: "../../.cache/personalized-plan-mobile.png", fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  if (plan.target) {
    await page.getByRole("button", { name: "执行学习计划", exact: true }).click();
    await expect(page).toHaveURL(/practice\/[^/]+$/);
    const child = await (await page.request.get("/api/sessions/" + page.url().split("/").pop())).json();
    expect(child.total).toBe(1);
    const key = [...courseBank.questions, ...openBank.questions].find((q) => q.id === child.question.id)!.correct_option;
    await page.locator('input[type="radio"][value="' + key + '"]').check();
    await page.getByRole("button", { name: "完成并查看评价", exact: true }).click();
    await expect(page).toHaveURL(/results$/);
    const progress = await (await page.request.get("/api/learning/modules/token-vocabulary")).json();
    expect(progress.progress.assessment_score).toBe(0);
  } else if (plan.run.decision.action !== "clarify") {
    await page.getByRole("button", { name: "执行学习计划", exact: true }).click();
    await expect(page).toHaveURL(/learn\/.*\/modules\//);
  }
});
