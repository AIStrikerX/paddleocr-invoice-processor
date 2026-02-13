"""
Test French Invoices - Debug Mode
Process French invoices one by one to identify the list index error
"""

import os
import sys
from pathlib import Path

def test_french_invoices():
    """Test French invoices with detailed error reporting"""
    
    # Import here to avoid module-level loading
    from invoice_ocr import InvoiceOCR
    
    print("\n" + "=" * 70)
    print("FRENCH INVOICES - DEBUG MODE")
    print("=" * 70)
    
    image_dir = Path(r"H:\paddleocr\images\french invoices")
    output_dir = "ocr_structure_results_french_invoices"
    
    print(f"Source: {image_dir}")
    print(f"Output: {output_dir}")
    print("=" * 70)
    
    # Check directory
    if not image_dir.exists():
        print(f"[ERROR] Directory not found: {image_dir}")
        return
    
    # Initialize OCR with French language
    print("\nInitializing OCR with French dictionary...")
    try:
        ocr = InvoiceOCR(lang='fr', output_dir=output_dir)
    except Exception as e:
        print(f"[ERROR] Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Get images
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.JPG']
    image_files = []
    for ext in extensions:
        image_files.extend(list(image_dir.rglob(ext)))
    
    image_files = sorted(image_files)[:20]  # Process first 20 for testing
    
    print(f"\nFound {len(image_files)} images to process\n")
    
    # Process one by one
    successful = []
    failed = []
    
    for idx, image_file in enumerate(image_files, 1):
        print(f"\n{'=' * 70}")
        print(f"[{idx}/{len(image_files)}] {image_file.name}")
        print(f"{'=' * 70}")
        
        try:
            # Process
            result = ocr.process_single_invoice(image_file)
            
            # Save
            ocr.save_result(result)
            
            successful.append(image_file.name)
            print(f"[OK] SUCCESS")
            
        except Exception as e:
            failed.append({
                'file': image_file.name,
                'error': str(e)
            })
            print(f"[ERROR] FAILED: {e}")
            print("\nFull traceback:")
            import traceback
            traceback.print_exc()
            
            # Ask if continue after first 3 failures
            if len(failed) >= 3:
                print(f"\n[WARNING] {len(failed)} failures detected.")
                response = input("Continue processing? (y/n): ")
                if response.lower() != 'y':
                    break
    
    # Final summary
    print("\n" + "=" * 70)
    print("FINAL SUMMARY")
    print("=" * 70)
    print(f"Total Processed: {len(successful) + len(failed)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")
    
    if successful:
        print(f"\n[OK] Successful files:")
        for f in successful:
            print(f"  - {f}")
    
    if failed:
        print(f"\n[ERROR] Failed files:")
        for f in failed:
            print(f"  - {f['file']}: {f['error']}")
    
    print("=" * 70)

if __name__ == "__main__":
    test_french_invoices()
