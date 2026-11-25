import { expect, test } from "../../apps/web/node_modules/@playwright/test";
import bank from "../../datasets/public-course-bank.json";

test("identity stays on home and report explanations immediately follow the score", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await expect(page.getByRole("button", { name: "学生 B", exact: true })).toHaveCount(0);
  await page.goto("/learn/preprocessing/modules/token-vocabulary");
  await page.getByRole("button", { name: "开始模块检测（3 题）", exact: true }).click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const id = page.url().split("/").pop()!;
  let question = (await (await page.request.get("/api/sessions/" + id)).json()).question;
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
  const review = page.getByRole("region", { name: "逐题解析", exact: true });
  await expect(review).toBeVisible();
  expect(await review.evaluate((el) => el.previousElementSibling?.getAttribute("data-testid"))).toBe("report-summary");
  await expect(page.getByTestId("question-review").first()).toHaveAttribute("open", "");
  await expect(page.getByTestId("rule-alternatives")).not.toHaveAttribute("open", "");
  await page.screenshot({ path: "../../.cache/focused-report-mobile.png", fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("link", { name: "首页", exact: true }).click();
  await expect(page.getByRole("button", { name: "学生 B", exact: true })).toBeVisible();
});
