"""
Extract Plain Text from OCR Results
Creates readable text files from the JSON results
"""

import json
import os
from pathlib import Path

def extract_text_from_result(json_path, output_dir):
    """Extract all text from a result JSON and save to a text file"""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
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
            
            # Extract text from 'res' field
            if 'res' in region:
                res = region['res']
                if isinstance(res, list):
                    # Text/Header/Figure regions: list of text dicts
                    for line in res:
                        if isinstance(line, dict) and 'text' in line:
                            text = line['text']
                        elif isinstance(line, list) and len(line) > 1:
                            # Format: [[bbox], [text, confidence]]
                            text = line[1][0] if isinstance(line[1], list) else str(line[1])
                        else:
                            text = str(line)
                        
                        all_text.append(text)
                elif isinstance(res, dict) and 'html' in res:
                    # Table regions: dict with 'html' key
                    # Try to extract text from HTML if available
                    html_content = res['html']
                    if html_content and '<' not in html_content:
                        # If HTML is plain text, use it
                        all_text.append(html_content)
                    elif html_content and len(html_content) > 50:
                        # Parse basic HTML to extract text
                        import re
                        # Remove HTML tags and extract text between them
                        text_only = re.sub(r'<[^>]+>', ' ', html_content)
                        text_only = re.sub(r'\s+', ' ', text_only).strip()
                        if text_only:
                            all_text.append(f"[Table content]: {text_only}")
                    else:
                        all_text.append("[Table detected but no text extracted]")
            
            all_text.append("")
            all_text.append("-" * 60)
            all_text.append("")
        
        # Save to text file
        base_name = os.path.splitext(os.path.basename(json_path))[0]
        txt_path = output_dir / f"{base_name}.txt"
        
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(all_text))
        
        print(f"[OK] Extracted: {txt_path}")
        return len(structure_result)
        
    except Exception as e:
        print(f"[ERROR] Error processing {json_path}: {e}")
        return 0

def main():
    results_dir = Path("ocr_structure_results")
    text_output_dir = Path("ocr_text_output")
    text_output_dir.mkdir(exist_ok=True)
    
    if not results_dir.exists():
        print(f"Results directory not found: {results_dir}")
        return
    
    json_files = sorted(results_dir.glob("*_structure.json"))
    
    if not json_files:
        print(f"No result files found in {results_dir}")
        return
    
    print(f"\n{'=' * 60}")
    print(f"EXTRACTING TEXT FROM OCR RESULTS")
    print(f"{'=' * 60}")
    print(f"Input: {results_dir}")
    print(f"Output: {text_output_dir}")
    print(f"Files: {len(json_files)}")
    print(f"{'=' * 60}\n")
    
    total_regions = 0
    for json_file in json_files:
        regions = extract_text_from_result(json_file, text_output_dir)
        total_regions += regions
    
    print(f"\n{'=' * 60}")
    print(f"EXTRACTION COMPLETE")
    print(f"{'=' * 60}")
    print(f"Processed: {len(json_files)} files")
    print(f"Total Regions: {total_regions}")
    print(f"Output Directory: {text_output_dir}")
    print(f"{'=' * 60}\n")

if __name__ == "__main__":
    main()
