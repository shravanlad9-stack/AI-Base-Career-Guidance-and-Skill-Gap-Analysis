import os
import re
import unicodedata
import logging

logger = logging.getLogger(__name__)


def validate_resume_magic_bytes(file_bytes, file_ext):
    """
    Validates file headers (magic bytes) to verify that a file is genuinely
    a PDF or DOCX file and not an executable or malicious script with a renamed extension.
    """
    if not file_bytes or len(file_bytes) < 4:
        return False

    ext = file_ext.lower().replace('.', '')
    if ext == 'pdf':
        # PDF files must start with %PDF-
        return file_bytes.startswith(b'%PDF')
    elif ext == 'docx':
        # DOCX is an OpenXML ZIP archive starting with PK\x03\x04
        return file_bytes.startswith(b'PK\x03\x04')
    return False


def clean_resume_text(text):
    """
    Cleans raw extracted resume text while preserving technical term symbols
    such as C++, C#, .NET, Node.js, React.js, Next.js, CI/CD, TCP/IP, dates, and emails.

    Handles:
    - Normalizing Unicode characters
    - Replacing carriage returns and tabs
    - Removing non-printable control characters
    - Collapsing excessive consecutive whitespace
    - Removing excessive blank lines while keeping paragraph and section separation
    """
    if not text or not isinstance(text, str):
        return ""

    # Normalize unicode characters (NFKC handles compatible formatting)
    text = unicodedata.normalize('NFKC', text)

    # Replace carriage returns and excessive tabs
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\t', ' ')

    # Remove non-printable control characters (preserve standard whitespace: \n, \t, spaces)
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', text)

    # Split lines and clean each line
    lines = text.split('\n')
    cleaned_lines = []
    prev_blank = False

    for raw_line in lines:
        # Collapse multiple horizontal spaces into single space
        line = re.sub(r'[^\S\n]+', ' ', raw_line).strip()

        if line:
            cleaned_lines.append(line)
            prev_blank = False
        else:
            # Allow at most one blank line between paragraphs to preserve structural separation
            if not prev_blank and cleaned_lines:
                cleaned_lines.append("")
                prev_blank = True

    # Strip trailing and leading blank lines
    while cleaned_lines and cleaned_lines[0] == "":
        cleaned_lines.pop(0)
    while cleaned_lines and cleaned_lines[-1] == "":
        cleaned_lines.pop()

    return "\n".join(cleaned_lines)


class ResumeParser:
    """
    Handles PDF and DOCX text extraction safely with page-by-page and element-by-element
    reading, structured table extraction, and robust exception handling.
    """

    def __init__(self, file_path=None):
        self.file_path = file_path

    def extract_text_from_pdf(self, file_path):
        """
        Extracts plain text content page-by-page from PDF file using PyPDF2 / pypdf.
        Handles encrypted, multi-page, or malformed PDFs gracefully.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF document not found: {file_path}")

        try:
            try:
                import PyPDF2 as pdf_lib
            except ImportError:
                import pypdf as pdf_lib

            extracted_chunks = []
            with open(file_path, 'rb') as f:
                reader = pdf_lib.PdfReader(f)
                
                # Check if PDF is encrypted
                if getattr(reader, 'is_encrypted', False):
                    try:
                        reader.decrypt('')
                    except Exception:
                        raise RuntimeError("Encrypted or password-protected PDF cannot be processed.")

                if len(reader.pages) == 0:
                    raise ValueError("The uploaded PDF has 0 pages.")

                for page_num, page in enumerate(reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text and page_text.strip():
                            extracted_chunks.append(page_text.strip())
                    except Exception as page_err:
                        logger.warning(f"Warning reading page {page_num + 1} of PDF: {page_err}")
                        continue

            raw_combined = "\n\n".join(extracted_chunks)
            cleaned = clean_resume_text(raw_combined)

            if not cleaned:
                raise ValueError("No readable text found in PDF. The document may be scanned or image-based.")

            return cleaned

        except Exception as e:
            logger.error(f"Error parsing PDF resume {file_path}: {e}")
            raise RuntimeError(f"Unable to process this resume: {e}")

    def extract_text_from_docx(self, file_path):
        """
        Extracts plain text content from DOCX file using python-docx.
        Extracts both regular paragraphs and table cells to capture all resume details.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"DOCX document not found: {file_path}")

        try:
            import docx
            doc = docx.Document(file_path)
            extracted_chunks = []

            # 1. Extract paragraphs
            for para in doc.paragraphs:
                p_text = para.text.strip()
                if p_text:
                    extracted_chunks.append(p_text)

            # 2. Extract structured table contents (often used in resumes for education/skills)
            for table in doc.tables:
                for row in table.rows:
                    row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_cells:
                        # Avoid duplicates if single cell was merged
                        unique_cells = []
                        for c in row_cells:
                            if not unique_cells or c != unique_cells[-1]:
                                unique_cells.append(c)
                        if unique_cells:
                            extracted_chunks.append(" | ".join(unique_cells))

            raw_combined = "\n\n".join(extracted_chunks)
            cleaned = clean_resume_text(raw_combined)

            if not cleaned:
                raise ValueError("No readable text found in DOCX file.")

            return cleaned

        except Exception as e:
            logger.error(f"Error parsing DOCX resume {file_path}: {e}")
            raise RuntimeError(f"Unable to process this resume: {e}")

    def extract_resume_text(self, file_path, file_type):
        """
        Routes text extraction based on file format extension.
        """
        if not file_path or not os.path.exists(file_path):
            raise FileNotFoundError(f"Resume document not found at: {file_path}")

        fmt = file_type.lower().replace('.', '').strip()
        if fmt == 'pdf':
            return self.extract_text_from_pdf(file_path)
        elif fmt == 'docx':
            return self.extract_text_from_docx(file_path)
        else:
            raise ValueError(f"Please upload a PDF or DOCX resume.")

    def parse(self, file_path=None, file_type=None):
        """Helper alias for extract_resume_text."""
        path = file_path or self.file_path
        ext = file_type or (path.split('.')[-1] if path else 'pdf')
        return self.extract_resume_text(path, ext)
