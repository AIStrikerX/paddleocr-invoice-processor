"""Re-extract text from existing JSON files"""
import os
import json
import re
from pathlib import Path

json_dir = Path("ocr_structure_results_french_invoices")
text_dir = Path("ocr_text_output_french_invoices")
text_dir.mkdir(exist_ok=True)

json_files = sorted(json_dir.glob("*_structure.json"))

print(f"\nRe-extracting text from {len(json_files)} JSON files...\n")

for json_file in json_files:
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        filename = data.get('filename', 'Unknown')
        structure_result = data.get('structure_result', [])
        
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
                    # Text/Header/Figure regions
                    for line in res:
                        if isinstance(line, dict) and 'text' in line:
                            text = line['text']
                        elif isinstance(line, list) and len(line) > 1:
                            text = line[1][0] if isinstance(line[1], list) else str(line[1])
                        else:
                            text = str(line)
                        all_text.append(text)
                elif isinstance(res, dict) and 'html' in res:
                    # Table regions
                    html_content = res['html']
                    if html_content and '<' not in html_content:
                        all_text.append(html_content)
                    elif html_content and len(html_content) > 50:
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
        txt_path = text_dir / f"{base_name}.txt"
        
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(all_text))
        
        print(f"[OK] {txt_path.name}")
        
    except Exception as e:
        print(f"[ERROR] {json_file.name}: {e}")

print(f"\n[OK] Re-extraction complete!\n")
