"""
Consolidated Streamlit app for PaddleOCR invoice processing.

This app combines functionality previously spread across:
- invoice_ocr.py
- process_all_folders.py
- process_french_only.py
- extract_text.py
- reextract_text.py
- inspect_json.py
- view_results.py
- stats.py
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import streamlit as st
import gc

# Ensure PaddleOCR repo is available
from setup_paddleocr import setup_paddleocr_repo
if not setup_paddleocr_repo():
    st.error("❌ Failed to setup PaddleOCR repository. Please check logs.")
    st.stop()

from invoice_ocr import InvoiceOCR

# Memory optimization settings
st.set_page_config(
    page_title="PaddleOCR Invoice Processor",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

# Cache OCR engine to avoid reloading models (saves memory)
@st.cache_resource(show_spinner=False)
def get_ocr_engine(lang: str):
    """Get cached OCR engine instance"""
    return InvoiceOCR(lang=lang, use_gpu=False)

def clear_memory():
    """Force garbage collection to free memory"""
    gc.collect()

PRESET_FOLDERS = {
    "english_1000_normal": {
        "path": Path("images/english_1000_normal"),
        "lang": "en",
        "suffix": "english_1000_normal",
    },
    "french_invoices": {
        "path": Path("images/french invoices"),
        "lang": "fr",
        "suffix": "french_invoices",
    },
    "handwritten_english": {
        "path": Path("images/hand written english"),
        "lang": "en",
        "suffix": "handwritten_english",
    },
}

AMOUNT_RE = re.compile(r"(?<!\d)(?:\d{1,3}(?:[.\s,]\d{3})*|\d+)[.,]\d{2}(?!\d)")
DATE_RE = re.compile(r"\b(?:\d{1,2}[\/\-.]\d{1,2}[\/\-.]\d{2,4}|\d{4}[\/\-.]\d{1,2}[\/\-.]\d{1,2})\b")
TIME_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")

TOTAL_KEYWORDS = ("total", "montant total", "grand total", "net a payer", "net à payer", "ttc", "amount due")
SUBTOTAL_KEYWORDS = ("subtotal", "sub total", "sous-total", "sous total", "ht", "hors taxe")
TAX_KEYWORDS = ("tax", "vat", "tva", "gst", "iva")
DATE_KEYWORDS = ("date", "invoice date", "date facture", "date d'emission", "date d'émission")
DUE_DATE_KEYWORDS = ("due", "due date", "echeance", "échéance")

INVOICE_NUMBER_PATTERNS = [
    re.compile(
        r"(?:invoice|facture|factura|bill)\s*(?:number|no\.?|n[°ºo]?|num(?:ero|éro)?)?\s*[:#\-]?\s*([A-Z0-9][A-Z0-9\-\/]{3,})",
        flags=re.IGNORECASE,
    ),
    re.compile(r"\b(FACTU[0-9A-Z]+)\b", flags=re.IGNORECASE),
    re.compile(r"\b(INV[0-9A-Z\-\/]{3,})\b", flags=re.IGNORECASE),
]


def to_serializable(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: to_serializable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_serializable(v) for v in value]
    if isinstance(value, tuple):
        return [to_serializable(v) for v in value]
    if isinstance(value, (np.ndarray, np.generic)):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "__dict__"):
        return str(value)
    return value


def extract_text_from_region_line(line: Any) -> str:
    if isinstance(line, dict) and "text" in line:
        return str(line["text"])

    if isinstance(line, list) and len(line) > 1:
        text_block = line[1]
        if isinstance(text_block, list) and text_block:
            return str(text_block[0])
        return str(text_block)

    return str(line)


def extract_table_text(html_content: str) -> str:
    if not html_content:
        return ""

    if "<" not in html_content:
        return html_content.strip()

    text_only = re.sub(r"<[^>]+>", " ", html_content)
    text_only = re.sub(r"\s+", " ", text_only).strip()
    return text_only


def extract_text_lines_from_structure(structure_result: list[Any]) -> list[str]:
    lines: list[str] = []

    for region in structure_result:
        if not isinstance(region, dict):
            continue

        if "res" not in region:
            continue

        res = region["res"]
        if isinstance(res, list):
            for line in res:
                parsed = extract_text_from_region_line(line)
                if parsed:
                    lines.append(parsed)
        elif isinstance(res, dict) and "html" in res:
            parsed = extract_table_text(str(res["html"]))
            if parsed:
                lines.append(f"[Table content] {parsed}")

    return lines


def format_text_output(data: dict[str, Any]) -> str:
    filename = data.get("filename", "Unknown")
    structure_result = data.get("structure_result", [])

    output_lines: list[str] = [f"Source: {filename}", "=" * 60, ""]

    for idx, region in enumerate(structure_result, 1):
        if not isinstance(region, dict):
            continue

        region_type = region.get("type", "Unknown")
        output_lines.append(f"[Region {idx} - {region_type}]")
        output_lines.append("")

        if "res" in region:
            res = region["res"]
            if isinstance(res, list):
                for line in res:
                    parsed = extract_text_from_region_line(line)
                    if parsed:
                        output_lines.append(parsed)
            elif isinstance(res, dict) and "html" in res:
                parsed = extract_table_text(str(res["html"]))
                if parsed:
                    output_lines.append(f"[Table content]: {parsed}")
                else:
                    output_lines.append("[Table detected but no text extracted]")

        output_lines.append("")
        output_lines.append("-" * 60)
        output_lines.append("")

    return "\n".join(output_lines)


def normalize_amount(raw_amount: str) -> float | None:
    cleaned = raw_amount.strip().replace(" ", "")
    if not cleaned:
        return None

    if "," in cleaned and "." in cleaned:
        decimal_sep = "," if cleaned.rfind(",") > cleaned.rfind(".") else "."
    elif "," in cleaned:
        decimal_sep = ","
    else:
        decimal_sep = "."

    if decimal_sep == ",":
        normalized = cleaned.replace(".", "").replace(",", ".")
    else:
        normalized = cleaned.replace(",", "")

    try:
        return float(normalized)
    except ValueError:
        return None


def detect_currency(text_lines: list[str]) -> str | None:
    joined = "\n".join(text_lines).upper()
    if "€" in joined or " EUR" in joined:
        return "EUR"
    if "$" in joined or " USD" in joined:
        return "USD"
    if "£" in joined or " GBP" in joined:
        return "GBP"
    if " INR" in joined or "₹" in joined:
        return "INR"
    return None


def line_has_keywords(line: str, keywords: tuple[str, ...]) -> bool:
    lower_line = line.lower()
    return any(keyword in lower_line for keyword in keywords)


def find_dates(text_lines: list[str]) -> list[str]:
    dates: list[str] = []
    for line in text_lines:
        for match in DATE_RE.findall(line):
            dates.append(match)
    return dates


def find_first_date_by_keywords(text_lines: list[str], keywords: tuple[str, ...]) -> tuple[str | None, str]:
    for line in text_lines:
        if not line_has_keywords(line, keywords):
            continue
        match = DATE_RE.search(line)
        if match:
            return match.group(0), "keyword"
    return None, "not_found"


def find_invoice_number(text_lines: list[str]) -> tuple[str | None, str]:
    for line in text_lines:
        for pattern in INVOICE_NUMBER_PATTERNS:
            match = pattern.search(line)
            if match:
                return match.group(1).strip(), "pattern"
    return None, "not_found"


def find_amount_candidates(text_lines: list[str]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for idx, line in enumerate(text_lines):
        for match in AMOUNT_RE.findall(line):
            amount = normalize_amount(match)
            if amount is None:
                continue
            candidates.append(
                {
                    "raw": match,
                    "value": amount,
                    "line_index": idx,
                    "line_text": line,
                }
            )
    return candidates


def find_keyword_amount(
    text_lines: list[str], amount_candidates: list[dict[str, Any]], keywords: tuple[str, ...]
) -> tuple[float | None, str]:
    for candidate in reversed(amount_candidates):
        if line_has_keywords(str(candidate["line_text"]), keywords):
            return float(candidate["value"]), "keyword"
    return None, "not_found"


def find_vendor_name(text_lines: list[str]) -> tuple[str | None, str]:
    blocked = (
        "invoice",
        "facture",
        "factura",
        "total",
        "tax",
        "vat",
        "date",
        "amount",
    )

    for line in text_lines[:12]:
        lower = line.lower().strip()
        if not lower:
            continue
        if any(keyword in lower for keyword in blocked):
            continue
        alpha_count = len(re.findall(r"[A-Za-zÀ-ÿ]", line))
        if alpha_count >= 4:
            return line.strip(), "first_valid_line"
    return None, "not_found"


def build_invoice_json(result: dict[str, Any], lang: str) -> dict[str, Any]:
    text_lines = [line.strip() for line in extract_text_lines_from_structure(result.get("structure_result", [])) if line.strip()]
    detected_dates = find_dates(text_lines)
    amount_candidates = find_amount_candidates(text_lines)

    invoice_number, invoice_number_method = find_invoice_number(text_lines)
    invoice_date, invoice_date_method = find_first_date_by_keywords(text_lines, DATE_KEYWORDS)
    due_date, due_date_method = find_first_date_by_keywords(text_lines, DUE_DATE_KEYWORDS)
    vendor_name, vendor_method = find_vendor_name(text_lines)
    subtotal, subtotal_method = find_keyword_amount(text_lines, amount_candidates, SUBTOTAL_KEYWORDS)
    tax, tax_method = find_keyword_amount(text_lines, amount_candidates, TAX_KEYWORDS)
    total, total_method = find_keyword_amount(text_lines, amount_candidates, TOTAL_KEYWORDS)

    if invoice_date is None and detected_dates:
        invoice_date = detected_dates[0]
        invoice_date_method = "first_date_fallback"

    if total is None and amount_candidates:
        total = max(candidate["value"] for candidate in amount_candidates)
        total_method = "max_amount_fallback"

    currency = detect_currency(text_lines)
    detected_times = [match.group(0) for line in text_lines for match in TIME_RE.finditer(line)]
    timing = result.get("timing", {})
    processing_time_s = timing.get("all", 0) if isinstance(timing, dict) else 0

    return {
        "schema_version": "invoice_extraction_v1",
        "source_file": result.get("filename", "unknown"),
        "language": lang,
        "processing_time_s": processing_time_s if isinstance(processing_time_s, (int, float)) else None,
        "invoice": {
            "vendor_name": vendor_name,
            "invoice_number": invoice_number,
            "invoice_date": invoice_date,
            "due_date": due_date,
            "currency": currency,
            "subtotal": subtotal,
            "tax": tax,
            "total": total,
        },
        "extraction_meta": {
            "method": {
                "vendor_name": vendor_method,
                "invoice_number": invoice_number_method,
                "invoice_date": invoice_date_method,
                "due_date": due_date_method,
                "subtotal": subtotal_method,
                "tax": tax_method,
                "total": total_method,
            },
            "detected_dates": detected_dates,
            "detected_times": detected_times,
            "detected_amounts": amount_candidates,
            "text_line_count": len(text_lines),
        },
        "raw_text_lines": text_lines,
    }


def save_invoice_json_output(invoice_json: dict[str, Any], base_name: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(base_name).stem
    if stem.endswith("_structure"):
        stem = stem[: -len("_structure")]
    out_path = output_dir / f"{stem}_invoice.json"
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(invoice_json, handle, indent=2, ensure_ascii=False)
    return out_path


def save_json_result(result: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = str(result.get("filename", "unknown"))
    base_name = Path(filename).stem
    out_path = output_dir / f"{base_name}_structure.json"

    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(to_serializable(result), handle, indent=2, ensure_ascii=False)

    return out_path


def save_text_output(text: str, base_name: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(base_name).stem
    filename = f"{stem}.txt" if stem.endswith("_structure") else f"{stem}_structure.txt"
    out_path = output_dir / filename
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return out_path


def list_images(folder: Path, recursive: bool = True) -> list[Path]:
    if not folder.exists():
        return []

    files: list[Path] = []
    if recursive:
        iterator = folder.rglob("*")
    else:
        iterator = folder.glob("*")

    for path in iterator:
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            files.append(path)

    return sorted(files)


def load_json_file(json_path: Path) -> dict[str, Any]:
    with open(json_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def extract_text_from_json_directory(json_dir: Path, text_dir: Path) -> dict[str, Any]:
    text_dir.mkdir(parents=True, exist_ok=True)
    json_files = sorted(json_dir.glob("*_structure.json"))

    processed = 0
    failed = 0
    errors: list[dict[str, str]] = []
    outputs: list[str] = []

    for json_file in json_files:
        try:
            data = load_json_file(json_file)
            text = format_text_output(data)
            out_path = save_text_output(text, json_file.stem, text_dir)
            outputs.append(str(out_path))
            processed += 1
        except Exception as exc:  # noqa: BLE001
            failed += 1
            errors.append({"file": json_file.name, "error": str(exc)})

    return {
        "total_json": len(json_files),
        "processed": processed,
        "failed": failed,
        "errors": errors,
        "outputs": outputs,
    }


def extract_invoice_json_from_structure_directory(
    json_dir: Path, invoice_json_dir: Path, lang: str
) -> dict[str, Any]:
    invoice_json_dir.mkdir(parents=True, exist_ok=True)
    json_files = sorted(json_dir.glob("*_structure.json"))

    processed = 0
    failed = 0
    errors: list[dict[str, str]] = []
    outputs: list[str] = []

    for json_file in json_files:
        try:
            data = load_json_file(json_file)
            invoice_json = build_invoice_json(data, lang=lang)
            out_path = save_invoice_json_output(invoice_json, json_file.stem, invoice_json_dir)
            outputs.append(str(out_path))
            processed += 1
        except Exception as exc:  # noqa: BLE001
            failed += 1
            errors.append({"file": json_file.name, "error": str(exc)})

    return {
        "total_json": len(json_files),
        "processed": processed,
        "failed": failed,
        "errors": errors,
        "outputs": outputs,
    }


def summarize_json_result(data: dict[str, Any]) -> dict[str, Any]:
    structure_result = data.get("structure_result", [])
    timing = data.get("timing", {})
    processing_time = timing.get("all", 0) if isinstance(timing, dict) else 0

    region_summaries: list[dict[str, Any]] = []
    for idx, region in enumerate(structure_result, 1):
        if not isinstance(region, dict):
            continue

        line_count = 0
        sample_lines: list[str] = []
        res = region.get("res")

        if isinstance(res, list):
            line_count = len(res)
            sample_lines = [extract_text_from_region_line(item) for item in res[:5]]
        elif isinstance(res, dict) and "html" in res:
            sample = extract_table_text(str(res.get("html", "")))
            sample_lines = [sample[:200]] if sample else []

        region_summaries.append(
            {
                "region_index": idx,
                "type": region.get("type", "Unknown"),
                "line_count": line_count,
                "keys": list(region.keys()),
                "sample_lines": sample_lines,
                "bbox": region.get("bbox"),
            }
        )

    return {
        "filename": data.get("filename", "Unknown"),
        "processing_time": processing_time,
        "num_regions": len(structure_result),
        "region_summaries": region_summaries,
    }


def compute_stats(json_dir: Path) -> dict[str, Any]:
    json_files = sorted(json_dir.glob("*_structure.json"))
    if not json_files:
        return {}

    total_files = len(json_files)
    total_regions = 0
    total_text_lines = 0
    total_time = 0.0
    region_types: Counter[str] = Counter()
    processing_times: list[float] = []
    file_rows: list[dict[str, Any]] = []

    for json_file in json_files:
        try:
            data = load_json_file(json_file)
        except Exception:
            file_rows.append(
                {
                    "filename": json_file.name,
                    "time_s": None,
                    "regions": None,
                    "text_lines": None,
                    "size_mb": round(json_file.stat().st_size / (1024 * 1024), 2),
                    "error": "read_error",
                }
            )
            continue

        structure_result = data.get("structure_result", [])
        timing = data.get("timing", {})
        proc_time = timing.get("all", 0) if isinstance(timing, dict) else 0
        if isinstance(proc_time, (int, float)):
            processing_times.append(float(proc_time))
            total_time += float(proc_time)

        file_text_lines = 0
        total_regions += len(structure_result)
        for region in structure_result:
            if not isinstance(region, dict):
                continue
            region_type = str(region.get("type", "unknown"))
            region_types[region_type] += 1

            res = region.get("res")
            if isinstance(res, list):
                file_text_lines += len(res)
            elif isinstance(res, dict) and "html" in res and res["html"]:
                file_text_lines += 1

        total_text_lines += file_text_lines

        file_rows.append(
            {
                "filename": data.get("filename", json_file.name),
                "time_s": round(float(proc_time), 2) if isinstance(proc_time, (int, float)) else None,
                "regions": len(structure_result),
                "text_lines": file_text_lines,
                "size_mb": round(json_file.stat().st_size / (1024 * 1024), 2),
                "error": "",
            }
        )

    total_size_mb = sum(row["size_mb"] for row in file_rows if isinstance(row["size_mb"], (int, float)))
    avg_time = total_time / total_files if total_files else 0
    avg_regions = total_regions / total_files if total_files else 0
    avg_lines = total_text_lines / total_files if total_files else 0

    return {
        "total_files": total_files,
        "total_regions": total_regions,
        "total_text_lines": total_text_lines,
        "total_time": total_time,
        "avg_time": avg_time,
        "avg_regions": avg_regions,
        "avg_lines": avg_lines,
        "min_time": min(processing_times) if processing_times else 0,
        "max_time": max(processing_times) if processing_times else 0,
        "total_size_mb": total_size_mb,
        "avg_size_mb": total_size_mb / total_files if total_files else 0,
        "region_types": dict(region_types),
        "file_rows": file_rows,
    }


@st.cache_resource(show_spinner=False)
def get_ocr_engine(lang: str) -> InvoiceOCR:
    runtime_output = Path("ocr_structure_results_streamlit_runtime")
    runtime_output.mkdir(parents=True, exist_ok=True)
    return InvoiceOCR(lang=lang, output_dir=str(runtime_output))


def process_image_path(
    image_path: Path,
    lang: str,
    json_output_dir: Path,
    text_output_dir: Path,
    invoice_json_output_dir: Path,
    save_json: bool,
    save_text: bool,
    save_invoice_json: bool,
    source_name: str | None = None,
) -> dict[str, Any]:
    ocr = get_ocr_engine(lang)
    result = ocr.process_single_invoice(str(image_path))
    result["filename"] = source_name or image_path.name

    text_content = format_text_output(result)
    invoice_json = build_invoice_json(result, lang=lang)
    out_json = save_json_result(result, json_output_dir) if save_json else None
    out_text = save_text_output(text_content, image_path.stem, text_output_dir) if save_text else None
    out_invoice_json = (
        save_invoice_json_output(invoice_json, image_path.stem, invoice_json_output_dir) if save_invoice_json else None
    )

    return {
        "result": result,
        "text_content": text_content,
        "invoice_json": invoice_json,
        "json_path": str(out_json) if out_json else "",
        "text_path": str(out_text) if out_text else "",
        "invoice_json_path": str(out_invoice_json) if out_invoice_json else "",
    }


def run_batch(
    image_files: list[Path],
    lang: str,
    json_output_dir: Path,
    text_output_dir: Path,
    invoice_json_output_dir: Path,
    save_json: bool,
    save_text: bool,
    save_invoice_json: bool,
) -> dict[str, Any]:
    successful = 0
    failed = 0
    errors: list[dict[str, str]] = []
    outputs: list[dict[str, str]] = []
    total = len(image_files)

    progress = st.progress(0)
    status = st.empty()

    for idx, image_path in enumerate(image_files, 1):
        status.text(f"[{idx}/{total}] Processing {image_path.name}")
        try:
            response = process_image_path(
                image_path=image_path,
                lang=lang,
                json_output_dir=json_output_dir,
                text_output_dir=text_output_dir,
                invoice_json_output_dir=invoice_json_output_dir,
                save_json=save_json,
                save_text=save_text,
                save_invoice_json=save_invoice_json,
            )
            successful += 1
            outputs.append(
                {
                    "file": image_path.name,
                    "json": response["json_path"],
                    "text": response["text_path"],
                    "invoice_json": response["invoice_json_path"],
                }
            )
        except Exception as exc:  # noqa: BLE001
            failed += 1
            errors.append({"file": image_path.name, "error": str(exc)})
        progress.progress(idx / total)

    status.text("Batch complete")

    return {
        "total": total,
        "successful": successful,
        "failed": failed,
        "errors": errors,
        "outputs": outputs,
    }


def app_header() -> None:
    st.title("PaddleOCR Invoice Studio")
    st.caption(
        "Single-file Streamlit app that consolidates OCR processing, batch runs, text extraction, JSON inspection, and stats."
    )


def sidebar_settings() -> dict[str, Any]:
    st.sidebar.header("Settings")
    lang = st.sidebar.selectbox(
        "OCR language",
        options=["en", "fr", "ch", "german", "korean", "japan", "arabic"],
        index=0,
    )
    json_output_dir = Path(st.sidebar.text_input("JSON output directory", "ocr_structure_results"))
    text_output_dir = Path(st.sidebar.text_input("Text output directory", "ocr_text_output"))
    invoice_json_output_dir = Path(st.sidebar.text_input("Invoice JSON output directory", "ocr_invoice_output"))
    save_json = st.sidebar.checkbox("Save JSON results", value=True)
    save_text = st.sidebar.checkbox("Save extracted text files", value=True)
    save_invoice_json = st.sidebar.checkbox("Save invoice JSON extraction", value=True)

    st.sidebar.markdown("---")
    st.sidebar.write("Model backend: `invoice_ocr.InvoiceOCR` (PP-Structure V2 config)")

    return {
        "lang": lang,
        "json_output_dir": json_output_dir,
        "text_output_dir": text_output_dir,
        "invoice_json_output_dir": invoice_json_output_dir,
        "save_json": save_json,
        "save_text": save_text,
        "save_invoice_json": save_invoice_json,
    }


def tab_single_image(settings: dict[str, Any]) -> None:
    st.subheader("Single Image OCR")
    uploaded = st.file_uploader("Upload an invoice image", type=["jpg", "jpeg", "png", "bmp", "tif", "tiff"])

    if uploaded:
        st.image(uploaded, caption=uploaded.name, width="stretch")

    if st.button("Run OCR on uploaded image", width="stretch"):
        if not uploaded:
            st.warning("Upload one image first.")
            return

        suffix = Path(uploaded.name).suffix or ".jpg"
        temp_path: Path | None = None

        with st.spinner("Running PaddleOCR..."):
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                    temp_file.write(uploaded.getbuffer())
                    temp_path = Path(temp_file.name)

                response = process_image_path(
                    image_path=temp_path,
                    lang=settings["lang"],
                    json_output_dir=settings["json_output_dir"],
                    text_output_dir=settings["text_output_dir"],
                    invoice_json_output_dir=settings["invoice_json_output_dir"],
                    save_json=settings["save_json"],
                    save_text=settings["save_text"],
                    save_invoice_json=settings["save_invoice_json"],
                    source_name=uploaded.name,
                )

                result = response["result"]
                invoice_json = response["invoice_json"]
                result["filename"] = uploaded.name
                text_content = format_text_output(result)
                timing = result.get("timing", {})
                time_all = timing.get("all", 0) if isinstance(timing, dict) else 0

                col1, col2, col3 = st.columns(3)
                col1.metric("Processing Time (s)", f"{float(time_all):.2f}" if isinstance(time_all, (int, float)) else "N/A")
                col2.metric("Regions", len(result.get("structure_result", [])))
                col3.metric("Extracted Text Lines", len(extract_text_lines_from_structure(result.get("structure_result", []))))

                st.success("OCR complete.")
                if response["json_path"]:
                    st.write(f"JSON saved: `{response['json_path']}`")
                if response["text_path"]:
                    st.write(f"Text saved: `{response['text_path']}`")
                if response["invoice_json_path"]:
                    st.write(f"Invoice JSON saved: `{response['invoice_json_path']}`")

                st.text_area("Extracted Text", text_content, height=360)

                json_payload = json.dumps(to_serializable(result), indent=2, ensure_ascii=False)
                invoice_json_payload = json.dumps(invoice_json, indent=2, ensure_ascii=False)
                st.download_button(
                    label="Download JSON",
                    data=json_payload.encode("utf-8"),
                    file_name=f"{Path(uploaded.name).stem}_structure.json",
                    mime="application/json",
                )
                st.download_button(
                    label="Download Text",
                    data=text_content.encode("utf-8"),
                    file_name=f"{Path(uploaded.name).stem}_structure.txt",
                    mime="text/plain",
                )
                st.download_button(
                    label="Download Invoice JSON",
                    data=invoice_json_payload.encode("utf-8"),
                    file_name=f"{Path(uploaded.name).stem}_invoice.json",
                    mime="application/json",
                )

                with st.expander("Result JSON Preview"):
                    st.json(to_serializable(result))
                with st.expander("Invoice JSON Preview"):
                    st.json(invoice_json)

            except Exception as exc:  # noqa: BLE001
                st.error(f"OCR failed: {exc}")
            finally:
                if temp_path and temp_path.exists():
                    try:
                        os.unlink(temp_path)
                    except OSError:
                        pass


def tab_batch(settings: dict[str, Any]) -> None:
    st.subheader("Batch Folder Processing")
    folder_input = st.text_input("Folder path", value=str(Path("1_Images/1_Images")))
    recursive = st.checkbox("Search recursively", value=True)
    limit = st.number_input("Limit images (0 = all)", min_value=0, value=10, step=1)

    if st.button("Run batch on folder", width="stretch"):
        folder = Path(folder_input)
        image_files = list_images(folder, recursive=recursive)

        if limit > 0:
            image_files = image_files[: int(limit)]

        if not image_files:
            st.error(f"No image files found in `{folder}`.")
            return

        st.write(f"Found {len(image_files)} image(s).")
        with st.spinner("Processing batch..."):
            summary = run_batch(
                image_files=image_files,
                lang=settings["lang"],
                json_output_dir=settings["json_output_dir"],
                text_output_dir=settings["text_output_dir"],
                invoice_json_output_dir=settings["invoice_json_output_dir"],
                save_json=settings["save_json"],
                save_text=settings["save_text"],
                save_invoice_json=settings["save_invoice_json"],
            )

        col1, col2, col3 = st.columns(3)
        col1.metric("Total", summary["total"])
        col2.metric("Successful", summary["successful"])
        col3.metric("Failed", summary["failed"])

        if summary["outputs"]:
            st.dataframe(summary["outputs"], width="stretch")

        if summary["errors"]:
            with st.expander("Errors"):
                st.dataframe(summary["errors"], width="stretch")

    st.markdown("---")
    st.subheader("Preset Batch Profiles")
    selected_presets = st.multiselect(
        "Choose preset folders",
        options=list(PRESET_FOLDERS.keys()),
        default=[],
    )
    preset_limit = st.number_input("Preset limit per folder (0 = all)", min_value=0, value=10, step=1)

    if st.button("Run selected presets", width="stretch"):
        if not selected_presets:
            st.warning("Select at least one preset folder.")
            return

        results: list[dict[str, Any]] = []
        for preset in selected_presets:
            config = PRESET_FOLDERS[preset]
            image_files = list_images(config["path"], recursive=True)
            if preset_limit > 0:
                image_files = image_files[: int(preset_limit)]

            json_out = Path(f"ocr_structure_results_{config['suffix']}")
            text_out = Path(f"ocr_text_output_{config['suffix']}")

            if not image_files:
                results.append(
                    {
                        "preset": preset,
                        "path": str(config["path"]),
                        "lang": config["lang"],
                        "total": 0,
                        "successful": 0,
                        "failed": 0,
                        "note": "no_images",
                    }
                )
                continue

            st.write(f"Running preset `{preset}` with {len(image_files)} image(s)...")
            summary = run_batch(
                image_files=image_files,
                lang=config["lang"],
                json_output_dir=json_out,
                text_output_dir=text_out,
                invoice_json_output_dir=Path(f"ocr_invoice_output_{config['suffix']}"),
                save_json=True,
                save_text=True,
                save_invoice_json=True,
            )
            results.append(
                {
                    "preset": preset,
                    "path": str(config["path"]),
                    "lang": config["lang"],
                    "total": summary["total"],
                    "successful": summary["successful"],
                    "failed": summary["failed"],
                    "note": "",
                }
            )

        st.dataframe(results, width="stretch")


def tab_json_tools(settings: dict[str, Any]) -> None:
    st.subheader("JSON Tools")
    json_tab1, json_tab2, json_tab3 = st.tabs(["Extract Text", "Inspect/Summary", "Extract Invoice JSON"])

    with json_tab1:
        json_dir = Path(st.text_input("JSON directory", value="ocr_structure_results"))
        text_dir = Path(st.text_input("Text output directory", value="ocr_text_output"))

        if st.button("Extract text from all JSON files", width="stretch"):
            if not json_dir.exists():
                st.error(f"Directory not found: `{json_dir}`")
            else:
                report = extract_text_from_json_directory(json_dir, text_dir)
                st.success(
                    f"Done. JSON files: {report['total_json']}, processed: {report['processed']}, failed: {report['failed']}"
                )
                if report["outputs"]:
                    st.dataframe([{"text_file": p} for p in report["outputs"]], width="stretch")
                if report["errors"]:
                    with st.expander("Errors"):
                        st.dataframe(report["errors"], width="stretch")

    with json_tab2:
        inspect_dir = Path(st.text_input("Inspection directory", value="ocr_structure_results"))
        json_files = sorted(inspect_dir.glob("*_structure.json")) if inspect_dir.exists() else []

        if not json_files:
            st.info("No JSON files found in selected inspection directory.")
        else:
            selected_file = st.selectbox("Select JSON file", options=json_files, format_func=lambda x: x.name)
            try:
                data = load_json_file(selected_file)
                summary = summarize_json_result(data)

                col1, col2, col3 = st.columns(3)
                col1.metric("Source file", summary["filename"])
                col2.metric("Processing time (s)", f"{summary['processing_time']:.2f}" if isinstance(summary["processing_time"], (int, float)) else "N/A")
                col3.metric("Regions", summary["num_regions"])

                for region in summary["region_summaries"]:
                    with st.expander(f"Region {region['region_index']} ({region['type']})"):
                        st.write(f"Keys: {region['keys']}")
                        st.write(f"BBox: {region['bbox']}")
                        st.write(f"Text lines: {region['line_count']}")
                        if region["sample_lines"]:
                            st.write("Sample text:")
                            for line in region["sample_lines"]:
                                st.code(line, language="text")

                with st.expander("Raw JSON"):
                    st.json(data)

            except Exception as exc:  # noqa: BLE001
                st.error(f"Failed to inspect JSON: {exc}")

    with json_tab3:
        structure_json_dir = Path(st.text_input("Structure JSON directory", value="ocr_structure_results"))
        invoice_json_dir = Path(st.text_input("Invoice JSON output directory", value="ocr_invoice_output"))
        extraction_lang = st.selectbox(
            "Invoice extraction language hint",
            options=["en", "fr", "ch", "german", "korean", "japan", "arabic"],
            index=["en", "fr", "ch", "german", "korean", "japan", "arabic"].index(settings["lang"])
            if settings["lang"] in ["en", "fr", "ch", "german", "korean", "japan", "arabic"]
            else 0,
        )

        if st.button("Extract invoice JSON from structure JSON", width="stretch"):
            if not structure_json_dir.exists():
                st.error(f"Directory not found: `{structure_json_dir}`")
            else:
                report = extract_invoice_json_from_structure_directory(
                    json_dir=structure_json_dir,
                    invoice_json_dir=invoice_json_dir,
                    lang=extraction_lang,
                )
                st.success(
                    f"Done. JSON files: {report['total_json']}, processed: {report['processed']}, failed: {report['failed']}"
                )
                if report["outputs"]:
                    st.dataframe([{"invoice_json_file": p} for p in report["outputs"]], width="stretch")
                if report["errors"]:
                    with st.expander("Errors"):
                        st.dataframe(report["errors"], width="stretch")


def tab_stats() -> None:
    st.subheader("Statistics")
    stats_dir = Path(st.text_input("Results directory for stats", value="ocr_structure_results"))

    if st.button("Compute stats", width="stretch"):
        if not stats_dir.exists():
            st.error(f"Directory not found: `{stats_dir}`")
            return

        report = compute_stats(stats_dir)
        if not report:
            st.warning("No *_structure.json files found.")
            return

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Files", report["total_files"])
        col2.metric("Total Regions", report["total_regions"])
        col3.metric("Total Text Lines", report["total_text_lines"])
        col4.metric("Total Time (s)", f"{report['total_time']:.2f}")

        col5, col6, col7, col8 = st.columns(4)
        col5.metric("Avg Time (s)", f"{report['avg_time']:.2f}")
        col6.metric("Avg Regions/File", f"{report['avg_regions']:.2f}")
        col7.metric("Avg Lines/File", f"{report['avg_lines']:.2f}")
        col8.metric("Total Size (MB)", f"{report['total_size_mb']:.2f}")

        st.write("Region types")
        region_rows = [{"region_type": key, "count": value} for key, value in report["region_types"].items()]
        st.dataframe(sorted(region_rows, key=lambda x: x["count"], reverse=True), width="stretch")

        st.write("Per-file details")
        st.dataframe(report["file_rows"], width="stretch")


def main() -> None:
    st.set_page_config(page_title="PaddleOCR Invoice Studio", layout="wide")
    app_header()
    settings = sidebar_settings()

    tab1, tab2, tab3, tab4 = st.tabs(["Single Image", "Batch", "JSON Tools", "Stats"])
    with tab1:
        tab_single_image(settings)
    with tab2:
        tab_batch(settings)
    with tab3:
        tab_json_tools(settings)
    with tab4:
        tab_stats()


if __name__ == "__main__":
    main()
