
"""
Table-aware Document Extractor (L1).

Extracts paragraphs and formats tabular bye-law rules as
Markdown tables so row-to-header context is preserved.
"""

import pdfplumber
from typing import List, Dict, Any


def extract_pdf_content(pdf_path: str, doc_name: str) -> List[Dict[str, Any]]:

    chunks = []

    with pdfplumber.open(pdf_path) as pdf:

        for page_idx, page in enumerate(pdf.pages):

            page_num = page_idx + 1

            # 1. Extract and format structured tables
            tables = page.extract_tables()

            for t_idx, table in enumerate(tables):

                if not table or len(table) < 2:
                    continue

                # Treat row 0 as header
                raw_headers = [
                    str(col).strip() if col else f"col_{i}"
                    for i, col in enumerate(table[0])
                ]

                headers = [h.replace("\n", " ") for h in raw_headers]

                md_rows = [
                    f"| {' | '.join(headers)} |",
                    f"| {' | '.join(['---'] * len(headers))} |"
                ]

                for row in table[1:]:

                    clean_row = [
                        str(c).replace("\n", " ").strip() if c else "-"
                        for c in row
                    ]

                    md_rows.append(f"| {' | '.join(clean_row)} |")

                table_md = "\n".join(md_rows)

                chunks.append({
                    "text": (
                        f"Document: {doc_name}\n"
                        f"Page: {page_num}\n"
                        f"Table Content:\n{table_md}"
                    ),
                    "metadata": {
                        "source": doc_name,
                        "page": page_num,
                        "content_type": "table",
                        "table_id": f"p{page_num}_t{t_idx+1}"
                    }
                })

            # 2. Extract standard narrative text
            text = page.extract_text()

            if text:

                paragraphs = [
                    p.strip()
                    for p in text.split("\n\n")
                    if len(p.strip()) > 80
                ]

                for p_idx, para in enumerate(paragraphs):

                    chunks.append({
                        "text": (
                            f"Document: {doc_name}\n"
                            f"Page: {page_num}\n"
                            f"Text:\n{para}"
                        ),
                        "metadata": {
                            "source": doc_name,
                            "page": page_num,
                            "content_type": "narrative",
                            "para_id": f"p{page_num}_para{p_idx+1}"
                        }
                    })

    return chunks
