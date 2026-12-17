"""Document parsing on the Streamlit host."""

import io
import subprocess
import zipfile
import streamlit as st
from PIL import Image, ImageOps
import docx
import re


def ocr(data):
    try:
        return (
            subprocess.run(
                ["tesseract", "stdin", "stdout", "-l", "eng"],
                input=data,
                capture_output=True,
                timeout=20,
                check=True,
            )
            .stdout.decode("utf8", "replace")
            .strip()
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(
            "OCR unavailable or timed out. Check Tesseract installation or paste the message."
        ) from exc


@st.cache_resource
def pdf_lock():
    import threading

    return threading.Lock()


def extract_text_from_pdf(file, force=False) -> str:
    import io, subprocess, hashlib

    data = file.getvalue()
    if len(data) > 20_000_000:
        raise ValueError("Upload a PDF under 20 MB.")
    key = hashlib.sha256(data).hexdigest() + str(force)
    if st.session_state.get("pdf_key") == key:
        return st.session_state.pdf_content
    try:
        import pypdfium2 as pdf
    except ImportError:
        raise ValueError(
            "PDF reader missing. Upload the updated requirements.txt and restart the app."
        )
    texts, scanned = [], []
    with pdf_lock():
        try:
            doc = pdf.PdfDocument(data)
        except Exception as exc:
            if "password" in str(exc).lower():
                raise ValueError("This PDF is locked. Upload an unlocked copy.")
            raise ValueError(
                "No readable text found. Open the PDF and export a fresh copy."
            )
        try:
            if not 1 <= len(doc) <= 15:
                raise ValueError("Use a PDF with 1–15 pages.")
            for i in range(len(doc)):
                page = doc[i]
                try:
                    tp = page.get_textpage()
                    try:
                        text = tp.get_text_bounded().strip()
                    finally:
                        tp.close()
                    if force or len(re.findall(r"[A-Za-z]{2,}", text)) < 12:
                        bitmap = page.render(scale=min(3, 2500 / max(page.get_size())))
                        buf = io.BytesIO()
                        try:
                            bitmap.to_pil().convert("L").save(buf, format="PNG")
                        finally:
                            bitmap.close()
                        try:
                            extracted = ocr(buf.getvalue())
                        except ValueError:
                            if force or not text:
                                raise
                            extracted = ""
                        if force or len(extracted) > len(text):
                            text = extracted
                            scanned.append(i + 1)
                    if len(re.findall(r"[A-Za-z]{2,}", text)) < 3:
                        raise ValueError(
                            f"No readable text found on page {i+1}. Remove blank pages or paste the offer text."
                        )
                    texts.append(text)
                finally:
                    page.close()
        finally:
            doc.close()
    content = "\n\n".join(texts)
    st.session_state.update(pdf_key=key, pdf_content=content, scanned_pages=scanned)
    return content


def read(file, force=False):
    data = file.getvalue()
    if len(data) > 20_000_000:
        raise ValueError("Upload a file under 20 MB.")
    ext = file.name.lower().split(".")[-1]
    if ext == "pdf":
        return extract_text_from_pdf(file, force)
    if ext == "docx":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > 50_000_000:
                raise ValueError("Document is too large after extraction.")
        d = docx.Document(io.BytesIO(data))
        lines = [p.text for p in d.paragraphs]
        lines.extend(
            " ".join(c.text for c in row.cells) for t in d.tables for row in t.rows
        )
        return "\n".join(lines)
    if ext in ("txt", "md"):
        return data.decode("utf-8-sig")
    with Image.open(io.BytesIO(data)) as im:
        if im.width * im.height > 20_000_000:
            raise ValueError("Please resize this image to under 20 megapixels.")
        im.thumbnail((2500, 2500))
        buf = io.BytesIO()
        ImageOps.exif_transpose(im).convert("L").save(buf, format="PNG")
        return ocr(buf.getvalue())
