import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("switch advice modes and reject a paid model from the local settings page", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/");
  await page.getByRole("link", { name: "AI 设置" }).click();
  const mode = page.getByRole("combobox", { name: "AI 模式" });
  await mode.selectOption("rules");
  await page.getByRole("button", { name: "应用模式" }).click();
  await expect(page.getByTestId("active-ai-mode")).toContainText("离线规则");
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/ai-settings");
  await page.reload();
  await expect(mode).toHaveValue("rules");
  await mode.selectOption("cloud");
  const key = page.getByLabel("API 密钥", { exact: true });
  await expect(key).toHaveAttribute("type", "password");
  await page.getByLabel("模型 ID", { exact: true }).fill("provider/paid-model");
  await key.fill("fixture-only-key");
  await page.getByRole("button", { name: "验证并启用云端" }).click();
  await expect(page.getByRole("status")).toContainText("请输入有效的密钥和免费模型 ID");
  await expect(page.getByRole("button", { name: "应用模式" })).toHaveCount(0);
  await expect(page.getByTestId("active-ai-mode")).toContainText("离线规则");
  await mode.selectOption("configured");
  await page.getByRole("button", { name: "应用模式" }).click();
  await expect.poll(async () => (await (await page.request.get("/api/ai-settings")).json()).mode)
    .toBe("configured");
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByRole("heading", { name: "AI settings" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
