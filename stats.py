"""
Quick Statistics on OCR Results
Shows statistics about processed invoices
"""

import json
import os
from pathlib import Path
from collections import Counter

def analyze_results():
    results_dir = Path("ocr_structure_results")
    
    if not results_dir.exists():
        print(f"Results directory not found: {results_dir}")
        return
    
    json_files = sorted(results_dir.glob("*_structure.json"))
    
    if not json_files:
        print(f"No result files found in {results_dir}")
        return
    
    print(f"\n{'=' * 70}")
    print(f"OCR RESULTS STATISTICS")
    print(f"{'=' * 70}\n")
    
    total_files = len(json_files)
    total_regions = 0
    total_text_lines = 0
    total_time = 0.0
    region_types = Counter()
    processing_times = []
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            timing = data.get('timing', {})
            structure_result = data.get('structure_result', [])
            
            # Collect stats
            proc_time = timing.get('all', 0)
            if isinstance(proc_time, (int, float)):
                processing_times.append(proc_time)
                total_time += proc_time
            
            total_regions += len(structure_result)
            
            for region in structure_result:
                region_type = region.get('type', 'unknown')
                region_types[region_type] += 1
                
                if 'res' in region:
                    res = region['res']
                    if isinstance(res, list):
                        total_text_lines += len(res)
        
        except Exception as e:
            print(f"Error reading {json_file.name}: {e}")
    
    # Calculate statistics
    avg_time = total_time / total_files if total_files > 0 else 0
    avg_regions = total_regions / total_files if total_files > 0 else 0
    avg_lines = total_text_lines / total_files if total_files > 0 else 0
    min_time = min(processing_times) if processing_times else 0
    max_time = max(processing_times) if processing_times else 0
    
    # Display statistics
    print(f"📊 Overall Statistics:")
    print(f"  Files Processed: {total_files}")
    print(f"  Total Regions Detected: {total_regions}")
    print(f"  Total Text Lines: {total_text_lines}")
    print(f"  Total Processing Time: {total_time:.2f}s")
    print()
    
    print(f"📈 Averages:")
    print(f"  Average Processing Time: {avg_time:.2f}s")
    print(f"  Average Regions per File: {avg_regions:.1f}")
    print(f"  Average Text Lines per File: {avg_lines:.1f}")
    print()
    
    print(f"⏱️  Processing Time Range:")
    print(f"  Fastest: {min_time:.2f}s")
    print(f"  Slowest: {max_time:.2f}s")
    print()
    
    print(f"🏷️  Region Types:")
    for region_type, count in region_types.most_common():
        print(f"  {region_type}: {count} regions")
    print()
    
    # File size statistics
    print(f"💾 File Sizes:")
    total_size = 0
    for json_file in json_files:
        size_mb = json_file.stat().st_size / (1024 * 1024)
        total_size += size_mb
    
    avg_size = total_size / total_files if total_files > 0 else 0
    print(f"  Total Size: {total_size:.2f} MB")
    print(f"  Average Size: {avg_size:.2f} MB per file")
    print()
    
    print(f"{'=' * 70}\n")
    
    # Detailed file list
    print(f"📋 Processed Files:")
    print(f"{'-' * 70}")
    print(f"{'Filename':<35} {'Time (s)':>10} {'Regions':>10} {'Lines':>10}")
    print(f"{'-' * 70}")
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            filename = data.get('filename', json_file.name)
            timing = data.get('timing', {})
            structure_result = data.get('structure_result', [])
            
            proc_time = timing.get('all', 0)
            num_regions = len(structure_result)
            num_lines = sum(len(region.get('res', [])) for region in structure_result if 'res' in region)
            
            print(f"{filename:<35} {proc_time:>10.2f} {num_regions:>10} {num_lines:>10}")
        
        except Exception as e:
            print(f"{json_file.name:<35} {'ERROR':>10} {'-':>10} {'-':>10}")
    
    print(f"{'-' * 70}\n")

if __name__ == "__main__":
    analyze_results()
