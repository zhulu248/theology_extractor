import json
from PyPDF2 import PdfReader


def extract_paragraphs_from_pdf(pdf_path):
    # Make PyPDF2 more forgiving
    reader = PdfReader(pdf_path, strict=False)
    paragraphs = []

    for page_num, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:
            print(f"⚠️ Skipping page {page_num} due to extraction error: {e}")
            continue

        # Split into paragraphs by blank lines
        for para in text.split("\n\n"):
            para = para.strip()
            if para:
                paragraphs.append(
                    {
                        "id": len(paragraphs),      # global paragraph index
                        "page": page_num,           # PDF page number (1-based)
                        "text": para,               # the paragraph text
                    }
                )

    return paragraphs


if __name__ == "__main__":
    pdf_path = r"C:\Users\zhulu\OneDrive\Desktop\Docs\Christian\John Owen\Christologia.pdf"
    paras = extract_paragraphs_from_pdf(pdf_path)
    print(f"Extracted {len(paras)} paragraphs.")

    # Save to JSONL so another script can process them
    output_path = "paragraphs.jsonl"
    with open(output_path, "w", encoding="utf-8") as f:
        for p in paras:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"Saved paragraphs to {output_path}")
