"""Multi-format Document Extraction Service.

Provides text extraction pipelines across arbitrary business file formats:
PDF, DOCX, XLSX, CSV, TXT, JSON, XML.
"""
import io
import json
import xml.etree.ElementTree as ET
from typing import Any, Dict, Protocol
import csv

from app.modules.ai.exceptions import FileUnsupportedException


class BaseExtractor(Protocol):
    """Protocol for binary text extractors."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        ...


class TextExtractor:
    """Plaintext and generic text file parser."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        try:
            return file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return file_bytes.decode("latin-1")


class JSONExtractor:
    """Structured JSON document parser."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        try:
            data = json.loads(file_bytes.decode("utf-8"))
            return json.dumps(data, indent=2)
        except Exception as exc:
            raise FileUnsupportedException(f"Failed to parse JSON file '{filename}': {str(exc)}") from exc


class CSVExtractor:
    """Tabular CSV document parser."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        try:
            text_stream = io.StringIO(file_bytes.decode("utf-8"))
            reader = csv.reader(text_stream)
            rows = [", ".join(row) for row in reader if row]
            return "\n".join(rows)
        except Exception as exc:
            raise FileUnsupportedException(f"Failed to parse CSV file '{filename}': {str(exc)}") from exc


class PDFExtractor:
    """PDF document parser using PyPDF2 / pdfplumber fallback."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            extracted_pages = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    extracted_pages.append(f"--- Page {i + 1} ---\n{text}")
            return "\n\n".join(extracted_pages)
        except ImportError:
            raise FileUnsupportedException("PDF processing library (pypdf) is not installed.")
        except Exception as exc:
            raise FileUnsupportedException(f"Failed to extract text from PDF '{filename}': {str(exc)}") from exc


class DOCXExtractor:
    """Office Open XML Word Document parser."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        try:
            import docx
            doc = docx.Document(io.BytesIO(file_bytes))
            full_text = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n".join(full_text)
        except ImportError:
            raise FileUnsupportedException("DOCX processing library (python-docx) is not installed.")
        except Exception as exc:
            raise FileUnsupportedException(f"Failed to extract text from DOCX '{filename}': {str(exc)}") from exc


class XLSXExtractor:
    """Excel Spreadsheet parser."""

    def extract(self, file_bytes: bytes, filename: str) -> str:
        try:
            import openpyxl
            workbook = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
            output = []
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                output.append(f"=== Sheet: {sheet_name} ===")
                for row in sheet.iter_rows(values_only=True):
                    row_vals = [str(val) for val in row if val is not None]
                    if row_vals:
                        output.append(" | ".join(row_vals))
            return "\n".join(output)
        except ImportError:
            raise FileUnsupportedException("Excel processing library (openpyxl) is not installed.")
        except Exception as exc:
            raise FileUnsupportedException(f"Failed to extract text from Excel spreadsheet '{filename}': {str(exc)}") from exc


class DocumentExtractorFactory:
    """Registry routing extensions to their respective extractor engine."""

    _EXTRACTORS: Dict[str, BaseExtractor] = {
        "txt": TextExtractor(),
        "json": JSONExtractor(),
        "csv": CSVExtractor(),
        "pdf": PDFExtractor(),
        "docx": DOCXExtractor(),
        "doc": DOCXExtractor(),
        "xlsx": XLSXExtractor(),
        "xls": XLSXExtractor(),
    }

    @classmethod
    def get_extractor(cls, file_extension: str) -> BaseExtractor:
        ext = file_extension.lower().lstrip(".")
        extractor = cls._EXTRACTORS.get(ext)
        if not extractor:
            # Fallback to plain text reader
            return TextExtractor()
        return extractor