import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("create, save, review, delete", async ({ page }) => {
  test.setTimeout(70000);
  const email = randomUUID() + "@example.test";
  let password = randomUUID();
  const api = "http://127.0.0.1:8100/api/v1/";
  const headers = { "X-SkillLens": "1" };
  let created = false;
  try {
    await page.goto("http://127.0.0.1:3200/account");
    await page.getByText("Create account").click();
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill(password);
    const registration = page.waitForResponse(
      (r) => r.url() === api + "register" && r.request().method() === "POST",
    );
    const login = page
      .waitForResponse(
        (r) => r.url() === api + "login" && r.request().method() === "POST",
        { timeout: 15000 },
      )
      .catch(() => null);
    await page.getByText("Register", { exact: true }).click();
    const registered = await registration;
    created = registered.ok();
    expect(registered.status()).toBe(200);
    expect((await login)?.status()).toBe(200);
    await page.getByText("Saved jobs", { exact: true }).click();
    await page.getByLabel("Job title").fill("Engineer");
    await page.getByLabel("Job description").fill("Required: Python, SQL");
    await page.getByRole("button", { name: "Save job" }).click();
    await page.getByText("Edit job").click();
    await expect(page.getByLabel("Job title")).toHaveValue("Engineer");
    await page.getByLabel("Job description").fill("Required: Rust");
    await page.getByText("Save version").click();
    await expect(page.getByText(/Version 2 ·/)).toBeVisible();
    await page.getByText("Edit job").click();
    await page.getByText("Previous version").click();
    await expect(page.getByLabel("Job description")).toHaveValue(
      "Required: Python, SQL",
    );
    await page.getByText("Use saved version").click();
    await expect(page.locator("textarea")).toHaveValue("Required: Python, SQL");
    await page.getByLabel(/Save review/).check();
    await page.getByLabel("Track resume versions").check();
    await page.getByLabel("Resume name").fill("Engineering");
    await page
      .locator("input[type=file]")
      .setInputFiles("../data/sample-resumes/developer.pdf");
    const progress = page.waitForResponse(
      async (r) =>
        r.url().includes("/progress/") &&
        r.ok() &&
        Boolean((await r.json()).stage),
    );
    await page.getByRole("button", { name: "Analyze resume" }).click();
    const event = await progress;
    expect(await event.json()).toEqual({
      stage: expect.stringMatching(
        /^(Starting local document reader|Extracting document text|Identifying sections|Recognizing skills|Matching evidence and calculating scores|Creating PDF report)$/,
      ),
    });
    await expect(page.locator(".ringScore")).toBeVisible({ timeout: 30000 });
    await page.getByText("Re-analyze").click();
    await page
      .locator("input[type=file]")
      .setInputFiles("../data/sample-resumes/graduate.pdf");
    await page.getByRole("button", { name: "Analyze resume" }).click();
    await expect(page.locator(".ringScore")).toBeVisible({ timeout: 30000 });
    await page.getByText("Account", { exact: true }).click();
    await expect(page.getByText("Engineering · v1").first()).toBeVisible();
    await page.getByText("Profile settings").click();
    await page.getByLabel("Display name").fill("Test reviewer");
    await page.getByText("Save profile").click();
    await expect(page.getByText(/Test reviewer/)).toBeVisible();
    await page.getByText("Rename review").first().click();
    await page.getByLabel("Review title").first().fill("Shortlist");
    await page.getByText("Save title").first().click();
    await expect(
      page.getByRole("heading", { name: /Shortlist/ }),
    ).toBeVisible();
    await page.getByLabel("Search reviews").fill("shortlist");
    await page.getByRole("button", { name: "Search" }).click();
    await expect(page.getByText("Compare", { exact: true })).toHaveCount(1);
    await page.getByText("Reset", { exact: true }).click();
    await expect(page.getByText("Compare", { exact: true })).toHaveCount(2);
    await page.getByText("Compare", { exact: true }).first().click();
    await page.getByText("Compare", { exact: true }).first().click();
    await expect(page.getByText(/Comparison ·/)).toBeVisible();
    await page.getByText("Saved findings").first().click();
    await expect(
      page.locator("details[open]").getByText(/Readability/),
    ).toBeVisible();
    await page.getByText("Reuse job description").first().click();
    await expect(page.locator("textarea")).toHaveValue("Required: Python, SQL");
    await page.getByText("Account", { exact: true }).click();
    await page.getByText("Saved jobs", { exact: true }).click();
    page.once("dialog", (dialog) => dialog.accept());
    await page.getByText("Delete job").click();
    await expect(page.getByText("Edit job")).toHaveCount(0);
    await page.getByRole("link", { name: /Account/ }).click();
    await page.getByText("Change password", { exact: true }).click();
    await page.getByLabel("Current password").fill(password);
    const replacement = randomUUID();
    await page.getByLabel(/New password/).fill(replacement);
    const changed = page.waitForResponse(
      (r) => r.url() === api + "password" && r.request().method() === "POST",
    );
    await page.getByText("Change password and sign out").click();
    expect((await changed).ok()).toBeTruthy();
    password = replacement;
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(password);
    await page.getByRole("button", { name: "Sign in" }).click();
    page.on("dialog", (dialog) => dialog.accept());
    await page.getByText("Privacy and data").click();
    await page.getByText("Clear history", { exact: true }).click();
    await expect(page.getByText(/No reviews yet/)).toBeVisible();
    await page.getByText("Privacy and data").click();
    await page.getByText("Delete account", { exact: true }).click();
    await expect(page.getByLabel("Email")).toBeVisible();
    created = false;
  } finally {
    if (created) {
      const auth = await page.request.post(api + "login", {
        headers,
        data: { email, password },
      });
      expect(auth.ok()).toBeTruthy();
      expect(
        (await page.request.delete(api + "me", { headers })).ok(),
      ).toBeTruthy();
    }
  }
});
