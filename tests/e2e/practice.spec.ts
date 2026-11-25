import { expect, test, type Page } from "../../apps/web/node_modules/@playwright/test";
import courseBank from "../../datasets/public-course-bank.json";

async function freshRound(page: Page, topic: string, kind: string) {
  const start = () => page.request.post("/api/sessions", {
    headers: { Origin: "http://127.0.0.1:3100" }, data: { topic, kind, use_test: true, locale: "zh" },
  });
  let response = await start();
  expect(response.ok()).toBeTruthy();
  let state = await response.json();
  if (state.completed > 0) {
    while (state.question) {
      const response = await page.request.post("/api/attempts", {
        headers: { Origin: "http://127.0.0.1:3100" },
        data: { session_id: state.id, question_id: state.question.id,
          answer: kind === "mcq" ? "a" : "predicted classes and ground truth labels",
          idempotency_key: crypto.randomUUID() },
      });
      state.question = (await response.json()).next_question;
    }
    response = await start();
    state = await response.json();
  }
  await page.goto("/practice/" + state.id);
  return state.id as string;
}

test("mobile continuous practice ends in a persistent report and related questions", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  const session = await freshRound(page, "preprocessing", "mcq");
  await page.getByRole("button", { name: "查看提示", exact: true }).click();
  await expect(page.getByText("提示依据", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText("提示依据", { exact: true })).toBeVisible();
  await page.getByRole("radio", { name: "转换成类别标签", exact: true }).check();
  await page.getByRole("button", { name: "提交并继续", exact: true }).click();
  await expect(page.getByText("已完成 1/3", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "答题反馈" })).toHaveCount(0);
  await page.reload();
  await expect(page.getByText("已完成 1/3", { exact: true })).toBeVisible();
  for (let i = 0; i < 2; i++) {
    await page.getByRole("radio", { name: /它在词表中有对应条目|文本单位/ }).check();
    await page.getByRole("button", { name: i === 0 ? "提交并继续" : "完成并查看评价", exact: true }).click();
    if (i === 0) await expect(page.getByText("已完成 2/3", { exact: true })).toBeVisible();
  }
  await expect(page).toHaveURL(new RegExp("/practice/" + session + "/results$"));
  await expect(page.getByRole("heading", { name: "本次练习评价", exact: true })).toBeVisible();
  await expect(page.getByTestId("report-accuracy")).toContainText("66.7%");
  await expect(page.getByTestId("question-review")).toHaveCount(3);
  await expect(page.getByRole("button", { name: "巩固错题（1 题）", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.reload();
  await expect(page.getByTestId("report-accuracy")).toContainText("66.7%");
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Practice report", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Practice missed questions (1)", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Practice missed questions (1)", exact: true }).click();
  await expect(page).toHaveURL(/\/practice\/[^/]+$/);
  await expect(page.getByText("Completed 0/1", { exact: true })).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(2);
  await page.getByRole("radio", { name: "Split it into known subwords", exact: true }).check();
  await page.getByRole("button", { name: "Finish and view report", exact: true }).click();
  await expect(page.getByTestId("report-accuracy")).toContainText("100%");
});

test("short answer finishes even when clarification is needed", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await freshRound(page, "evaluation", "short_answer");
  await expect(page.getByRole("radio")).toHaveCount(0);
  await page.getByRole("textbox", { name: "你的答案", exact: true }).fill("?");
  await page.getByRole("button", { name: "完成并查看评价", exact: true }).click();
  await expect(page.getByRole("heading", { name: "本次练习评价", exact: true })).toBeVisible();
  await expect(page.getByTestId("question-review").first()).toHaveAttribute("open", "");
  await expect(page.getByRole("heading", { name: "评分标准", exact: true })).toBeVisible();
  await expect(page.getByText("答案需要澄清", { exact: false })).toBeVisible();
  await expect(page.getByRole("button", { name: "巩固错题（1 题）", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("a lost submission response can be retried without losing the answer", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await freshRound(page, "classification", "mcq");
  await page.getByRole("radio", { name: "两个句子是否含义相同", exact: true }).check();
  await page.route("**/api/attempts", async (route) => {
    await route.fetch();
    await route.abort("failed");
  }, { times: 1 });
  await page.getByRole("button", { name: "提交并继续", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "答案已保留" })).toBeVisible();
  await expect(page.getByRole("radio", { name: "两个句子是否含义相同", exact: true })).toBeChecked();
  await page.getByRole("button", { name: "重试提交", exact: true }).click();
  await expect(page.getByText("已完成 1/3", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText("已完成 1/3", { exact: true })).toBeVisible();
});


test("normal course entry uses real course exercises and relevant explanations", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/learn/evaluation?view=mcq");
  await page.getByRole("button", { name: "开始选择题", exact: true }).click();
  await expect(page).toHaveURL(/\/practice\/[^/]+$/);
  await expect(page.getByText("公开课程练习", { exact: true })).toBeVisible();
  await expect(page.getByText("测试题 · DEMO", { exact: true })).toHaveCount(0);
  const session = page.url().split("/").pop()!;
  const state = await (await page.request.get("/api/sessions/" + session)).json();
  let question = state.question;
  while (question) {
    // Use the fixed source key for scripted UI QA; this is not a model-performance experiment.
    const correct = courseBank.questions.find((item) => item.id === question.id)?.correct_option;
    expect(correct).toBeTruthy();
    const option = question.options.find((option: { id: string }) => option.id === correct);
    await page.getByRole("radio", { name: option.text, exact: true }).check();
    const response = page.waitForResponse((r) => r.url().endsWith("/api/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: /提交并继续|完成并查看评价/ }).click();
    question = (await (await response).json()).next_question;
    if (question) await expect(page.getByRole("heading", { name: question.prompt, exact: true })).toBeVisible();
  }
  await expect(page.getByRole("heading", { name: "本次练习评价", exact: true })).toBeVisible();
  await expect(page.getByTestId("report-accuracy")).toContainText("100%");
  const review = page.locator('[data-question-id="compute-inputs"]');
  if (!(await review.getAttribute("open") !== null)) await review.locator("summary").first().click();
  await expect(review.getByRole("heading", { name: "题目解析", exact: true })).toBeVisible();
  await expect(review.getByText(/^compute_metrics 接收模型预测与参考标签 ID/)).toBeVisible();
  await expect(page.getByRole("button", { name: "再练一组", exact: true })).toBeVisible();
  await page.screenshot({ path: "../../.cache/practice-report-desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.screenshot({ path: "../../.cache/practice-report-mobile.png", fullPage: true });
});
