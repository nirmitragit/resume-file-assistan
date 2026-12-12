"""Creates the dummy resumes in sample_data/resumes/. Run once: python scripts/make_sample_data.py

The files are fictional. They are in three formats (PDF, DOCX, TXT) so the tools can be tested on each.
"""

from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent.parent / "sample_data" / "resumes"

RESUMES = {
    "resume_john_doe": {
        "name": "John Doe",
        "lines": [
            "John Doe | john.doe@example.com | +1 555 0101",
            "Summary: Backend engineer with 6 years of Python experience.",
            "Experience: Senior Engineer, Northwind Logistics (2021-2024). Built Python services with Django and FastAPI.",
            "Experience: Engineer, Contoso Retail (2018-2021). Python data pipelines on AWS (Lambda, S3).",
            "Skills: Python, Django, FastAPI, PostgreSQL, AWS, Docker",
        ],
        "format": "pdf",
    },
    "resume_priya_nair": {
        "name": "Priya Nair",
        "lines": [
            "Priya Nair | priya.nair@example.com | +91 98000 00011",
            "Summary: Java developer focused on banking systems.",
            "Experience: Developer, Fabrikam Bank (2019-2024). Spring Boot microservices and Kafka.",
            "Skills: Java, Spring Boot, Kafka, Oracle, Jenkins",
        ],
        "format": "pdf",
    },
    "resume_asha_menon": {
        "name": "Asha Menon",
        "lines": [
            "Asha Menon | asha.menon@example.com | +91 98000 00012",
            "Summary: Data scientist with 4 years of experience in forecasting and experimentation.",
            "Experience: Data Scientist, Litware Analytics (2022-2024). Python (pandas, scikit-learn) models for demand forecasting.",
            "Experience: Analyst, Tailspin Media (2020-2022). SQL reporting and Python automation.",
            "Skills: Python, pandas, scikit-learn, SQL, Tableau",
        ],
        "format": "docx",
    },
    "resume_rahul_verma": {
        "name": "Rahul Verma",
        "lines": [
            "Rahul Verma | rahul.verma@example.com | +91 98000 00013",
            "Summary: Platform engineer. Kubernetes and Go.",
            "Experience: Platform Engineer, Adatum Cloud (2020-2024). Go services on Kubernetes, Terraform for infrastructure.",
            "Scripting: some Python for internal tooling.",
            "Skills: Go, Kubernetes, Terraform, Prometheus, Python",
        ],
        "format": "docx",
    },
    "resume_meera_iyer": {
        "name": "Meera Iyer",
        "lines": [
            "Meera Iyer | meera.iyer@example.com | +91 98000 00014",
            "Summary: Machine learning engineer. Computer vision and NLP.",
            "Experience: ML Engineer, Woodgrove AI (2021-2024). Trained image classifiers in PyTorch. Python 8 years.",
            "Education: M.Sc. Computer Science, IIT Madras (2019).",
            "Skills: Python, PyTorch, OpenCV, Spark, MLflow",
        ],
        "format": "txt",
    },
    "resume_arjun_das": {
        "name": "Arjun Das",
        "lines": [
            "Arjun Das | arjun.das@example.com | +91 98000 00015",
            "Summary: Frontend developer.",
            "Experience: Frontend Developer, Proseware Labs (2021-2024). React and TypeScript dashboards.",
            "Experience: Intern, Lucerne Studio (2020). HTML, CSS and JavaScript.",
            "Skills: JavaScript, TypeScript, React, CSS, Figma",
        ],
        "format": "txt",
    },
    "resume_sara_khan": {
        "name": "Sara Khan",
        "lines": [
            "Sara Khan | sara.khan@example.com | +91 98000 00016",
            "Summary: Recent graduate, learning to code.",
            "Education: B.Tech Information Technology (2024). Coursework included an introduction to programming.",
            "Projects: Built a small expense tracker and a web scraper in Python (self-taught, 1 year).",
            "Skills: Python, HTML, Git",
        ],
        "format": "txt",
    },
}


def write_pdf(path: Path, lines: list[str]) -> None:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    y = 780
    for line in lines:
        pdf.drawString(50, y, line)
        y -= 24
    pdf.save()


def write_docx(path: Path, lines: list[str]) -> None:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    doc.save(str(path))


def write_txt(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    writers = {"pdf": write_pdf, "docx": write_docx, "txt": write_txt}
    for stem, info in RESUMES.items():
        path = OUT / f"{stem}.{info['format']}"
        writers[info["format"]](path, info["lines"])
        print("wrote", path.name)


if __name__ == "__main__":
    main()
