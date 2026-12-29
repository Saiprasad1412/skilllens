import { expect, test, type APIResponse } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";

test.use({
  viewport: { width: 360, height: 800 },
  isMobile: true,
  hasTouch: true,
});

test("mobile signed-in navigation and pagination", async ({ page }) => {
  test.setTimeout(240000);
  const api = "http://127.0.0.1:8100/api/v1/";
  const headers = { "X-SkillLens": "1" };
  const data = {
    email: randomUUID() + "@example.test",
    password: randomUUID(),
  };
  const request = page.request;
  // Respect the local rolling write limit, including during cleanup.
  async function write(send: () => Promise<APIResponse>) {
    let response = await send();
    if (response.status() === 429) {
      await new Promise((resolve) => setTimeout(resolve, 61000));
      response = await send();
    }
    await expect(response).toBeOK();
  }
  async function fits() {
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth - innerWidth,
      ),
    ).toBeLessThanOrEqual(0);
  }
  await write(() => request.post(api + "register", { headers, data }));
  try {
    await write(() => request.post(api + "login", { headers, data }));
    const resume = await readFile("../data/sample-resumes/graduate.docx");
    for (let i = 0; i < 11; i++) {
      await write(() =>
        request.post(api + "analyze/docx", {
          headers: {
            "X-SkillLens": "save",
            "X-Job-Bytes": "0",
            "X-Progress-ID": randomUUID(),
          },
          data: resume,
        }),
      );
    }
    for (let i = 1; i <= 31; i++) {
      await write(() =>
        request.post(api + "jobs", {
          headers,
          data: {
            title: "Engineer " + i,
            job: "Required: Python and SQL",
          },
        }),
      );
    }
    await page.goto("http://127.0.0.1:3200");
    await page.getByRole("link", { name: "Account" }).tap();
    await page.getByRole("link", { name: "Saved jobs" }).tap();
    const jobs = page.getByRole("heading", { name: /^Engineer / });
    await expect(jobs).toHaveCount(30);
    const olderJobs = page.getByRole("button", { name: "Older jobs" });
    await olderJobs.tap();
    await expect(jobs).toHaveText(
      Array.from({ length: 31 }, (_, i) => "Engineer " + (31 - i)),
    );
    await expect(olderJobs).toHaveCount(0);
    await fits();
    await page.getByRole("link", { name: /Account/ }).tap();
    const reviews = page.getByRole("heading", { name: /^#/ });
    await expect(reviews).toHaveCount(10);
    const older = page.getByRole("button", { name: "Older reviews" });
    await older.tap();
    await expect(reviews).toHaveCount(11);
    expect(new Set(await reviews.allTextContents()).size).toBe(11);
    await expect(older).toHaveCount(0);
    await fits();
  } finally {
    await write(() => request.delete(api + "me", { headers }));
  }
});
