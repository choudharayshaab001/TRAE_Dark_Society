from __future__ import annotations

import io
import re
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".rtf",
    ".doc",
    ".csv",
    ".json",
}

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json"}
TEXTUTIL_EXTENSIONS = {".doc", ".rtf"}


def extract_resume_text(filename: str, file_bytes: bytes) -> dict[str, str]:
    extension = Path(filename or "").suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Use PDF, DOCX, TXT, MD, RTF, DOC, CSV, or JSON.")

    if extension in TEXT_EXTENSIONS:
        text = _decode_text(file_bytes)
        return {"text": text, "note": f"Parsed text from {extension.lstrip('.').upper()} upload."}

    if extension == ".docx":
        text = _extract_docx_text(file_bytes) or _extract_with_textutil(filename, file_bytes)
        if not text:
            raise ValueError("The DOCX file could not be parsed.")
        return {"text": text, "note": "Extracted resume content from DOCX upload."}

    if extension == ".pdf":
        text = _extract_pdf_text(file_bytes)
        if not text:
            raise ValueError("The PDF file did not contain readable text. Try a text-based PDF or paste the content.")
        return {"text": text, "note": "Extracted resume content from PDF upload."}

    if extension in TEXTUTIL_EXTENSIONS:
        text = _extract_with_textutil(filename, file_bytes) or _printable_strings(file_bytes)
        if not text:
            raise ValueError(f"The {extension.lstrip('.').upper()} file could not be parsed.")
        return {"text": text, "note": f"Best-effort extraction from {extension.lstrip('.').upper()} upload."}

    fallback = _decode_text(file_bytes) or _printable_strings(file_bytes)
    if not fallback:
        raise ValueError("The uploaded file did not contain readable text.")
    return {"text": fallback, "note": "Best-effort text extraction completed."}


def _decode_text(file_bytes: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return _clean_text(file_bytes.decode(encoding))
        except UnicodeDecodeError:
            continue
    return ""


def _extract_docx_text(file_bytes: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as archive:
            xml_members = [name for name in archive.namelist() if name.startswith("word/") and name.endswith(".xml")]
            chunks = []
            for member in xml_members:
                if "theme" in member or "settings" in member:
                    continue
                xml_root = ElementTree.fromstring(archive.read(member))
                pieces = []
                for element in xml_root.iter():
                    tag = element.tag.rsplit("}", 1)[-1]
                    if tag == "t" and element.text:
                        pieces.append(element.text)
                    elif tag in {"br", "cr"}:
                        pieces.append("\n")
                    elif tag == "tab":
                        pieces.append("\t")
                    elif tag == "p":
                        pieces.append("\n")
                chunks.append("".join(pieces))
    except (KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        return ""

    return _clean_text("\n".join(chunks))


def _extract_pdf_text(file_bytes: bytes) -> str:
    text_chunks = []
    for stream in _pdf_streams(file_bytes):
        text_chunks.extend(_extract_pdf_tokens(stream))

    if not text_chunks:
        text_chunks.extend(_extract_pdf_tokens(file_bytes))

    extracted = _clean_text(" ".join(text_chunks))
    if len(extracted) >= 8:
        return extracted

    return _clean_text(_printable_strings(file_bytes))


def _pdf_streams(file_bytes: bytes) -> list[bytes]:
    streams = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", file_bytes, re.S):
        stream = match.group(1).strip(b"\r\n")
        context = file_bytes[max(0, match.start() - 160) : match.start()]
        if b"FlateDecode" in context:
            try:
                stream = zlib.decompress(stream)
            except zlib.error:
                pass
        streams.append(stream)
    return streams or [file_bytes]


def _extract_pdf_tokens(chunk: bytes) -> list[str]:
    text_values = []

    for block in re.findall(rb"BT(.*?)ET", chunk, re.S):
        text_values.extend(_extract_literal_strings(block))
        text_values.extend(_extract_hex_strings(block))

    if text_values:
        return text_values

    text_values.extend(_extract_literal_strings(chunk))
    text_values.extend(_extract_hex_strings(chunk))
    return text_values


def _extract_literal_strings(chunk: bytes) -> list[str]:
    strings = []
    for token in re.findall(rb"\((?:\\.|[^\\()])*\)", chunk):
        decoded = _decode_pdf_literal(token[1:-1])
        if decoded and len(decoded.strip()) > 1:
            strings.append(decoded)
    return strings


def _extract_hex_strings(chunk: bytes) -> list[str]:
    strings = []
    for token in re.findall(rb"<([0-9A-Fa-f]{4,})>", chunk):
        if len(token) % 2 != 0:
            continue
        try:
            raw = bytes.fromhex(token.decode("ascii"))
        except ValueError:
            continue

        decoded = ""
        for encoding in ("utf-16-be", "utf-8", "latin-1"):
            try:
                decoded = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        decoded = _clean_text(decoded)
        if decoded:
            strings.append(decoded)
    return strings


def _decode_pdf_literal(token: bytes) -> str:
    output = bytearray()
    index = 0
    escape_map = {
        ord("n"): b"\n",
        ord("r"): b"\r",
        ord("t"): b"\t",
        ord("b"): b"\b",
        ord("f"): b"\f",
        ord("("): b"(",
        ord(")"): b")",
        ord("\\"): b"\\",
    }

    while index < len(token):
        current = token[index]
        if current == 92 and index + 1 < len(token):
            index += 1
            escaped = token[index]
            if 48 <= escaped <= 55:
                octal_digits = bytes([escaped])
                for _ in range(2):
                    if index + 1 < len(token) and 48 <= token[index + 1] <= 55:
                        index += 1
                        octal_digits += bytes([token[index]])
                    else:
                        break
                output.append(int(octal_digits, 8))
            else:
                output.extend(escape_map.get(escaped, bytes([escaped])))
        else:
            output.append(current)
        index += 1

    for encoding in ("utf-8", "latin-1"):
        try:
            return _clean_text(output.decode(encoding))
        except UnicodeDecodeError:
            continue
    return ""


def _extract_with_textutil(filename: str, file_bytes: bytes) -> str:
    textutil_path = Path("/usr/bin/textutil")
    if not textutil_path.exists():
        return ""

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / (Path(filename).name or "resume")
            input_path.write_bytes(file_bytes)
            completed = subprocess.run(
                [str(textutil_path), "-convert", "txt", "-stdout", str(input_path)],
                capture_output=True,
                text=True,
                check=False,
            )
    except OSError:
        return ""

    if completed.returncode != 0:
        return ""
    return _clean_text(completed.stdout)


def _printable_strings(file_bytes: bytes) -> str:
    chunks = re.findall(rb"[ -~]{5,}", file_bytes)
    text = " ".join(chunk.decode("latin-1", "ignore") for chunk in chunks[:400])
    return _clean_text(text)


def _clean_text(text: str) -> str:
    compact = text.replace("\x00", " ")
    compact = compact.replace("\r", "\n")
    compact = re.sub(r"\n{3,}", "\n\n", compact)
    compact = re.sub(r"[ \t]{2,}", " ", compact)
    compact = re.sub(r"\s+\n", "\n", compact)
    compact = re.sub(r"\n\s+", "\n", compact)
    return compact.strip()
