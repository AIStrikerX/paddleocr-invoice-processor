"""
Basic PaddleOCR Test Script
Tests OCR functionality on a sample image
"""

from paddleocr import PaddleOCR
import os

def test_basic_ocr():
    """Test basic OCR functionality"""
    print("=" * 60)
    print("PaddleOCR Basic Test")
    print("=" * 60)
    
    # Initialize PaddleOCR
    print("\n1. Initializing PaddleOCR...")
    ocr = PaddleOCR(
        use_textline_orientation=True,  # Enable text angle classification
        lang='en'                       # English language
    )
    print("✓ PaddleOCR initialized successfully!")
    
    # Test with a sample image URL
    print("\n2. Testing OCR on sample image...")
    test_image = "https://paddle-model-ecology.bj.bcebos.com/paddlex/imgs/demo_image/general_ocr_002.png"
    
    try:
        result = ocr.ocr(test_image, cls=True)
        
        print("\n3. OCR Results:")
        print("-" * 60)
        
        if result and result[0]:
            for idx, line in enumerate(result[0]):
                bbox = line[0]  # Bounding box coordinates
                text = line[1][0]  # Recognized text
                confidence = line[1][1]  # Confidence score
                
                print(f"\nLine {idx + 1}:")
                print(f"  Text: {text}")
                print(f"  Confidence: {confidence:.4f}")
                print(f"  BBox: {bbox}")
        else:
            print("No text detected in the image")
        
        print("\n" + "=" * 60)
        print("✓ Basic OCR test completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error during OCR: {str(e)}")
        raise

if __name__ == "__main__":
    test_basic_ocr()
