import json
from collections import defaultdict
from pathlib import Path
import html

INPUT_FILE = "commentary_items.jsonl"   # your model output
OUTPUT_FILE = "commentary_report.html"  # HTML report


def load_items(path):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)

            # Basic sanity filter
            if not obj.get("has_comment"):
                continue

            ref = obj.get("bible_reference")
            comment = obj.get("comment_summary")
            if not ref or not comment or not comment.strip():
                continue  # skip items without a clear verse + comment

            items.append(obj)
    return items


def group_by_reference(items):
    grouped = defaultdict(list)
    for it in items:
        ref = it["bible_reference"]
        grouped[ref].append(it)
    return grouped


def build_html(grouped):
    # Sort references alphabetically for now
    sorted_refs = sorted(grouped.keys(), key=lambda s: s.lower())

    parts = []

    parts.append("<!DOCTYPE html>")
    parts.append("<html lang='en'>")
    parts.append("<head>")
    parts.append("<meta charset='utf-8'>")
    parts.append("<title>Theology Commentary Explorer</title>")
    parts.append("""
    <style>
        body {
            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            margin: 0;
            padding: 0;
            display: flex;
            height: 100vh;
        }
        .sidebar {
            width: 260px;
            border-right: 1px solid #ccc;
            padding: 10px;
            overflow-y: auto;
            background: #f5f5f5;
        }
        .content {
            flex: 1;
            padding: 16px;
            overflow-y: auto;
        }
        .verse-link {
            display: block;
            padding: 4px 6px;
            margin-bottom: 2px;
            cursor: pointer;
            border-radius: 4px;
        }
        .verse-link:hover {
            background-color: #e0e0e0;
        }
        .verse-link.active {
            background-color: #d0d0ff;
        }
        .comment-block {
            border: 1px solid #ddd;
            border-radius: 6px;
            padding: 10px;
            margin-bottom: 12px;
            background-color: #fafafa;
        }
        .comment-meta {
            font-size: 0.85em;
            color: #666;
            margin-bottom: 4px;
        }
        .comment-summary {
            font-weight: 600;
            margin-bottom: 6px;
        }
        .comment-original {
            white-space: pre-wrap;
            font-size: 0.95em;
        }
        .bible-text {
            font-style: italic;
            margin-bottom: 6px;
        }
        .header {
            font-weight: 700;
            font-size: 1.1em;
            margin-bottom: 8px;
        }
        .search-box {
            width: 100%;
            padding: 4px 6px;
            margin-bottom: 8px;
            border-radius: 4px;
            border: 1px solid #ccc;
            box-sizing: border-box;
            font-size: 0.95em;
        }
        .verse-count {
            font-size: 0.85em;
            color: #555;
        }
    </style>
    """)
    parts.append("</head>")
    parts.append("<body>")

    # Sidebar
    parts.append("<div class='sidebar'>")
    parts.append("<input class='search-box' id='searchBox' placeholder='Filter verses...'>")
    parts.append("<div class='verse-count' id='verseCount'></div>")
    parts.append("<div id='verseList'>")

    for ref in sorted_refs:
        safe_ref = html.escape(ref)
        parts.append(
            f"<div class='verse-link' data-ref='{safe_ref}'>{safe_ref}</div>"
        )

    parts.append("</div>")  # verseList
    parts.append("</div>")  # sidebar

    # Content area
    parts.append("<div class='content'>")
    parts.append("<div id='contentArea'><p>Select a verse from the left to view comments.</p></div>")
    parts.append("</div>")  # content

    # Embed grouped data as JSON for JS to use
    # We'll create a simpler structure: { ref: [ { ...fields we need... } ] }
    simplified = {}
    for ref, items in grouped.items():
        simplified[ref] = []
        # Sort by page then paragraph_id
        items_sorted = sorted(items, key=lambda x: (x.get("page", 0), x.get("paragraph_id", 0)))
        for it in items_sorted:
            simplified[ref].append({
                "page": it.get("page"),
                "paragraph_id": it.get("paragraph_id"),
                "bible_text": it.get("bible_text"),
                "comment_summary": it.get("comment_summary"),
                "original_text": it.get("original_text", "")
            })

    json_data = json.dumps(simplified, ensure_ascii=False)

    parts.append(f"""
    <script>
    const DATA = {json_data};

    const verseList = document.getElementById('verseList');
    const contentArea = document.getElementById('contentArea');
    const searchBox = document.getElementById('searchBox');
    const verseCount = document.getElementById('verseCount');

    function renderVerseCount() {{
        const visible = verseList.querySelectorAll('.verse-link:not([data-hidden="true"])').length;
        verseCount.textContent = visible + " verse(s) with commentary";
    }}

    function selectVerse(ref) {{
        const items = DATA[ref];
        if (!items) {{
            contentArea.innerHTML = "<p>No data for this verse.</p>";
            return;
        }}

        // Highlight active
        verseList.querySelectorAll('.verse-link').forEach(el => {{
            el.classList.toggle('active', el.getAttribute('data-ref') === ref);
        }});

        let html = "";
        html += "<div class='header'>" + ref + "</div>";

        items.forEach((item, idx) => {{
            html += "<div class='comment-block'>";
            html += "<div class='comment-meta'>"
                 + "Entry " + (idx + 1)
                 + (item.page ? (" | Page " + item.page) : "")
                 + (item.paragraph_id !== undefined ? (" | Paragraph ID " + item.paragraph_id) : "")
                 + "</div>";

            if (item.bible_text) {{
                html += "<div class='bible-text'>" + escapeHtml(item.bible_text) + "</div>";
            }}

            if (item.comment_summary) {{
                html += "<div class='comment-summary'>" + escapeHtml(item.comment_summary) + "</div>";
            }}

            if (item.original_text) {{
                html += "<div class='comment-original'>" + escapeHtml(item.original_text) + "</div>";
            }}

            html += "</div>";
        }});

        contentArea.innerHTML = html;
    }}

    function escapeHtml(str) {{
        return String(str)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }}

    // Click handler
    verseList.addEventListener('click', (e) => {{
        const target = e.target.closest('.verse-link');
        if (!target) return;
        const ref = target.getAttribute('data-ref');
        selectVerse(ref);
    }});

    // Simple filter
    searchBox.addEventListener('input', () => {{
        const q = searchBox.value.toLowerCase();
        verseList.querySelectorAll('.verse-link').forEach(el => {{
            const ref = el.textContent.toLowerCase();
            const hidden = !ref.includes(q);
            el.style.display = hidden ? 'none' : '';
            el.setAttribute('data-hidden', hidden ? 'true' : 'false');
        }});
        renderVerseCount();
    }});

    // Initialize count
    renderVerseCount();
    </script>
    """)

    parts.append("</body>")
    parts.append("</html>")

    return "\n".join(parts)


def main():
    input_path = Path(INPUT_FILE)
    if not input_path.exists():
        raise SystemExit(f"Input file not found: {INPUT_FILE}")

    items = load_items(INPUT_FILE)
    print(f"Loaded {len(items)} commentary items with non-empty comments.")

    grouped = group_by_reference(items)
    print(f"Found {len(grouped)} distinct Bible references.")

    html_text = build_html(grouped)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html_text)

    print(f"Report written to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
