import { test, expect } from "@playwright/test";
for (const [ext, width] of [
  ["pdf", 1366],
  ["docx", 390],
] as const) {
  test(ext + " guest flow", async ({ page }) => {
    test.setTimeout(120000);
    await page.setViewportSize({ width, height: 850 });
    await page.goto("http://127.0.0.1:3200/");
    await expect(
      page.getByRole("button", { name: "Analyze synthetic sample" }),
    ).toHaveCount(0);
    await expect(page.getByRole("button", { name: "New review" })).toHaveCount(
      0,
    );
    await expect(page.locator(".upload-privacy")).toContainText(
      "Original files are not saved",
    );
    await expect(
      page.locator(".upload-privacy").getByRole("link", { name: "Privacy" }),
    ).toHaveAttribute("href", "/privacy");
    await expect(page.locator("aside")).toHaveCount(0);
    await page
      .locator("input[type=file]")
      .setInputFiles("../data/sample-resumes/graduate." + ext);
    if (ext === "docx") {
      await page.getByText("Job match").click();
      await page
        .locator("textarea")
        .fill(
          "Required: Python, SQL, React\nPreferred: Docker\nDevelop Python APIs.",
        );
    }
    const progress = page.waitForResponse(
      async (r) =>
        r.url().includes("/api/v1/progress/") &&
        r.status() === 200 &&
        Boolean((await r.json()).stage),
    );
    await page.getByRole("button", { name: "Analyze resume" }).click();
    const tracked = await progress;
    await expect(page.locator(".ringScore")).toBeVisible({ timeout: 35000 });
    expect(
      (await (await page.request.get(tracked.url())).json()).stage,
    ).toBeNull();
    if (ext === "docx")
      await expect(page.getByRole("note")).toContainText(
        process.env.TEST_MINILM ? "Cosine" : "Semantic duty hint",
      );
    await expect(
      page.getByRole("heading", { name: "Recommended Improvements" }),
    ).toBeVisible();
    await expect(page.getByRole("heading", { name: "Next steps" })).toHaveCount(
      0,
    );
    await expect(
      page.getByRole("heading", {
        name: "Skills with work or project examples",
      }),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", {
        name: "Mentioned but no action example detected",
      }),
    ).toBeVisible();
    const cards = page.locator(".improvement-item");
    if (await cards.count()) {
      await expect(cards.first()).toContainText("What we found");
      await expect(cards.first()).toContainText("What to improve");
      const priorities = await cards
        .locator(".priority-badge")
        .allTextContents();
      const order = [
        "Critical priority",
        "Important priority",
        "Optional priority",
      ];
      expect(priorities.map((p) => order.indexOf(p))).toEqual(
        priorities.map((p) => order.indexOf(p)).sort((a, b) => a - b),
      );
    }
    console.log(ext, await page.locator(".ringScore b").innerText());
    await expect(
      page.getByText("Python", { exact: true }).first(),
    ).toBeVisible();
    if (ext === "docx")
      await expect(
        page
          .locator("span.tag")
          .filter({ hasText: /^React$/ })
          .first(),
      ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
    const download = page.waitForEvent("download");
    await page.getByText("Download PDF").click();
    expect((await download).suggestedFilename()).toBe("SkillLens.pdf");
    await page.getByText("Re-analyze").click();
    await page.getByText("Remove").click();
  });
}
test("corrupt upload and recovery", async ({ page }) => {
  test.setTimeout(90000);
  await page.goto("http://127.0.0.1:3200/");
  await page.locator("input[type=file]").setInputFiles({
    name: "bad.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("bad"),
  });
  await page.getByRole("button", { name: "Analyze resume" }).click();
  await expect(page.locator("p[role=alert]")).toContainText("File contents", {
    timeout: 25000,
  });
  await page
    .locator("input[type=file]")
    .setInputFiles("../data/sample-resumes/graduate.pdf");
  await page.getByRole("button", { name: "Analyze resume" }).click();
  await expect(page.locator(".ringScore")).toBeVisible({ timeout: 25000 });
  await expect(
    page.getByRole("heading", { name: "Recommended Improvements" }),
  ).toBeVisible();
});
