import { test, expect } from "@playwright/test";
import { createHash, randomUUID } from "node:crypto";
import { readFile, unlink } from "node:fs/promises";

test("private development recovery", async ({ page, request }) => {
  test.skip(
    process.env.SKILLLENS_DEV_RECOVERY !== "1",
    "Requires development delivery",
  );
  const email = randomUUID() + "@example.test",
    password = randomUUID(),
    next = randomUUID();
  const api = "http://127.0.0.1:8100/api/v1/";
  const headers = { "X-SkillLens": "1" };
  const file =
    "../.local/recovery/" + createHash("sha256").update(email).digest("hex");
  const login = (password: string) =>
    request.post(api + "login", { headers, data: { email, password } });
  expect(
    (
      await request.post(api + "register", {
        headers,
        data: { email, password },
      })
    ).ok(),
  ).toBeTruthy();
  try {
    expect((await login(password)).ok()).toBeTruthy();
    await page.goto("http://127.0.0.1:3200/account");
    await page.getByText("Forgot password?").click();
    await page.waitForURL("**/forgot-password");
    await page.getByLabel("Email").fill(email);
    await page.getByText("Request code").click();
    await expect(page.getByRole("status")).toContainText("If eligible");
    const code = await readFile(file, "ascii");
    await page.getByLabel("Recovery code").fill(code);
    await page.getByLabel("New password").fill(next);
    await page.getByText("Update password").click();
    await expect(page.getByRole("status")).toContainText("All sessions ended");
    expect((await request.get(api + "me")).status()).toBe(401);
    expect((await login(next)).ok()).toBeTruthy();
  } finally {
    await unlink(file).catch(() => {});
    if (!(await request.get(api + "me")).ok() && !(await login(next)).ok())
      await login(password);
    expect((await request.delete(api + "me", { headers })).ok()).toBeTruthy();
  }
});
