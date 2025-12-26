# run example:
#   # PowerShell (Windows)
#   cd "C:\Users\zhulu\OneDrive\Desktop\Project\theology_extractor"
#   $env:OPENAI_API_KEY="sk-proj-REPLACE_WITH_REAL_KEY"
#   python .\analyze_paragraphs.py
#
# Optional (recommended):
#   Put OPENAI_API_KEY=... in a local .env file (DO NOT commit it),
#   then install python-dotenv:  pip install python-dotenv

import json
import os
import time
from openai import OpenAI

# Optional: load OPENAI_API_KEY from a local .env file (ignored by git)
try:
    from dotenv import load_dotenv  # pip install python-dotenv
    load_dotenv()
except Exception:
    pass


# === 1. CONFIGURATION ===

api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError(
        "OPENAI_API_KEY is not set.\n"
        "Set it in PowerShell:  $env:OPENAI_API_KEY='sk-proj-...'\n"
        "or create a local .env file with: OPENAI_API_KEY=sk-proj-... (and keep it out of git)."
    )

client = OpenAI(api_key=api_key)

INPUT_FILE = "paragraphs.jsonl"
OUTPUT_FILE = "commentary_items.jsonl"

# To start, maybe just test on the first 30–50 paragraphs
MAX_PARAGRAPHS = 50

# Choose a reasonably cheap but capable model
MODEL_NAME = "gpt-4.1-mini"   # or "gpt-4.1" / "gpt-5.1-mini" etc.


# === 2. LOAD PARAGRAPHS ===

def load_paragraphs(path, limit=None):
    paragraphs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            paragraphs.append(json.loads(line))
            if limit is not None and len(paragraphs) >= limit:
                break
    return paragraphs


# === 3. CALL THE MODEL FOR ONE PARAGRAPH ===

def analyze_paragraph(para):
    """
    para: dict with keys ['id', 'page', 'text']
    Returns: dict describing whether it has a commentary and details.
    """
    system_prompt = (
        "You are a precise Reformed theology assistant. "
        "You receive one paragraph from a Christian theological book (e.g., John Owen). "
        "Your job is to decide whether this paragraph contains a specific, thoughtful, "
        "unique COMMENT about a particular Bible passage (not just quoting a verse, "
        "but actually explaining or interpreting it in a substantial way).\n\n"
        "If it DOES contain such a comment, you must extract:\n"
        "- the Bible reference (e.g., 'John 3:16', 'Hebrews 9:11–14', 'Psalm 110:1'),\n"
        "- the Bible verse text (or a concise accurate summary if the full text is too long),\n"
        "- a concise summary of the author's comment in your own words.\n\n"
        "If it does NOT contain such a comment, you must say so.\n\n"
        "Very important: Respond in STRICT JSON with these fields:\n"
        "{\n"
        '  "has_comment": true or false,\n'
        '  "bible_reference": string or null,\n'
        '  "bible_text": string or null,\n'
        '  "comment_summary": string or null,\n'
        '  "paragraph_id": integer,\n'
        '  "page": integer\n'
        "}\n"
        "Do not add any extra keys or commentary."
    )

    user_prompt = (
        "Here is one paragraph from the book:\n\n"
        f"PARAGRAPH ID: {para['id']}\n"
        f"PAGE: {para['page']}\n\n"
        f"TEXT:\n{para['text']}\n"
    )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
    )

    content = (response.choices[0].message.content or "").strip()

    # Try to parse JSON; if it fails, wrap as an error record
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        data = {
            "has_comment": False,
            "bible_reference": None,
            "bible_text": None,
            "comment_summary": None,
            "paragraph_id": para["id"],
            "page": para["page"],
            "raw_model_output": content,
        }

    return data


# === 4. MAIN DRIVER ===

def main():
    paragraphs = load_paragraphs(INPUT_FILE, limit=MAX_PARAGRAPHS)
    print(f"Loaded {len(paragraphs)} paragraphs from {INPUT_FILE}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_f:
        for idx, para in enumerate(paragraphs, start=1):
            print(
                f"Processing paragraph {para['id']} on page {para['page']} "
                f"({idx}/{len(paragraphs)})"
            )
            result = analyze_paragraph(para)

            # Attach original paragraph text for reference in the output
            result["original_text"] = para["text"]

            out_f.write(json.dumps(result, ensure_ascii=False) + "\n")
            out_f.flush()

            # Optional: be gentle with rate limits
            time.sleep(0.3)

    print(f"Saved analysis results to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
