"""
Process French Invoices Only
With corrected English dictionary for better Latin character recognition
"""

import os
import sys
from pathlib import Path

def main():
    # Import here to avoid module-level loading
    from invoice_ocr import InvoiceOCR
    
    print("\n" + "=" * 70)
    print("FRENCH INVOICES PROCESSING")
    print("=" * 70)
    
    image_dir = Path(r"H:\paddleocr\images\french invoices")
    json_output_dir = "ocr_structure_results_french_invoices"
    text_output_dir = "ocr_text_output_french_invoices"
    
    print(f"Source: {image_dir}")
    print(f"JSON Output: {json_output_dir}")
    print(f"Text Output: {text_output_dir}")
    print(f"Language: fr (using English dictionary for Latin alphabet)")
    print("=" * 70)
    
    # Check directory
    if not image_dir.exists():
        print(f"[ERROR] Directory not found: {image_dir}")
        return
    
    # Initialize OCR with French language
    # Note: Using English dictionary for better character recognition
    print("\nInitializing PP-Structure with French language...")
    try:
        ocr = InvoiceOCR(lang='fr', output_dir=json_output_dir)
    except Exception as e:
        print(f"[ERROR] Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Get images
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.JPG', '*.JPEG']
    image_files = []
    for ext in extensions:
        image_files.extend(list(image_dir.rglob(ext)))
    
    if not image_files:
        print(f"[ERROR] No images found in {image_dir}")
        return
    
    image_files = sorted(image_files)
    
    # Process limit
    LIMIT = 20  # Process first 20 images
    print(f"\nFound {len(image_files)} total images")
    print(f"Processing limit: {LIMIT} images")
    image_files = image_files[:LIMIT]
    
    print(f"\nProcessing {len(image_files)} images...\n")
    
    # Process images
    successful = 0
    failed = 0
    errors = []
    
    for idx, image_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}]")
        try:
            result = ocr.process_single_invoice(image_file)
            ocr.save_result(result)
            successful += 1
        except Exception as e:
            print(f"  [ERROR] FAILED: {e}")
            failed += 1
            errors.append({
                'file': image_file.name,
                'error': str(e)
            })
    
    # Summary
    print(f"\n{'=' * 70}")
    print(f"PROCESSING COMPLETE")
    print(f"{'=' * 70}")
    print(f"Successful: {successful}/{len(image_files)}")
    print(f"Failed: {failed}/{len(image_files)}")
    if errors:
        print(f"\nErrors:")
        for err in errors[:5]:
            print(f"  - {err['file']}: {err['error']}")
        if len(errors) > 5:
            print(f"  ... and {len(errors) - 5} more errors")
    print(f"JSON Results: {json_output_dir}/")
    print(f"{'=' * 70}\n")
    
    # Extract text
    if successful > 0:
        print("Extracting text from JSON results...")
        extract_text(json_output_dir, text_output_dir)
    
    print(f"\n[OK] Complete! Check {text_output_dir}/ for extracted text.\n")

def extract_text(json_dir, text_dir):
    """Extract text from JSON results"""
    import json
    from pathlib import Path
    
    json_path = Path(json_dir)
    text_path = Path(text_dir)
    text_path.mkdir(exist_ok=True)
    
    json_files = sorted(json_path.glob("*_structure.json"))
    
    if not json_files:
        print(f"[ERROR] No JSON files found in {json_path}")
        return
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            filename = data.get('filename', 'Unknown')
            structure_result = data.get('structure_result', [])
            
            # Collect all text
            all_text = []
            all_text.append(f"Source: {filename}")
            all_text.append("=" * 60)
            all_text.append("")
            
            for region_idx, region in enumerate(structure_result, 1):
                region_type = region.get('type', 'Unknown')
                all_text.append(f"[Region {region_idx} - {region_type}]")
                all_text.append("")
                
                if 'res' in region:
                    res = region['res']
                    if isinstance(res, list):
                        # Text/Header/Figure regions: list of text dicts
                        for line in res:
                            if isinstance(line, dict) and 'text' in line:
                                text = line['text']
                            elif isinstance(line, list) and len(line) > 1:
                                text = line[1][0] if isinstance(line[1], list) else str(line[1])
                            else:
                                text = str(line)
                            all_text.append(text)
                    elif isinstance(res, dict) and 'html' in res:
                        # Table regions: dict with 'html' key
                        html_content = res['html']
                        if html_content and '<' not in html_content:
                            all_text.append(html_content)
                        elif html_content and len(html_content) > 50:
                            import re
                            text_only = re.sub(r'<[^>]+>', ' ', html_content)
                            text_only = re.sub(r'\\s+', ' ', text_only).strip()
                            if text_only:
                                all_text.append(f"[Table content]: {text_only}")
                        else:
                            all_text.append("[Table detected but no text extracted]")
                
                all_text.append("")
                all_text.append("-" * 60)
                all_text.append("")
            
            # Save
            base_name = os.path.splitext(os.path.basename(json_file))[0]
            txt_path = text_path / f"{base_name}.txt"
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(all_text))
            
            print(f"  [OK] {txt_path.name}")
            
        except Exception as e:
            print(f"  [ERROR] {json_file.name}: {e}")
    
    print(f"[OK] Text extraction complete\n")

if __name__ == "__main__":
    main()
