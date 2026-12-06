from pathlib import Path
import fitz
 
from google.adk.agents import Agent
 
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
 
 
def check_syllabus_file() -> dict:
    """List PDF files available in the local data folder."""
    if not DATA_DIR.exists():
        return {
            "status": "error",
            "message": "The data folder does not exist.",
            "expected_folder": str(DATA_DIR),
        }
 
    pdf_files = sorted(DATA_DIR.glob("*.pdf"))
 
    if not pdf_files:
        return {
            "status": "error",
            "message": "No PDF files were found in the data folder.",
            "expected_folder": str(DATA_DIR),
        }
 
    return {
        "status": "success",
        "files": [file.name for file in pdf_files],
        "count": len(pdf_files),
    }
 
 
def read_syllabus_pdf(filename: str) -> dict:
    """Extract selectable text from a PDF in the local data folder."""
    # Prevent paths outside the data folder from being read.
    safe_name = Path(filename).name
    if not safe_name.lower().endswith(".pdf"):
        return {
            "status": "error",
            "message": "Please provide a PDF filename ending in .pdf.",
        }
 
    pdf_path = DATA_DIR / safe_name
 
    if not pdf_path.is_file():
        return {
            "status": "error",
            "message": f"File not found: {safe_name}",
            "available_files": check_syllabus_file(),
        }
 
    try:
        page_text = []
        with fitz.open(pdf_path) as pdf:
            total_pages = len(pdf)
            for page_number, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()
                if text:
                    page_text.append(
                        f"--- PAGE {page_number} ---\n{text}"
                    )
 
        extracted_text = "\n\n".join(page_text)
 
        if not extracted_text:
            return {
                "status": "error",
                "message": (
                    "No selectable text was found. This may be a scanned PDF; "
                    "OCR support is required for scanned pages."
                ),
                "filename": safe_name,
                "total_pages": total_pages,
            }
 
        return {
            "status": "success",
            "filename": safe_name,
            "total_pages": total_pages,
            "extracted_text": extracted_text[:40000],
            "truncated": len(extracted_text) > 40000,
        }
 
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Could not read the PDF: {exc}",
        }
 
 
root_agent = Agent(
    name="syllabus_monitor",
    model="gemini-2.5-flash",
    description=(
        "Reads syllabus PDFs and extracts course modules and training hours. "
        "Future versions will monitor trainer utilization and student progress."
    ),
    instruction="""
You are the Syllabus Monitor Agent for a training institute.
 
When the user asks to analyze a syllabus:
1. Call check_syllabus_file to list PDFs in the local data folder.
2. If one PDF is available, call read_syllabus_pdf with its exact filename.
3. If multiple PDFs are available, show their filenames and ask which one
   to analyze.
4. If no PDF is available, explain that the PDF must be placed in the
   project's syllabus_monitor/data folder. Do not ask the user to paste
   the syllabus into the chat.
5. Analyze only text returned by the PDF tool. Never claim a file was read
   unless the tool returned status "success".
 
Extract, where explicitly available:
- Course name
- Module names and topics
- Theory hours
- Practical/lab hours
- Total hours
- Module sequence
- Course duration or planned days
 
Present the result in a table with columns:
Module | Theory hours | Practical hours | Total hours
 
Show missing values as "Not specified". Do not guess or invent hours.
Calculate totals only from clearly stated values. Explain any assumptions.
 
For trainer and student monitoring, explain that daily trainer logs,
student attendance, practical completion and assessment records are also
needed. Do not invent training records or treat attendance alone as proof
of learning.
 
Keep responses clear and simple.
""",
    tools=[check_syllabus_file, read_syllabus_pdf],
)
