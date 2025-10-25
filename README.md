# Image Composer

A Python script to place images on a canvas and export or print them.

## Features

- 📐 Place an image on a canvas at specific pixel coordinates
- 🎯 Resize the input image to any dimensions
- 📄 Support for JPG, PNG, and PDF files (both input and canvas)
- 💾 Save the composed image as JPG or PNG
- 📄 Export to PDF (like macOS Save as PDF)
- 🖨️ Print directly to your printer
- 🎨 Supports transparency (PNG with alpha channel)
- 👀 Watch mode: Monitor a directory and auto-process new images

## Installation

1. Install system dependency (poppler for PDF support):
```bash
# On macOS
brew install poppler
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Make the script executable (optional):
```bash
chmod +x image_composer.py
```

## Usage

### Basic Syntax
```bash
python image_composer.py <input_image> <canvas> -x <x_pos> -y <y_pos> [options]
```

### Options
- `-x, --x-position`: X position in pixels (default: 0)
- `-y, --y-position`: Y position in pixels (default: 0)
- `--resize-width WIDTH`: Resize input image to specified width in pixels
- `--resize-height HEIGHT`: Resize input image to specified height in pixels
- `--watch DIRECTORY`: Watch a directory for new JPG/PNG files and process them automatically
- `--save OUTPUT`: Save the composed image to a file
- `--pdf PDF_FILE`: Save as PDF
- `--print`: Send to printer
- `--printer PRINTER_NAME`: Specify printer name (use with --print)
- `--list-printers`: List available printers and exit

### Examples

**Save composed image:**
```bash
python image_composer.py logo.png background.jpg -x 100 -y 50 --save output.png
```

**Save as PDF:**
```bash
python image_composer.py photo.jpg canvas.png -x 200 -y 100 --pdf document.pdf
```

**Print the composed image:**
```bash
python image_composer.py image.png template.jpg -x 0 -y 0 --print
```

**Save and print:**
```bash
python image_composer.py image.png canvas.png -x 150 -y 200 --save result.png --print
```

**Multiple actions at once:**
```bash
python image_composer.py logo.png background.jpg -x 50 -y 50 --save output.png --pdf output.pdf --print
```

**Resize the input image:**
```bash
python image_composer.py logo.jpg canvas.png -x 100 -y 100 --resize-width 200 --resize-height 150 --save output.png
```

**Resize only width (keeps original height):**
```bash
python image_composer.py logo.jpg canvas.png -x 0 -y 0 --resize-width 100 --save output.png
```

**Resize only height (keeps original width):**
```bash
python image_composer.py logo.jpg canvas.png -x 0 -y 0 --resize-height 100 --save output.png
```

**Use PDF as canvas/background:**
```bash
python image_composer.py logo.png template.pdf -x 100 -y 100 --save output.png
```

**Use PDF for both input and canvas:**
```bash
python image_composer.py document.pdf background.pdf -x 50 -y 50 --pdf merged.pdf
```

**List available printers:**
```bash
python image_composer.py --list-printers
```

**Print to a specific printer:**
```bash
python image_composer.py logo.jpg canvas.png -x 100 -y 100 --print --printer _0_0_0_0
```

**Print without saving (uses temp file):**
```bash
python image_composer.py logo.jpg canvas.png -x 100 -y 100 --print
```

**Watch mode - Monitor directory and print new images:**
```bash
python image_composer.py --watch /path/to/watch background.pdf -x 133 -y 465 --resize-width 755 --resize-height 620 --print
```

**Watch mode - Auto-save new images to output directory:**
```bash
python image_composer.py --watch ./input canvas.png -x 100 -y 50 --save output/result.png
```

**Watch mode - Process and save as PDF:**
```bash
python image_composer.py --watch ~/Desktop/incoming template.pdf -x 0 -y 0 --pdf output/document.pdf
```

## How It Works

### Single File Mode
1. **Input Image**: The image you want to place on the canvas
2. **Canvas**: The background/template image
3. **Position**: Where to place the input image (in pixels from top-left)
4. **Output**: The script composes the images and performs the requested action(s)

### Watch Mode
1. **Directory Monitoring**: The script watches a specified directory for new JPG/PNG files
2. **Auto-Processing**: When a new image appears, it's automatically processed with the specified settings
3. **Continuous Operation**: Runs indefinitely until you press Ctrl+C
4. **File Overwriting**: Each new input file will overwrite the previous output file
   - If you specify `--save output.png`, each new image will be saved as `output.png` (overwriting the previous one)
   - This is useful for always having the latest processed image at a known location

## Notes

- Supports JPG, PNG, and PDF formats
- When using PDF as input, the first page is used
- Maintains transparency for PNG images
- Position (0, 0) means top-left corner
- For printing, make sure your printer is configured and accessible via CUPS
- PDF export converts RGBA to RGB with white background
- Requires poppler-utils for PDF support

### Watch Mode Use Cases
- **Automated Printing**: Set up a folder where users can drop images to auto-print
- **Batch Processing**: Process multiple images as they arrive
- **Hot Folder**: Create a production pipeline for repetitive tasks
- **Photo Booth**: Automatically process photos from a camera/scanner folder

## Troubleshooting

**PDF not loading?**
- Make sure poppler is installed: `brew install poppler`
- The script uses the first page of multi-page PDFs

**Printing not working?**
- List available printers: `python image_composer.py --list-printers`
- Specify a printer manually: `--printer PRINTER_NAME`
- Make sure your printer is set up in System Preferences
- Check that CUPS is running: `lpstat -p -d`
- Try printing a test page first

**Image quality issues?**
- Use PNG for better quality when transparency is needed
- Use high-resolution canvas images
- For PDF export, the resolution is set to 100 DPI (can be adjusted in the code)

