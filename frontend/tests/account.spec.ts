import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("create, save, review, delete", async ({ page }) => {
  test.setTimeout(100000);
  await page.goto("http://127.0.0.1:3200/account");
  await page.getByText("Create account").click();
  await page.getByLabel("Email").fill(randomUUID() + "@example.test");
  await page.getByLabel("Password").fill(randomUUID());
  await page.getByText("Register", { exact: true }).click();
  await page.getByText("New review").click();
  await page.getByLabel(/Save review/).check();
  await page
    .locator("input[type=file]")
    .setInputFiles("../data/sample-resumes/developer.pdf");
  await page.getByRole("button", { name: "Analyze resume" }).click();
  await expect(page.locator(".ringScore")).toBeVisible({ timeout: 30000 });
  await page.getByText("Re-analyze").click();
  await page
    .locator("input[type=file]")
    .setInputFiles("../data/sample-resumes/graduate.pdf");
  await page.getByRole("button", { name: "Analyze resume" }).click();
  await expect(page.locator(".ringScore")).toBeVisible({ timeout: 30000 });
  await page.getByText("Account", { exact: true }).click();
  await page.getByText("Compare", { exact: true }).first().click();
  await page.getByText("Compare", { exact: true }).first().click();
  await expect(page.getByText(/Comparison ·/)).toBeVisible();
  await page.getByText("Saved findings").first().click();
  await expect(
    page.locator("details[open]").getByText(/Readability/),
  ).toBeVisible();
  page.on("dialog", (dialog) => dialog.accept());
  await page.getByText("Delete account").click();
  await expect(page.getByLabel("Email")).toBeVisible();
});
