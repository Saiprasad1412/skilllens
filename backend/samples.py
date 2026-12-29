from pathlib import Path

import pymupdf
from docx import Document

root = Path("data/sample-resumes")
examples = {
    "graduate": (
        "Projects",
        "Python, SQL, FastAPI, Postgres",
        "Built a Python API with FastAPI and Postgres to track library loans for 120 users. Designed SQL queries for the monthly circulation report.",
    ),
    "developer": (
        "Work Experience",
        "JavaScript, React.js, Node, Docker",
        "Deployed React dashboards and Node.js services in Docker. Reduced page load time by 30% through caching.",
    ),
    "ml": (
        "Internships",
        "ML, NLP, Python, PyTorch",
        "Trained a PyTorch model for text classification using NLP and Python on 500 records.",
    ),
    "analyst": (
        "Projects",
        "Excel, Tableau, SQL",
        "Analyzed sales records in SQL and Tableau to identify changes in quarterly demand.",
    ),
    "marketing": (
        "Experience",
        "SEO, Content Marketing, Google Analytics",
        "Managed SEO campaigns with Google Analytics and improved organic traffic by 12%.",
    ),
}
if __name__ == "__main__":
    for name, (heading, stack, example) in examples.items():
        lines = [
            "Sam Example",
            "sam@example.test | 202-555-0101",
            "Skills",
            stack,
            heading,
            example,
            "Education",
            "Bachelor of Science",
        ]
        word = Document()
        pdf = pymupdf.open()
        page = pdf.new_page()
        for i, line in enumerate(lines):
            word.add_paragraph(line)
            page.insert_textbox((55, 60 + 75 * i, 545, 130 + 75 * i), line, fontsize=13)
        word.save(root / (name + ".docx"))
        pdf.save(root / (name + ".pdf"))
