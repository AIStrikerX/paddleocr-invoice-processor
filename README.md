# PaddleOCR Setup Guide

## ✅ Installation Complete!

### Installed Components
- **PaddlePaddle**: 3.3.0 (CPU version)
- **PaddleOCR**: 3.4.0 with all dependencies
- **Python**: 3.13.3
- **System**: Windows with NVIDIA RTX 4060 Ti (16GB VRAM)

### Installed Features
✓ **PP-OCRv5** - Universal Scene Text Recognition  
✓ **PP-StructureV3** - Complex Document Parsing  
✓ **PP-ChatOCRv4** - Intelligent Information Extraction  
✓ **PaddleOCR-VL** - Document Parsing via VLM  
✓ **Document Parser** - Extract tables, formulas, stamps, images  
✓ **Information Extraction** - Extract key information from documents  
✓ **Document Translation** - Multilingual translation support  

---

## 📁 Project Structure

```
H:\paddleocr\
├── invoice_ocr.py          # Invoice OCR processor (multilingual) - V2 WORKING!
├── test_basic_ocr.py       # Basic OCR test script
├── view_results.py         # View OCR results summary
├── extract_text.py         # Extract plain text from JSON results
├── stats.py                # Show statistics about processed files
├── ocr_results/            # Output directory (auto-created)
├── ocr_structure_results/  # JSON output from invoice_ocr.py
├── ocr_text_output/        # Plain text output from extract_text.py
└── README.md               # This file
```

---

## 🚀 Quick Start

### 1. Test Basic OCR
```bash
python test_basic_ocr.py
```

This will:
- Initialize PaddleOCR
- Process a sample image
- Display extracted text with confidence scores

### 2. Process Invoice Images (PP-Structure V2)

**✅ STATUS: WORKING!**

Process invoices with structure analysis (tables, layouts, etc.):

```bash
python invoice_ocr.py
```

This will:
- Initialize PP-Structure V2 system
- Download models automatically (if needed)
- Process first 5 images (configurable)
- Save detailed JSON results to `ocr_structure_results/`
- Show processing progress and timing

**Test Results:**
- ✓ 5/5 images processed successfully
- Average: ~16s per image
- Output: ~820 MB JSON per file (includes bounding boxes, regions, tables)

### 3. View Results Summary

```bash
python view_results.py
```

Shows a quick summary of processed files:
- Processing time
- Number of regions detected
- Sample text from each region

### 4. Extract Plain Text

```bash
python extract_text.py
```

Converts large JSON files to readable text files:
- Input: `ocr_structure_results/*.json`
- Output: `ocr_text_output/*.txt`
- Extracts all recognized text

### 5. View Statistics

```bash
python stats.py
```

Shows comprehensive statistics:
- Total files processed
- Average processing time
- Text lines detected
- File sizes
- Detailed file-by-file breakdown

#### Single Invoice
```python
from invoice_ocr import InvoiceOCR

# Initialize for English invoices
ocr = InvoiceOCR(lang='en', output_dir='ocr_results')

# Process single invoice
result = ocr.process_single_invoice('path/to/invoice.jpg')

# Save result
ocr.save_result(result)

# Print extracted text
print(ocr.extract_text_only(result))
```

#### Batch Processing
```python
from invoice_ocr import InvoiceOCR

# Initialize OCR
ocr = InvoiceOCR(lang='en', output_dir='ocr_results')

# Process all invoices in a directory
results = ocr.process_batch('path/to/invoice/directory')
```

### 3. Multilingual Support

#### English Invoices
```python
ocr_en = InvoiceOCR(lang='en')
```

#### French Invoices
```python
ocr_fr = InvoiceOCR(lang='fr')
```

#### Other Languages
Supported languages: `ch`, `en`, `fr`, `german`, `korean`, `japan`, `arabic`, and many more.

---

## 📊 Features of invoice_ocr.py

