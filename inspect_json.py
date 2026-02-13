"""Inspect JSON structure to understand why text extraction is empty"""
import json
import sys

json_file = sys.argv[1] if len(sys.argv) > 1 else "ocr_structure_results_french_invoices/FACTU2015010036_structure.json"

print(f"\nInspecting: {json_file}\n")
print("=" * 80)

with open(json_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"Filename: {data.get('filename')}")
print(f"Regions: {len(data.get('structure_result', []))}\n")

for idx, region in enumerate(data.get('structure_result', []), 1):
    print(f"\n{'=' * 80}")
    print(f"REGION {idx}")
    print(f"{'=' * 80}")
    print(f"Type: {region.get('type')}")
    print(f"Bbox: {region.get('bbox')}")
    print(f"Fields in region: {list(region.keys())}")
    
    # Check 'res' field
    if 'res' in region:
        res = region['res']
        print(f"\n'res' field type: {type(res)}")
        print(f"'res' length: {len(res) if isinstance(res, (list, dict)) else 'N/A'}")
        
        if isinstance(res, list):
            if len(res) > 0:
                print(f"First 3 items in 'res':")
                for i, item in enumerate(res[:3]):
                    print(f"  [{i}] Type: {type(item)}")
                    if isinstance(item, dict):
                        print(f"      Keys: {list(item.keys())}")
                        if 'text' in item:
                            print(f"      Text: {item['text']}")
                    else:
                        print(f"      Value: {str(item)[:100]}")
            else:
                print("  'res' is empty list!")
        elif isinstance(res, dict):
            print(f"  'res' keys: {list(res.keys())}")
            if 'html' in res:
                print(f"  Has 'html' field (length: {len(res['html'])})")
                print(f"  HTML preview: {res['html'][:200]}...")
    else:
        print("\n'res' field NOT FOUND!")
    
    # Check for 'html' field at region level
    if 'html' in region:
        print(f"\n'html' field exists at region level: {region['html'][:200]}...")
