"""Bounded text extraction for explicitly supported, untrusted document types."""

from __future__ import annotations

from io import BytesIO
from pathlib import PurePath
import re
import zipfile
import xml.etree.ElementTree as ET

from pypdf import PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 100_000
MAX_DOCX_EXPANDED_BYTES = 16 * 1024 * 1024


def safe_filename(filename: str | None) -> str:
    name = PurePath((filename or "document").replace("\\", "/")).name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" .")
    return (name or "document")[:180]


def extract_text(filename: str | None, content: bytes) -> tuple[str, str, str]:
    """Return sanitized name, media type, and extracted text without storing raw bytes."""
    name = safe_filename(filename)
    if not content:
        raise ValueError("The uploaded file is empty")
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Files must be 5 MB or smaller")
    suffix = PurePath(name).suffix.lower()
    if suffix == ".txt":
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Text files must use UTF-8 encoding") from exc
        media_type = "text/plain"
    elif suffix == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise ValueError("The file extension and PDF signature do not match")
        try:
            reader = PdfReader(BytesIO(content), strict=False)
            if reader.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported")
            if len(reader.pages) > 100:
                raise ValueError("PDFs are limited to 100 pages")
            pages = []
            char_count = 0
            for page in reader.pages:
                page_text = page.extract_text() or ""
                char_count += len(page_text)
                if char_count > MAX_TEXT_CHARS:
                    raise ValueError("Extracted text exceeds the 100,000 character limit")
                pages.append(page_text)
            text = "\n".join(pages)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("The PDF could not be safely read") from exc
        media_type = "application/pdf"
    elif suffix == ".docx":
        if not content.startswith(b"PK\x03\x04"):
            raise ValueError("The file extension and DOCX signature do not match")
        try:
            with zipfile.ZipFile(BytesIO(content)) as archive:
                names = archive.namelist()
                if (
                    len(names) > 200
                    or sum(item.file_size for item in archive.infolist()) > MAX_DOCX_EXPANDED_BYTES
                ):
                    raise ValueError("The DOCX archive exceeds safe extraction limits")
                if any(
                    name.startswith(("/", "\\")) or ".." in PurePath(name).parts for name in names
                ):
                    raise ValueError("The DOCX archive contains an unsafe path")
                if any(name.endswith("vbaProject.bin") for name in names):
                    raise ValueError("Macro-enabled documents are not supported")
                xml = archive.read("word/document.xml")
            root = ET.fromstring(xml)
            paragraphs = []
            for paragraph in root.iter(
                "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"
            ):
                value = "".join(
                    node.text or ""
                    for node in paragraph.iter(
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
                    )
                )
                if value:
                    paragraphs.append(value)
            text = "\n".join(paragraphs)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("The DOCX file could not be safely read") from exc
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        raise ValueError("Upload a UTF-8 .txt, .pdf, or .docx file")

    text = text.replace("\x00", "").strip()
    if not text:
        raise ValueError("No readable text was found in the uploaded file")
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError("Extracted text exceeds the 100,000 character limit")
    return name, media_type, text
