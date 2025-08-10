import argparse
import os
import re
import tempfile
import subprocess
import time
import json
from pdf2image import convert_from_path
import google.generativeai as genai
from PIL import Image

def natural_sort_key(s):
    """Natural sort key function for filename sorting."""
    return [int(text) if text.isdigit() else text.lower() 
            for text in re.split(r'(\d+)', s)]

def convert_pptx_to_images(pptx_path, poppler_path=None):
    """Convert PPTX to list of PIL images using LibreOffice and pdf2image."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Convert PPTX to PDF
        pdf_path = os.path.join(tmpdir, "temp.pdf")
        conversion_cmd = [
            'libreoffice', '--headless', '--convert-to', 'pdf', 
            '--outdir', tmpdir, pptx_path
        ]
        
        try:
            subprocess.run(conversion_cmd, check=True, 
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError(
                "LibreOffice not found. Please install LibreOffice and ensure "
                "it's in your PATH: https://www.libreoffice.org/"
            )
        
        # Convert PDF to images
        try:
            images = convert_from_path(
                pdf_path, 
                dpi=200,
                poppler_path=poppler_path,
                thread_count=4
            )
        except Exception as e:
            raise RuntimeError(
                f"PDF conversion failed: {str(e)}\n"
                "Install poppler-utils: https://poppler.freedesktop.org/"
            )
    return images

def load_images_from_folder(folder_path):
    """Load images from folder sorted naturally."""
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
    images = []
    
    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Image folder not found: {folder_path}")
    
    files = sorted(os.listdir(folder_path), key=natural_sort_key)
    if not files:
        raise ValueError(f"No images found in directory: {folder_path}")
    
    for file in files:
        if any(file.lower().endswith(ext) for ext in image_extensions):
            img_path = os.path.join(folder_path, file)
            try:
                images.append(Image.open(img_path))
            except Exception as e:
                print(f"Warning: Could not open {file}: {str(e)}")
    return images

def extract_text_from_images(images, api_key):
    """Extract text from images using Gemini 1.5 Flash."""
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash-latest')
    texts = []
    
    print(f"Extracting text from {len(images)} slides...")
    for i, img in enumerate(images):
        retries = 3
        while retries > 0:
            try:
                response = model.generate_content([
                    "Extract all text from this slide EXACTLY as it appears. "
                    "Include numbers, dates, percentages, and claims verbatim. "
                    "Preserve formatting and context. Do not summarize or interpret. "
                    "Include text from tables if present.",
                    img
                ])
                texts.append(response.text)
                print(f"✓ Slide {i+1}/{len(images)} processed")
                break
            except Exception as e:
                print(f"Error processing slide {i+1}: {str(e)}. Retrying... ({retries} left)")
                retries -= 1
                time.sleep(5)
        if retries == 0:
            texts.append("")  # Add blank if extraction fails
            print(f"✗ Failed to process slide {i+1} after 3 attempts")
    return texts

def analyze_inconsistencies(texts, api_key):
    """Analyze extracted texts for inconsistencies using Gemini."""
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash-latest')
    
    slides_content = "\n\n".join(
        f"===== SLIDE {i+1} =====\n{text}\n" for i, text in enumerate(texts) if text.strip()
    )
    
    prompt = f"""
    Analyze this PowerPoint presentation for factual and logical inconsistencies:

    {slides_content}

    Identify these types of issues:
    1. Conflicting numerical data (e.g., mismatched revenue figures, percentage errors)
    2. Contradictory textual claims (e.g., conflicting statements about competition)
    3. Timeline mismatches (e.g., inconsistent dates or forecasts)
    4. Any other factual/logical inconsistencies

    For EACH finding:
    - List ALL relevant slide numbers
    - Specify the issue type
    - Quote the conflicting information verbatim
    - Explain the inconsistency clearly
    - Rate severity as High/Medium/Low

    Output format:
    [Slide Numbers] [Type] (Severity)
    - Quote: "[Exact quote from slide]"
    - Quote: "[Exact quote from conflicting slide]"
    Explanation: [Clear explanation of inconsistency]
    ---
    """
    
    print("Analyzing presentation for inconsistencies...")
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        raise RuntimeError(f"Analysis failed: {str(e)}")

def main():
    parser = argparse.ArgumentParser(
        description='PPTX Consistency Checker using Gemini AI',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument('input', help='Path to PPTX file or directory with slide images')
    parser.add_argument('--poppler', default=None, 
                        help='Custom path to Poppler binaries (if not in PATH)')
    parser.add_argument('--output', default='inconsistency_report.txt',
                        help='Output file path')
    parser.add_argument('--api-key', default=os.getenv("GEMINI_API_KEY"),
                        help='Gemini API key (default: GEMINI_API_KEY env variable)')
    args = parser.parse_args()
    
    if not args.api_key:
        raise ValueError(
            "Gemini API key required. Set GEMINI_API_KEY environment variable "
            "or use --api-key argument"
        )
    
    start_time = time.time()
    
    # Process input
    try:
        if args.input.lower().endswith('.pptx'):
            print("Converting PPTX to images...")
            images = convert_pptx_to_images(args.input, args.poppler)
        else:
            print("Loading images from folder...")
            images = load_images_from_folder(args.input)
    except Exception as e:
        print(f"❌ Input processing failed: {str(e)}")
        return
    
    slide_texts = extract_text_from_images(images, args.api_key)
    
    try:
        report = analyze_inconsistencies(slide_texts, args.api_key)
    except Exception as e:
        print(f"❌ Analysis failed: {str(e)}")
        return
    
    # Output results
    with open(args.output, 'w') as f:
        f.write(report)
    
    elapsed = time.time() - start_time
    print(f"\n✅ Analysis completed in {elapsed:.1f} seconds")
    print(f"Report saved to {args.output}")
    print("\n===== SUMMARY =====")
    print(f"- Slides processed: {len(images)}")
    print(f"- Issues found: {report.count('---')}")
    print(f"- View full report: {args.output}")

if __name__ == "__main__":
    main()
