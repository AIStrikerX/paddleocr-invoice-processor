
import os
import sys
import cv2
import json
import logging
from pathlib import Path
import numpy as np
from unittest.mock import MagicMock

# -----------------------------------------------------------------------------
# Setup Paths for PaddleOCR Repo
# -----------------------------------------------------------------------------
# We use the cloned repository to access the legacy PP-Structure V2 system
# which supports table column extraction without forcing huge downloads like V3.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_PATH = os.path.join(BASE_DIR, "PaddleOCR_repo")

if not os.path.exists(REPO_PATH):
    raise FileNotFoundError(f"PaddleOCR repo not found at {REPO_PATH}. Please clone it first.")

# Add repo path to sys.path to allow imports
sys.path.append(REPO_PATH)
# Also add the directory containing 'tools' to path if needed, usually repo root is enough 
# if code uses 'from tools.infer'
sys.path.insert(0, REPO_PATH)

try:
    from ppstructure.predict_system import StructureSystem, save_structure_res
    from ppstructure.utility import parse_args
    # We call parse_args to get default config, then override
    # However, parse_args parses sys.argv, so we might need to mock it or just init blank
except ImportError as e:
    print(f"Error importing from PaddleOCR repo: {e}")
    print("Ensure the localized PaddleOCR_repo directory is correct and complete.")
    sys.exit(1)

# -----------------------------------------------------------------------------
# Invoice OCR Processor (V2 Source Implementation)
# -----------------------------------------------------------------------------

