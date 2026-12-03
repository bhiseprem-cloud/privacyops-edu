from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, StreamObject

from app.document_ingest import extract_text


def make_docx(text: str) -> bytes:
    stream = BytesIO()
    xml = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body><w:p><w:r><w:t>" + text + "</w:t></w:r></w:p></w:body></w:document>"
    )
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", xml)
    return stream.getvalue()


def make_pdf(text: str) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    font = writer._add_object(
        DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    content = StreamObject()
    content.set_data(b"BT /F1 12 Tf 20 100 Td (Purpose: synthetic records.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(content)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_txt_is_utf8_and_filename_is_sanitized():
    name, media, text = extract_text("../../My policy.txt", b"Purpose: synthetic records.")
    assert name == "My policy.txt"
    assert media == "text/plain"
    assert text == "Purpose: synthetic records."


def test_docx_extracts_text_without_extracting_archive_paths():
    name, media, text = extract_text("notice.docx", make_docx("Synthetic policy text"))
    assert name == "notice.docx"
    assert media.endswith("wordprocessingml.document")
    assert text == "Synthetic policy text"


def test_pdf_extracts_text_from_bounded_pdf():
    name, media, text = extract_text("notice.pdf", make_pdf("Purpose: synthetic records."))
    assert name == "notice.pdf"
    assert media == "application/pdf"
    assert text == "Purpose: synthetic records."


@pytest.mark.parametrize(
    ("filename", "content", "message"),
    [
        ("wrong.pdf", b"not a PDF", "signature"),
        ("script.exe", b"MZ", "Upload a UTF-8"),
        ("policy.txt", b"\xff", "UTF-8"),
        ("policy.docx", b"PK\x03\x04broken", "safely read"),
    ],
)
def test_unsupported_or_malformed_files_are_rejected(filename, content, message):
    with pytest.raises(ValueError, match=message):
        extract_text(filename, content)


def test_file_and_text_size_limits_are_enforced():
    with pytest.raises(ValueError, match="5 MB"):
        extract_text("large.txt", b"x" * (5 * 1024 * 1024 + 1))
