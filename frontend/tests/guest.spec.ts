import {test,expect} from "@playwright/test"
for(const [ext,width] of [["pdf",1366],["docx",390]] as const){
 test(ext+" guest flow",async({page})=>{
 test.setTimeout(120000)
 await page.setViewportSize({width,height:850})
 await page.goto("http://127.0.0.1:3200/")
 await page.locator("input[type=file]").setInputFiles("../data/sample-resumes/graduate."+ext)
 if(ext==="docx"){
 await page.getByText("Job match").click()
 await page.locator("textarea").fill("Required: Python, SQL, React\nPreferred: Docker")
 }
 await page.getByRole("button",{name:"Analyze resume"}).click()
 await expect(page.locator(".ringScore")).toBeVisible({timeout:35000})
 console.log(ext,await page.locator(".ringScore b").innerText())
 await expect(page.getByText("Python",{exact:true}).first()).toBeVisible()
 if(ext==="docx")await expect(page.getByText("React",{exact:true})).toBeVisible()
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy()
 const download=page.waitForEvent("download")
 await page.getByText("Download PDF").click()
 expect((await download).suggestedFilename()).toBe("SkillLens.pdf")
 await page.getByText("Re-analyze").click()
 await page.getByText("Remove").click()
 })
}
