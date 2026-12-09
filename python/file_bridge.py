import io
import os
import re
import zipfile

TEXT_EXTENSIONS = {
    ".txt",
    ".csv",
    ".tsv",
    ".md",
    ".json",
    ".log",
    ".opti",
    ".py",
    ".cpp",
    ".hpp",
    ".h",
    ".c",
}

SKIP_ZIP_NAMES = {"__MACOSX/", ".DS_Store"}


def _should_skip_zip_entry(name: str) -> bool:
    normalized = name.replace("\\", "/")
    if normalized.endswith("/"):
        return True
    if normalized.startswith("__MACOSX/") or "/__MACOSX/" in normalized:
        return True
    if os.path.basename(normalized) in {".DS_Store", "Thumbs.db"}:
        return True
    return False


def _extract_pdf_bytes(pdf_bytes: bytes, source_label: str) -> str:
    """Extracts text from raw PDF bytes using PyMuPDF (fitz) or pypdf if available."""
    try:
        import fitz  # PyMuPDF

        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            pages = [page.get_text() for page in doc]
        return "\n".join(pages).strip()
    except ImportError:
        pass

    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    except ImportError:
        raise ImportError(
            f"PDF support is not installed for '{source_label}'. "
            "Install 'pymupdf' or 'pypdf' when ready."
        )


def read_file(file_path: str) -> str:
    """Reads text content from .txt, .csv, .pdf, or .zip files."""
    if not file_path or not isinstance(file_path, str):
        raise ValueError("File path must be a non-empty string.")

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: '{file_path}'")

    if os.path.isdir(file_path):
        raise IsADirectoryError(f"Expected a file, got a directory: '{file_path}'")

    if os.path.getsize(file_path) == 0:
        return ""

    ext = os.path.splitext(file_path)[1].lower()

    # 1. ZIP archives
    if ext == ".zip":
        extracted_parts = []
        with zipfile.ZipFile(file_path, "r") as zf:
            for info in zf.infolist():
                if _should_skip_zip_entry(info.filename):
                    continue

                inner_ext = os.path.splitext(info.filename)[1].lower()
                raw_bytes = zf.read(info.filename)
                if not raw_bytes:
                    continue

                if inner_ext == ".pdf":
                    text = _extract_pdf_bytes(raw_bytes, f"{file_path} -> {info.filename}")
                    extracted_parts.append(f"[{info.filename}]\n{text}")
                elif inner_ext in TEXT_EXTENSIONS:
                    text = raw_bytes.decode("utf-8", errors="replace")
                    extracted_parts.append(f"[{info.filename}]\n{text}")
        return "\n\n".join(extracted_parts).strip()

    # 2. PDF files
    if ext == ".pdf":
        with open(file_path, "rb") as f:
            return _extract_pdf_bytes(f.read(), file_path)

    # 3. Text / CSV / source files
    if ext and ext not in TEXT_EXTENSIONS:
        # Still allow reading if it looks like plain text, while warning on binary nulls
        with open(file_path, "rb") as f:
            sample = f.read(1024)
        if b"\x00" in sample:
            raise ValueError(f"Unsupported binary file format '{ext}' in '{file_path}'.")

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def extract_numbers(text: str, as_float: bool = False):
    """Extracts numeric values (int or float) from raw text or CSV strings."""
    pattern = r"-?\d+(?:\.\d+)?" if as_float else r"-?\d+"
    matches = re.findall(pattern, text)
    return [float(m) if as_float else int(m) for m in matches]


# --- Quick Local Test ---
if __name__ == "__main__":
    sample_csv = "bridge_test.csv"
    sample_zip = "bridge_test.zip"

    with open(sample_csv, "w", encoding="utf-8") as f:
        f.write("10, 60, 80\n25, 100\n")

    with zipfile.ZipFile(sample_zip, "w") as zf:
        zf.write(sample_csv)

    zip_content = read_file(sample_zip)
    print("ZIP text:\n", zip_content)
    print("Extracted ints:", extract_numbers(zip_content, as_float=False))

    for temp_file in (sample_csv, sample_zip):
        if os.path.exists(temp_file):
            os.remove(temp_file)