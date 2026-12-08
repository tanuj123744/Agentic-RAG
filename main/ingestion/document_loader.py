from pathlib import Path
import pymupdf 

SUPPORTED_EXTENSIONS = {".txt", ".pdf"}

def load_text_file(file_path):
    path = Path(file_path)

    text = path.read_text(encoding="utf-8")

    return [{
        "text": text,
        "metadata": {
            "source": path.name,
            "file_type": ".txt",
            "characters": len(text)
        }
    }]


def load_pdf(file_path):
    path = Path(file_path)

    pages = []

    # "with" closes the file even if an error happens halfway through.
    with pymupdf.open(path) as document:

        for page_number, page in enumerate(document, start=1):
            text = page.get_text()

            pages.append({
                "text": text,
                "metadata": {
                    "source": path.name,
                    "file_type": ".pdf",
                    "page": page_number,
                    "characters" : len(text)
                }
            })

    return pages


def load_document(file_path):
    path = Path(file_path)

    # ".PDF" and ".pdf" should be treated the same.
    extension = path.suffix.lower()

    if extension == ".txt":
        return load_text_file(path)

    elif extension == ".pdf":
        return load_pdf(path)

    raise ValueError(
        f"Unsupported file type: '{path.suffix}'. "
        f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
    )