### Image Preprocessing
- Grayscale conversion
- Denoising
- Adaptive thresholding for better text contrast

### OCR Processing
- Text detection and recognition
- Bounding box extraction
- Confidence score calculation
- Multilingual support

### Output Formats
- **JSON**: Structured data with text, confidence, and bounding boxes
- **Plain Text**: Extracted text only
- **Batch Results**: Combined results for multiple invoices

### Example Output Structure
```json
{
  "filename": "invoice_001.jpg",
  "timestamp": "2026-02-06T00:15:00",
  "language": "en",
  "total_lines": 25,
  "lines": [
    {
      "line_number": 1,
      "text": "INVOICE",
      "confidence": 0.9876,
      "bbox": [[10, 20], [100, 20], [100, 50], [10, 50]]
    }
  ]
}
```

---

## 🎯 Next Steps for Invoice OCR Project

### Task 1: Applying OCR (12 hours)
- [x] Install PaddleOCR and dependencies
- [x] Create basic OCR test script
- [x] Create invoice OCR processor
- [ ] Test on real invoice samples
- [ ] Optimize parameters for invoice processing

### Task 1.1: Real Invoice Dataset (24 hours)
- [ ] Search for invoice datasets online
- [ ] Collect diverse invoice templates
- [ ] Organize by language (English/French)
- [ ] Test OCR accuracy on different styles

---

## 💡 Tips for Best Results

### 1. Image Quality
- Use high-resolution images (300 DPI or higher)
- Ensure good lighting and contrast
- Avoid skewed or rotated images

### 2. Preprocessing
- Enable preprocessing for low-quality images
- Disable for high-quality scanned documents

### 3. Language Selection
- Set the correct language for better accuracy
- Use `lang='en'` for English invoices (also works for Portuguese, Spanish, and other Latin-alphabet languages)
- Use `lang='ch'` for Chinese invoices
- Use `lang='fr'` for French invoices

**Note:** Your test invoices are in **Portuguese** and are being correctly recognized with `lang='en'` setting!

### 4. Batch Processing
- Process similar invoice types together
- Organize by language and template style

---

## 🔧 Advanced Configuration

### Custom OCR Parameters
```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(
    use_angle_cls=True,      # Enable text angle classification
    lang='en',               # Language
    use_gpu=False,           # CPU mode
    det_db_thresh=0.3,       # Detection threshold (lower = more sensitive)
    det_db_box_thresh=0.5,   # Box threshold
    rec_batch_num=6,         # Batch size for recognition
    use_space_char=True,     # Recognize spaces
    show_log=False           # Reduce log verbosity
)
```

### GPU Acceleration (Future)
Note: GPU support is not available for Python 3.13 yet. To use GPU:
1. Install Python 3.9-3.11
2. Install `paddlepaddle-gpu` instead of `paddlepaddle`
3. Set `use_gpu=True` in PaddleOCR initialization

---

## 📚 Resources

- [PaddleOCR GitHub](https://github.com/PaddlePaddle/PaddleOCR)
- [PaddleOCR Documentation](https://paddlepaddle.github.io/PaddleOCR/)
- [PaddleOCR Official Website](https://www.paddlepaddle.org.cn/paddleocr)
- [Supported Languages](https://github.com/PaddlePaddle/PaddleOCR/blob/main/doc/doc_en/multi_languages_en.md)

---

## 🐛 Troubleshooting

### Issue: Import Error
```bash
# Reinstall PaddleOCR
python -m pip install --upgrade "paddleocr[all]"
```

### Issue: Model Download Fails
```bash
# Set environment variable to bypass connectivity check
set PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
```

### Issue: Low Accuracy
- Check image quality
- Enable preprocessing
- Verify correct language setting
- Adjust detection thresholds

---

## 📝 License
This project uses PaddleOCR under the Apache 2.0 license.

---

**Ready to process invoices! 🚀**
