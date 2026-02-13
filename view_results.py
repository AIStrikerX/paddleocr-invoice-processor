"""
View OCR Results Summary
Displays a summary of processed invoice results without loading huge JSON files
"""

import json
import os
from pathlib import Path

def summarize_result(json_path):
    """Read and summarize a single OCR result file"""
    print(f"\n{'=' * 60}")
    print(f"File: {os.path.basename(json_path)}")
    print(f"{'=' * 60}")
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        filename = data.get('filename', 'Unknown')
        timing = data.get('timing', {})
        structure_result = data.get('structure_result', [])
        
        print(f"Source Image: {filename}")
        print(f"Processing Time: {timing.get('all', 'N/A'):.2f}s" if isinstance(timing.get('all'), (int, float)) else f"Processing Time: N/A")
        print(f"Number of Regions: {len(structure_result)}")
        
        # Analyze each region
        for idx, region in enumerate(structure_result, 1):
            print(f"\n  Region {idx}:")
            print(f"    Type: {region.get('type', 'Unknown')}")
            
            # Check for text results
            if 'res' in region:
                res = region['res']
                if isinstance(res, list):
                    print(f"    Text Lines: {len(res)}")
                    
                    # Show first few lines
                    print(f"    Sample Text:")
                    for i, line in enumerate(res[:5], 1):
                        if isinstance(line, dict) and 'text' in line:
                            text = line['text']
                        elif isinstance(line, list) and len(line) > 1:
                            text = line[1][0] if isinstance(line[1], list) else str(line[1])
                        else:
                            text = str(line)
                        print(f"      {i}. {text[:60]}...")
                    
                    if len(res) > 5:
                        print(f"      ... and {len(res) - 5} more lines")
            
            # Check for table results
            if 'html' in region:
                print(f"    Contains: Table (HTML)")
                
        print(f"\n{'=' * 60}")
        
    except Exception as e:
        print(f"Error reading {json_path}: {e}")

def main():
    results_dir = Path("ocr_structure_results")
    
    if not results_dir.exists():
        print(f"Results directory not found: {results_dir}")
        return
    
    json_files = sorted(results_dir.glob("*_structure.json"))
    
    if not json_files:
        print(f"No result files found in {results_dir}")
        return
    
    print(f"\n{'#' * 60}")
    print(f"OCR RESULTS SUMMARY")
    print(f"{'#' * 60}")
    print(f"Found {len(json_files)} result file(s)\n")
    
    for json_file in json_files:
        summarize_result(json_file)
    
    print(f"\n{'#' * 60}")
    print(f"SUMMARY COMPLETE")
    print(f"{'#' * 60}\n")

if __name__ == "__main__":
    main()
