from pathlib import PurePath

CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}
ACCEPT = ",".join(CONTENT_TYPES)


def _detect(header):
    if header.startswith(b"%PDF-"):
        return "application/pdf"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    return None


def receipt_content_type(name, file):
    """Content type of a PDF or image receipt, or None if it is anything else.

    The extension and the file's own first bytes must agree, so renaming a
    file does not get it through.
    """
    expected = CONTENT_TYPES.get(PurePath(name).suffix.lower())
    file.seek(0)
    header = file.read(12)
    file.seek(0)
    return expected if expected and _detect(header) == expected else None
