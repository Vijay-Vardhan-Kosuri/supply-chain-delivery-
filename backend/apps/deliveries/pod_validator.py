"""Proof-of-Delivery (POD) upload and outcome validation helpers."""

ALLOWED_POD_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf"}
MAX_POD_BYTES = 5 * 1024 * 1024


def validate_pod_attachment(filename: str, size_bytes: int) -> tuple[bool, str]:
    lower = (filename or "").lower()
    if not any(lower.endswith(ext) for ext in ALLOWED_POD_EXTENSIONS):
        return False, "Unsupported POD file type. Allowed: .png, .jpg, .jpeg, .pdf"
    if size_bytes > MAX_POD_BYTES:
        return False, "POD attachment exceeds 5 MB size limit."
    return True, "Valid POD attachment."
