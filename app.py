"""
app.py
Geotechnical Lab Report Data Extractor Web App
"""

import io
import json
import os
import time
from typing import Dict, Any, List

import pandas as pd
import pypdfium2 as pdfium
import streamlit as st
from google import genai
from google.genai import types
from PIL import Image
from tenacity import retry, stop_after_attempt, wait_exponential

from test_config import TEST_TYPES

# -----------------------------------------------------------------------------
# App Setup & Theme
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Geotechnical Report Data Extractor",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize Session State
if "compiled_data" not in st.session_state:
    st.session_state.compiled_data = {t_id: [] for t_id in TEST_TYPES}
    st.session_state.compiled_data["unrecognized"] = []

if "processed_files" not in st.session_state:
    st.session_state.processed_files = set()

if "page_images" not in st.session_state:
    st.session_state.page_images = {}

# Retrieve Gemini API Key from Secrets or Environment
API_KEY = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", ""))

if not API_KEY:
    st.error(
        "⚠️ **Gemini API Key missing.** "
        "Please configure `GEMINI_API_KEY` in Streamlit App Settings -> Secrets."
    )
    st.stop()

# Initialize Gemini Client
client = genai.Client(api_key=API_KEY)


# -----------------------------------------------------------------------------
# System Prompt Builder
# -----------------------------------------------------------------------------
def build_extraction_prompt() -> str:
    """Builds a structured prompt for extracting data from a batch of pages."""
    test_type_instructions = []
    for type_id, meta in TEST_TYPES.items():
        fields_str = "\n".join(
            [f"    - '{f_key}': ({f_info['type']}) {f_info['desc']}" 
             for f_key, f_info in meta["fields"].items()]
        )
        test_type_instructions.append(
            f"Type ID '{type_id}':\n"
            f"  - Identifying title/header: \"{meta['title_keyword']}\"\n"
            f"  - Fields to extract:\n{fields_str}"
        )

    all_specs = "\n\n".join(test_type_instructions)

    prompt = f"""
You are an expert geotechnical engineering data extraction assistant.
You will receive one or more scanned report page images.
For EACH image provided in the prompt, identify the test type and extract the requested fields.

Known Test Types and Target Fields:
{all_specs}

EXTRACTION RULES:
1. Process each page image in the exact order it is provided.
2. If a page does not match any template, set "test_type" to "unrecognized".
3. Return raw numbers (float or integer) whenever possible. Strip units ('m', 'ppm', '%', 'kg/cm2').
4. Do NOT hallucinate. If a value is unreadable or not present, set its value to null.
5. Ignore charts, stress-strain plots, logos, and footer text.

Output MUST strictly adhere to this JSON format:
{{
  "pages": [
    {{
      "batch_index": 0,
      "test_type": "atterberg" | "chemical_water" | "ucs" | "unrecognized",
      "fields": {{
         "<field_key>": <value_or_null>
      }}
    }}
  ]
}}
"""
    return prompt


SYSTEM_PROMPT = build_extraction_prompt()


# -----------------------------------------------------------------------------
# PDF & Gemini Processing
# -----------------------------------------------------------------------------
def convert_pdf_page_to_image(pdf_bytes: bytes, page_index: int) -> Image.Image:
    """Renders a PDF page to a PIL Image at 200 DPI without poppler binary dependencies."""
    pdf = pdfium.PdfDocument(pdf_bytes)
    page = pdf.get_page(page_index)
    bitmap = page.render(scale=2.77)
    pil_image = bitmap.to_pil()
    return pil_image


@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=2, min=5, max=30),
    reraise=True
)
def _call_gemini_batch(content_parts: list) -> str:
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=content_parts,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0,
        ),
    )
    return response.text


