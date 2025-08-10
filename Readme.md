# PowerPoint Inconsistency Detector

An AI-powered tool that analyzes PowerPoint presentations to identify factual and logical inconsistencies across slides using Google's Gemini 1.5 Flash model.

## Features

- **Multi-input Support**: Process `.pptx` files directly or folders containing slide images
- **Comprehensive Analysis**: Detects:
  - Conflicting numerical data (mismatched figures, percentage errors)
  - Contradictory textual claims (inconsistent statements)
  - Timeline mismatches (date conflicts)
  - Other logical inconsistencies
- **Structured Reporting**: Clear output with:
  - Slide numbers
  - Issue types
  - Direct quotes
  - Severity ratings (High/Medium/Low)
  - Detailed explanations

## Setup

### 1. Install System Dependencies

**Windows:**
1. Install [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/)
2. Download [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases/) (add to PATH during installation)
   sudo apt update
sudo apt install libreoffice poppler-utils
# Create virtual environment
python -m venv venv

# Activate environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install required packages
pip install google-generativeai pdf2image Pillow
# Windows:
setx GEMINI_API_KEY "AIzaSyBLWSjAGtuFD4ZVleYhFVmDLKEbXE5GSkE"

# Mac/Linux:
export GEMINI_API_KEY="AIzaSyBLWSjAGtuFD4ZVleYhFVmDLKEbXE5GSkE"

**Mac (Homebrew):**
```bash
brew install libreoffice poppler