class InvoiceOCR:
    def __init__(self, lang='en', output_dir='ocr_structure_results'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        print("\n" + "=" * 60)
        print("PP-Structure V2 Invoice OCR Initialization")
        print("=" * 60)
        print(f"Language: {lang}")
        print(f"Output Directory: {output_dir}")
        print(f"Repo Path: {REPO_PATH}")
        print("=" * 60)
        
        # 1. Get default args
        # We need to simulate arguments. parse_args() normally reads command line.
        # We can construct a dummy list or just manually patch the object.
        # It's cleaner to get the defaults then override.
        # To avoid it parsing our script's CLI args, we patch sys.argv temporarily.
        original_argv = sys.argv
        sys.argv = ['predict_system.py'] # dummy
        self.args = parse_args()
        sys.argv = original_argv
        
        # 2. Configure Flags
        self.args.mode = 'structure'
        self.args.recovery = True  # crucial for layout order
        self.args.lang = lang
        self.args.show_log = True
        self.args.image_orientation = False # disable for speed unless needed
        
        # Configure Absolute Paths for Resources (fixing relative path errors)
        # Use CDLA layout dictionary to match the CDLA layout model
        self.args.layout_dict_path = os.path.join(REPO_PATH, "ppocr/utils/dict/layout_dict/layout_cdla_dict.txt")
        self.args.table_char_dict_path = os.path.join(REPO_PATH, "ppocr/utils/dict/table_structure_dict_ch.txt")
        self.args.vis_font_path = os.path.join(REPO_PATH, "doc/fonts/simfang.ttf")
        
        # Set character dictionary based on language
        # Note: For Latin-alphabet languages (English, French, Spanish, Portuguese, etc.),
        # using en_dict.txt works better than language-specific dicts when using English models
        if lang == 'ch':
            self.args.rec_char_dict_path = os.path.join(REPO_PATH, "ppocr/utils/ppocr_keys_v1.txt")
        else:
            # Use English dictionary for all Latin-alphabet languages
            # This includes: en, fr, es, pt, de, it, etc.
            self.args.rec_char_dict_path = os.path.join(REPO_PATH, "ppocr/utils/en_dict.txt")
        
        # Enable Table & Layout, Disable unused
        self.args.layout = True
        self.args.table = True
        self.args.ocr = True
        self.args.formula = False # explicitly disable
        
        # 3. Model Configuration & Auto-Download
        MODEL_URLS = {
            'layout': 'https://paddleocr.bj.bcebos.com/ppstructure/models/layout/picodet_lcnet_x1_0_fgd_layout_cdla_infer.tar',
            'table': 'https://paddleocr.bj.bcebos.com/ppstructure/models/slanet/en_ppstructure_mobile_v2.0_SLANet_infer.tar',
            'det': 'https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_det_infer.tar',
            'rec': 'https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_rec_infer.tar'
        }
        
        models_dir = os.path.join(BASE_DIR, "inference_models")
        
        # Set config paths FIRST (before ensure_models)
        self.args.layout_model_dir = os.path.join(models_dir, "picodet_lcnet_x1_0_fgd_layout_cdla_infer")
        self.args.table_model_dir = os.path.join(models_dir, "en_ppstructure_mobile_v2.0_SLANet_infer")
        self.args.det_model_dir = os.path.join(models_dir, "en_PP-OCRv3_det_infer")
        self.args.rec_model_dir = os.path.join(models_dir, "en_PP-OCRv3_rec_infer")
        
        # Now download models if needed
        self._ensure_models(models_dir, MODEL_URLS)
        
        # Verify all models are present
        print("\nVerifying model directories...")
        all_present = True
        for name in ['layout', 'table', 'det', 'rec']:
            model_dir = getattr(self.args, f'{name}_model_dir')
            if os.path.exists(model_dir):
                print(f"[OK] {name}_model_dir: {model_dir}")
            else:
                print(f"[ERROR] {name}_model_dir NOT FOUND: {model_dir}")
                all_present = False
        
        if not all_present:
            raise FileNotFoundError("Some models are missing. Please check the download process.")
        
        # Paths
        self.args.output = str(self.output_dir)
        
        # 4. Initialize System
        print("\nInitializing PP-Structure System...")
        try:
            self.engine = StructureSystem(self.args)
            print("\n" + "=" * 60)
            print("[OK] PP-Structure System initialized successfully!")
            print("=" * 60 + "\n")
        except Exception as e:
            print(f"\n[ERROR] Failed to initialize StructureSystem: {e}")
            import traceback
            traceback.print_exc()
            raise

    def _ensure_models(self, models_dir, urls):
        """Download and extract necessary models if missing."""
        import tarfile
        import urllib.request
        
        if not os.path.exists(models_dir):
            os.makedirs(models_dir)
            print(f"Created models directory: {models_dir}")
            
        print(f"\nChecking models in {models_dir}...")
        
        for name, url in urls.items():
            # infer dir name from extracted tar (heuristic: mostly matches tar filename without version sometimes)
            # Actually, standard tars extract to a folder named same as tar file usually.
            filename = url.split('/')[-1]
            dirname = filename.replace('.tar', '')
            model_path = os.path.join(models_dir, dirname)
            
            if not os.path.exists(model_path):
                print(f"\n[{name.upper()}] Model not found. Downloading...")
                print(f"URL: {url}")
                tar_path = os.path.join(models_dir, filename)
                try:
                    print(f"Downloading to: {tar_path}")
                    urllib.request.urlretrieve(url, tar_path)
                    print(f"[OK] Download complete")
                    
                    print(f"Extracting {filename}...")
                    with tarfile.open(tar_path, 'r') as tar:
                        tar.extractall(path=models_dir)
                    print(f"[OK] Extraction complete")
                    
                    os.remove(tar_path) # clean up tar
                    print(f"[OK] [{name.upper()}] Model ready at: {model_path}")
                except Exception as e:
                    print(f"[ERROR] Error downloading/extracting {name} model: {e}")
                    raise
            else:
                print(f"[OK] [{name.upper()}] Model exists: {model_path}")

    def process_single_invoice(self, image_path):
        """Process a single image and return structured results."""
        str_path = str(image_path)
        filename = os.path.basename(str_path)
        print(f"Processing: {filename}")
        
        img = cv2.imread(str_path)
        if img is None:
            raise ValueError(f"Could not read image: {str_path}")
        
        print(f"  Image size: {img.shape}")
        
        try:
            # StructureSystem.__call__ returns (res, time_dict)
            # res is a list of regions
            # img_idx is used for saving input/output filenames in internal logic
            res, time_dict = self.engine(img, img_idx=0)
            
            # Check if results are valid
            if res is None:
                raise ValueError("OCR engine returned None")
            
            # Handle case where no regions detected
            if len(res) == 0:
                print(f"  [WARNING] No regions detected, creating empty result")
                res = []
            
            print(f"  [OK] Processing complete ({time_dict.get('all', 0):.2f}s)")
            print(f"  Detected {len(res)} regions")
            
            return {
                'filename': filename,
                'structure_result': res,
                'timing': time_dict
            }
        except Exception as e:
            print(f"  [ERROR] Error in OCR engine: {e}")
            import traceback
            traceback.print_exc()
            raise

    def save_result(self, result):
        """Save the processed result to JSON."""
        filename = result['filename']
        base_name = os.path.splitext(filename)[0]
        json_path = self.output_dir / f"{base_name}_structure.json"
        
        # Convert numpy arrays to lists for JSON serialization
        json_data = self._serialize_result(result)
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
            
        print(f"  [OK] Saved: {json_path}")
        
        # Also use the internal save helper if useful, but we want custom verified JSON
        # The internal tool saves excel/txt etc. We might want that too?
        # save_structure_res(result['structure_result'], str(self.output_dir), base_name)

    def _serialize_result(self, result):
        """Recursively convert numpy types to python native types."""
        try:
            if isinstance(result, dict):
                return {k: self._serialize_result(v) for k, v in result.items()}
            elif isinstance(result, list):
                return [self._serialize_result(x) for x in result]
            elif isinstance(result, tuple):
                return [self._serialize_result(x) for x in result]
            elif isinstance(result, (np.ndarray, np.generic)):
                return result.tolist()
            elif hasattr(result, '__dict__'):
                # Handle objects with __dict__
                return str(result)
            else:
                return result
        except Exception as e:
            # If serialization fails, convert to string
            print(f"    Warning: Could not serialize {type(result)}: {e}")
            return str(result)

def main():
    print("\n" + "=" * 60)
    print("INVOICE OCR BATCH PROCESSOR")
    print("=" * 60)
    
    IMAGE_DIR = Path(r"H:\paddleocr\1_Images\1_Images")
    OUTPUT_DIR = "ocr_structure_results"
    
    # Verify image directory
    if not IMAGE_DIR.exists():
        print(f"[WARNING] Primary image directory not found: {IMAGE_DIR}")
        # fallback to current dir structure
        IMAGE_DIR = Path(r"H:\paddleocr\1_Images")
        if not IMAGE_DIR.exists():
            print(f"[ERROR] Fallback directory also not found: {IMAGE_DIR}")
            print("Please check your image directory path.")
            return
        print(f"[OK] Using fallback directory: {IMAGE_DIR}")
    else:
        print(f"[OK] Image directory: {IMAGE_DIR}")

    # Initialize OCR
    try:
        ocr = InvoiceOCR(lang='en', output_dir=OUTPUT_DIR)
    except Exception as e:
        print(f"\n[ERROR] Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return
        
    # Get images
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp']
    image_files = []
    for ext in extensions:
        image_files.extend(list(IMAGE_DIR.rglob(ext)))
    
    if not image_files:
        print(f"\n[ERROR] No images found in {IMAGE_DIR}")
        return
        
    print(f"\n{'=' * 60}")
    print(f"BATCH PROCESSING")
    print(f"{'=' * 60}")
    print(f"Total images found: {len(image_files)}")
    
    # Test Limit
    TEST_LIMIT = 5
    print(f"Processing limit: {TEST_LIMIT} images (for testing)")
    print(f"{'=' * 60}\n")
    image_files = image_files[:TEST_LIMIT]

    results = []
    successful = 0
    failed = 0
    
    for idx, image_file in enumerate(image_files, 1):
        print(f"\n[{idx}/{len(image_files)}]")
        try:
            result = ocr.process_single_invoice(image_file)
            ocr.save_result(result)
            results.append(result)
            successful += 1
        except Exception as e:
            print(f"  [ERROR] FAILED: {e}")
            failed += 1
            # Uncomment for detailed traceback:
            # import traceback
            # traceback.print_exc()

    print(f"\n{'=' * 60}")
    print(f"PROCESSING COMPLETE")
    print(f"{'=' * 60}")
    print(f"Successful: {successful}/{len(image_files)}")
    print(f"Failed: {failed}/{len(image_files)}")
    print(f"Results saved in: {OUTPUT_DIR}/")
    print(f"{'=' * 60}\n")

if __name__ == "__main__":
    main()