def extract_data_from_batch(page_images: List[Image.Image]) -> List[Dict[str, Any]]:
    """Sends a batch of page images in a single Gemini call."""
    content_parts = [SYSTEM_PROMPT]

    for idx, img in enumerate(page_images):
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format="PNG")
        
        content_parts.append(f"\n--- [PAGE_{idx + 1}] ---")
        content_parts.append(
            types.Part.from_bytes(data=img_byte_arr.getvalue(), mime_type="image/png")
        )

    try:
        raw_text = _call_gemini_batch(content_parts)
        parsed = json.loads(raw_text)
        return parsed.get("pages", [])
    except Exception as e:
        return [{"test_type": "unrecognized", "error": str(e), "fields": {}} for _ in page_images]


# -----------------------------------------------------------------------------
# Excel Multi-Sheet Generator
# -----------------------------------------------------------------------------
def generate_excel_bytes(tables_data: Dict[str, pd.DataFrame]) -> bytes:
    """Generates an Excel workbook with one formatted sheet per test type."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for type_key, df in tables_data.items():
            if df.empty:
                continue
            sheet_title = TEST_TYPES.get(type_key, {}).get("display_name", type_key.capitalize())
            safe_sheet_title = sheet_title[:30].replace("/", "-")
            df.to_excel(writer, sheet_name=safe_sheet_title, index=False)

            ws = writer.sheets[safe_sheet_title]
            for col in ws.columns:
                max_len = max(len(str(cell.value or "")) for cell in col)
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = max(max_len + 3, 12)
    return output.getvalue()


# -----------------------------------------------------------------------------
# UI Header & Instructions
# -----------------------------------------------------------------------------
st.title("🔬 Geotechnical Lab Report Extractor")
st.markdown(
    "Upload scanned PDF lab reports to automatically categorize pages, extract test data, "
    "and export compiled tables to Excel."
)

with st.sidebar:
    st.header("⚙️ Controls")
    if st.button("🗑️ Clear All Extracted Data", use_container_width=True):
        st.session_state.compiled_data = {t_id: [] for t_id in TEST_TYPES}
        st.session_state.compiled_data["unrecognized"] = []
        st.session_state.processed_files = set()
        st.session_state.page_images = {}
        st.rerun()

    st.markdown("---")
    st.subheader("Supported Tests")
    for t_id, t_meta in TEST_TYPES.items():
        st.markdown(f"- **{t_meta['display_name']}**")

# -----------------------------------------------------------------------------
# File Upload & Batch Processing Area
# -----------------------------------------------------------------------------
uploaded_files = st.file_uploader(
    "Drag and drop PDF report files here:",
    type=["pdf"],
    accept_multiple_files=True,
    help="Upload single or multi-page scanned PDF reports.",
)

BATCH_SIZE = 4

if uploaded_files:
    files_to_process = [f for f in uploaded_files if f.name not in st.session_state.processed_files]

    if files_to_process:
        if st.button("🚀 Process Uploaded PDFs", type="primary", use_container_width=True):
            all_pages_queue = []
            for pdf_file in files_to_process:
                pdf_bytes = pdf_file.getvalue()
                pdf_doc = pdfium.PdfDocument(pdf_bytes)
                for page_idx in range(len(pdf_doc)):
                    all_pages_queue.append({
                        "filename": pdf_file.name,
                        "page_idx": page_idx,
                        "pdf_bytes": pdf_bytes
                    })

            total_pages = len(all_pages_queue)
            progress_bar = st.progress(0)
            status_text = st.empty()

            for i in range(0, total_pages, BATCH_SIZE):
                batch = all_pages_queue[i : i + BATCH_SIZE]
                batch_images = []

                for item in batch:
                    img = convert_pdf_page_to_image(item["pdf_bytes"], item["page_idx"])
                    batch_images.append(img)
                    
                    # Store image in session state for instant side-by-side inspection
                    image_key = f"{item['filename']}_p{item['page_idx'] + 1}"
                    st.session_state.page_images[image_key] = img

                status_text.markdown(
                    f"Analyzing pages {i + 1} to {min(i + BATCH_SIZE, total_pages)} of {total_pages}..."
                )

                results = extract_data_from_batch(batch_images)

                for idx, item in enumerate(batch):
                    result = results[idx] if idx < len(results) else {"test_type": "unrecognized", "fields": {}}
                    test_type = result.get("test_type", "unrecognized")

                    row = {
                        "Source File": item["filename"],
                        "Page": item["page_idx"] + 1,
                    }

                    if test_type in TEST_TYPES:
                        field_defs = TEST_TYPES[test_type]["fields"]
                        extracted_fields = result.get("fields", {}) or {}
                        for f_key, f_info in field_defs.items():
                            row[f_info["label"]] = extracted_fields.get(f_key, None)
                        st.session_state.compiled_data[test_type].append(row)
                    else:
                        row["Status"] = "Unrecognized Template"
                        row["Details"] = result.get("error", "Header did not match known test types")
                        st.session_state.compiled_data["unrecognized"].append(row)

                progress_bar.progress(min((i + BATCH_SIZE) / total_pages, 1.0))

                if i + BATCH_SIZE < total_pages:
                    time.sleep(3)

            for f in files_to_process:
                st.session_state.processed_files.add(f.name)

            status_text.success("🎉 Processing complete! Review and edit the tables below.")
            progress_bar.empty()
            st.rerun()

# -----------------------------------------------------------------------------
# Results, Selection & Side-by-Side Image Preview
# -----------------------------------------------------------------------------
st.markdown("---")
st.header("📊 Compiled Test Results")

tab_keys = list(TEST_TYPES.keys()) + ["unrecognized"]
tab_titles = [
    f"{TEST_TYPES[k]['display_name']} ({len(st.session_state.compiled_data[k])})"
    for k in TEST_TYPES
] + [f"⚠️ Unrecognized ({len(st.session_state.compiled_data['unrecognized'])})"]

tabs = st.tabs(tab_titles)
current_dfs = {}

for idx, t_key in enumerate(tab_keys):
    with tabs[idx]:
        rows = st.session_state.compiled_data[t_key]
        if not rows:
            st.info("No pages found for this test type yet.")
            current_dfs[t_key] = pd.DataFrame()
            continue

        df = pd.DataFrame(rows)

        col_table, col_preview = st.columns([3, 2], gap="medium")

        with col_table:
            st.caption("💡 Select a row to inspect its original scanned PDF page on the right.")
            event = st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                selection_mode="single-row",
                on_select="rerun",
                key=f"table_{t_key}"
            )
            current_dfs[t_key] = df

        with col_preview:
            st.markdown("#### 📄 Page Verification Preview")
            selected_rows = event.selection.rows if event else []

            if selected_rows:
                selected_idx = selected_rows[0]
                selected_row = df.iloc[selected_idx]
                src_file = selected_row.get("Source File")
                page_num = selected_row.get("Page")

                img_lookup_key = f"{src_file}_p{page_num}"
                preview_img = st.session_state.page_images.get(img_lookup_key)

                if preview_img:
                    st.info(f"**Source:** {src_file} — **Page {page_num}**")
                    st.image(
                        preview_img,
                        use_container_width=True,
                        caption=f"{src_file} (Page {page_num})"
                    )
                else:
                    st.warning("Original page image is not available in cache.")
            else:
                st.markdown(
                    """
                    <div style="border: 2px dashed #ccc; border-radius: 8px; padding: 40px; text-align: center; color: #888;">
                        👈 Click any row in the table to load the original scanned page here for verification.
                    </div>
                    """,
                    unsafe_allow_html=True
                )

# -----------------------------------------------------------------------------
# Export Section
# -----------------------------------------------------------------------------
has_data = any(not df.empty for df in current_dfs.values())

if has_data:
    st.markdown("---")
    st.subheader("💾 Export Data")
    excel_data = generate_excel_bytes(current_dfs)
    
    st.download_button(
        label="📥 Download Excel (.xlsx)",
        data=excel_data,
        file_name="geotechnical_lab_summary.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=False,
    )