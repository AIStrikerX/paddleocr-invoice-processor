"""
Batch Process Multiple Invoice Folders
Processes different invoice folders with appropriate language settings
"""

import os
import sys
from pathlib import Path

def process_folder(image_dir, lang, output_suffix, limit=None):
    """
    Process a folder of images with OCR
    
    Args:
        image_dir: Path to image directory
        lang: Language code ('en', 'fr', 'ch', etc.)
        output_suffix: Suffix for output directory name
        limit: Optional limit on number of images to process
    """
    image_path = Path(image_dir)
    
    # Create output directories with suffix
    json_output_dir = f"ocr_structure_results_{output_suffix}"
    text_output_dir = f"ocr_text_output_{output_suffix}"
    
    print("\n" + "=" * 70)
    print(f"PROCESSING: {image_path.name}")
    print("=" * 70)
    print(f"Source: {image_path}")
    print(f"Language: {lang}")
    print(f"JSON Output: {json_output_dir}")
    print(f"Text Output: {text_output_dir}")
    print("=" * 70)
    
    # Verify directory exists
    if not image_path.exists():
        print(f"[ERROR] Error: Directory not found: {image_path}")
        return False
    
    # Initialize OCR (import here to avoid loading at module level)
    from invoice_ocr import InvoiceOCR
    
    try:
        ocr = InvoiceOCR(lang=lang, output_dir=json_output_dir)
    except Exception as e:
        print(f"[ERROR] Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Get images
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.JPG', '*.JPEG', '*.PNG', '*.BMP']
    image_files = []
    for ext in extensions:
        image_files.extend(list(image_path.rglob(ext)))
    
    if not image_files:
        print(f"[ERROR] No images found in {image_path}")
        return False
    
    print(f"\nFound {len(image_files)} images")
    
    # Apply limit if specified
    if limit and limit > 0:
        print(f"[WARNING] Processing limited to first {limit} images")
        image_files = image_files[:limit]
    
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
            # Print detailed traceback for first few errors
            if failed <= 3:
                import traceback
                traceback.print_exc()
    
    # Summary
    print(f"\n{'=' * 70}")
    print(f"FOLDER COMPLETE: {image_path.name}")
    print(f"{'=' * 70}")
    print(f"Successful: {successful}/{len(image_files)}")
    print(f"Failed: {failed}/{len(image_files)}")
    if errors:
        print(f"\nError Summary:")
        for err in errors[:5]:  # Show first 5 errors
            print(f"  - {err['file']}: {err['error']}")
        if len(errors) > 5:
            print(f"  ... and {len(errors) - 5} more errors")
    print(f"Results: {json_output_dir}/")
    print(f"{'=' * 70}\n")
    
    # Extract text from JSON results
    print(f"Extracting text to {text_output_dir}...")
    extract_text_for_folder(json_output_dir, text_output_dir)
    
    return successful > 0

def extract_text_for_folder(json_dir, text_dir):
    """Extract text from JSON results for a specific folder"""
    import json
    from pathlib import Path
    
    json_path = Path(json_dir)
    text_path = Path(text_dir)
    text_path.mkdir(exist_ok=True)
    
    if not json_path.exists():
        print(f"[ERROR] JSON directory not found: {json_path}")
        return
    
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
                        for line in res:
                            if isinstance(line, dict) and 'text' in line:
                                text = line['text']
                            elif isinstance(line, list) and len(line) > 1:
                                text = line[1][0] if isinstance(line[1], list) else str(line[1])
                            else:
                                text = str(line)
                            all_text.append(text)
                
                all_text.append("")
                all_text.append("-" * 60)
                all_text.append("")
            
            # Save to text file
            base_name = os.path.splitext(os.path.basename(json_file))[0]
            txt_path = text_path / f"{base_name}.txt"
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(all_text))
            
            print(f"  [OK] {txt_path.name}")
            
        except Exception as e:
            print(f"  [ERROR] Error processing {json_file.name}: {e}")
    
    print(f"[OK] Text extraction complete: {text_dir}/\n")

def main():
    """Process all three folders"""
    
    print("\n" + "#" * 70)
    print("BATCH INVOICE OCR PROCESSING")
    print("#" * 70)
    print("\nProcessing 3 folders:")
    print("  1. English invoices (1000 normal)")
    print("  2. French invoices")
    print("  3. Handwritten English")
    print("#" * 70)
    
    # Configuration for each folder
    folders = [
        {
            'path': r"H:\paddleocr\images\english_1000_normal",
            'lang': 'en',
            'suffix': 'english_1000_normal',
            'limit': 10  # Process first 10 for testing
        },
        {
            'path': r"H:\paddleocr\images\french invoices",
            'lang': 'fr',
            'suffix': 'french_invoices',
            'limit': 10  # Process first 10 for testing
        },
        {
            'path': r"H:\paddleocr\images\hand written english",
            'lang': 'en',
            'suffix': 'handwritten_english',
            'limit': 10  # Process first 10 for testing
        }
    ]
    
    # Process each folder
    results = []
    for folder_config in folders:
        success = process_folder(
            folder_config['path'],
            folder_config['lang'],
            folder_config['suffix'],
            folder_config['limit']
        )
        results.append({
            'folder': folder_config['suffix'],
            'success': success
        })
    
    # Final summary
    print("\n" + "#" * 70)
    print("ALL FOLDERS PROCESSED")
    print("#" * 70)
    for result in results:
        status = "[OK] SUCCESS" if result['success'] else "[ERROR] FAILED"
        print(f"  {status}: {result['folder']}")
    print("#" * 70)
    
    print("\n📁 Output Directories Created:")
    print("  - ocr_structure_results_english_1000_normal/")
    print("  - ocr_text_output_english_1000_normal/")
    print("  - ocr_structure_results_french_invoices/")
    print("  - ocr_text_output_french_invoices/")
    print("  - ocr_structure_results_handwritten_english/")
    print("  - ocr_text_output_handwritten_english/")
    print("\n✅ Processing complete!\n")

if __name__ == "__main__":
    main()
