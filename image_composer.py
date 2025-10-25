#!/usr/bin/env python3
"""
Image Composer - A tool to place images on a canvas and export/print them
"""

import argparse
import sys
import os
import subprocess
import time
from PIL import Image
from pdf2image import convert_from_path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


def load_image(file_path):
    """
    Load an image from file, supporting JPG, PNG, and PDF formats
    
    Args:
        file_path: Path to the image or PDF file
    
    Returns:
        PIL Image object
    """
    file_ext = os.path.splitext(file_path)[1].lower()
    
    if file_ext == '.pdf':
        # Convert PDF to image (first page only)
        print(f"  Converting PDF to image: {file_path}")
        try:
            images = convert_from_path(file_path, first_page=1, last_page=1)
            if images:
                return images[0]
            else:
                raise ValueError("Could not convert PDF to image")
        except Exception as e:
            print(f"Error: Failed to convert PDF. Make sure poppler is installed.")
            print(f"  On macOS: brew install poppler")
            print(f"  Error details: {e}")
            sys.exit(1)
    else:
        # Load regular image (JPG, PNG, etc.)
        return Image.open(file_path)


def create_composed_image(input_image_path, canvas_path, x_pos, y_pos, output_path=None, 
                         resize_width=None, resize_height=None):
    """
    Place an input image on a canvas at specified position
    
    Args:
        input_image_path: Path to the image to place
        canvas_path: Path to the canvas/background image
        x_pos: X position in pixels
        y_pos: Y position in pixels
        output_path: Optional output path for the composed image
        resize_width: Optional width to resize input image to
        resize_height: Optional height to resize input image to
    
    Returns:
        Path to the composed image
    """
    try:
        # Open the canvas and input image
        canvas = load_image(canvas_path)
        input_img = load_image(input_image_path)
        
        # Resize the input image if dimensions are specified
        if resize_width or resize_height:
            # Get current dimensions
            current_width, current_height = input_img.size
            
            # Use current dimensions if not specified
            new_width = resize_width if resize_width else current_width
            new_height = resize_height if resize_height else current_height
            
            print(f"  Resizing input image: {current_width}x{current_height} → {new_width}x{new_height}")
            input_img = input_img.resize((new_width, new_height), Image.LANCZOS)
        
        # Convert to RGBA for transparency support
        if canvas.mode != 'RGBA':
            canvas = canvas.convert('RGBA')
        if input_img.mode != 'RGBA':
            input_img = input_img.convert('RGBA')
        
        # Create a copy of the canvas to work with
        result = canvas.copy()
        
        # Paste the input image at the specified position
        result.paste(input_img, (x_pos, y_pos), input_img)
        
        # If no output path specified, create a temp file
        if output_path is None:
            output_path = 'temp_composed_image.png'
        
        # Convert back to RGB if saving as JPG
        if output_path.lower().endswith('.jpg') or output_path.lower().endswith('.jpeg'):
            result = result.convert('RGB')
        
        return result, output_path
    
    except FileNotFoundError as e:
        print(f"Error: File not found - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error creating composed image: {e}")
        sys.exit(1)


def save_image(image, output_path):
    """Save the composed image to a file"""
    try:
        image.save(output_path)
        print(f"✓ Image saved to: {output_path}")
    except Exception as e:
        print(f"Error saving image: {e}")
        sys.exit(1)


def save_as_pdf(image, pdf_path):
    """Save the composed image as a PDF"""
    try:
        # Convert to RGB for PDF
        if image.mode == 'RGBA':
            rgb_image = Image.new('RGB', image.size, (255, 255, 255))
            rgb_image.paste(image, mask=image.split()[3])
            image = rgb_image
        elif image.mode != 'RGB':
            image = image.convert('RGB')
        
        image.save(pdf_path, 'PDF', resolution=100.0)
        print(f"✓ PDF saved to: {pdf_path}")
    except Exception as e:
        print(f"Error saving PDF: {e}")
        sys.exit(1)


def get_available_printers():
    """Get list of available printers"""
    try:
        result = subprocess.run(
            ['lpstat', '-p'],
            capture_output=True,
            text=True,
            check=True
        )
        
        printers = []
        for line in result.stdout.split('\n'):
            if line.startswith('printer '):
                # Extract printer name from "printer NAME is idle" or similar
                parts = line.split()
                if len(parts) >= 2:
                    printers.append(parts[1])
        
        return printers
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []


def get_default_printer():
    """Get the default printer"""
    try:
        result = subprocess.run(
            ['lpstat', '-d'],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Output is like "system default destination: printer_name"
        if 'destination:' in result.stdout:
            return result.stdout.split('destination:')[1].strip()
        elif 'default' in result.stdout:
            # Alternative format
            parts = result.stdout.split()
            if len(parts) >= 2:
                return parts[-1]
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    return None


def print_image(image_path, printer_name=None):
    """Print the image using macOS printing system"""
    try:
        # Build the command
        cmd = ['lp']
        
        # Add printer name if specified
        if printer_name:
            cmd.extend(['-d', printer_name])
            print(f"  Using printer: {printer_name}")
        else:
            # Try to get default printer
            default = get_default_printer()
            if default:
                cmd.extend(['-d', default])
                print(f"  Using default printer: {default}")
        
        cmd.append(image_path)
        
        # Execute print command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        print(f"✓ Image sent to printer: {image_path}")
        if result.stdout:
            print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error printing image: {e}")
        print(f"stderr: {e.stderr}")
        
        # Show available printers
        printers = get_available_printers()
        if printers:
            print("\nAvailable printers:")
            for p in printers:
                print(f"  - {p}")
            print("\nTry specifying a printer with --printer option")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: 'lp' command not found. Make sure CUPS is installed.")
        sys.exit(1)


def process_single_image(input_path, canvas_path, args):
    """
    Process a single image with the given parameters
    
    Args:
        input_path: Path to the input image
        canvas_path: Path to the canvas
        args: Command line arguments containing processing options
    """
    try:
        print(f"\n{'='*60}")
        print(f"Processing: {input_path}")
        print(f"{'='*60}")
        
        # Create the composed image
        composed_image, _ = create_composed_image(
            input_path,
            canvas_path,
            args.x_position,
            args.y_position,
            resize_width=args.resize_width,
            resize_height=args.resize_height
        )
        
        # Determine output filename if saving
        output_file = None
        if args.save:
            # Use the exact filename specified by user
            output_file = args.save
            save_image(composed_image, output_file)
        
        # Handle PDF option
        pdf_file = None
        if args.pdf:
            # Use the exact filename specified by user
            pdf_file = args.pdf
            save_as_pdf(composed_image, pdf_file)
        
        # Handle print option
        if args.print:
            file_to_print = None
            
            if output_file:
                file_to_print = output_file
            elif pdf_file:
                file_to_print = pdf_file
            else:
                # Create a temporary file for printing
                temp_print_file = f'temp_print_{os.path.basename(input_path)}.png'
                composed_image.save(temp_print_file)
                file_to_print = temp_print_file
            
            # Print the file
            print_image(file_to_print, printer_name=args.printer)
            
            # Clean up temp file if it was created
            if not output_file and not pdf_file:
                os.remove(temp_print_file)
        
        print(f"✓ Completed processing: {input_path}")
        
    except Exception as e:
        print(f"✗ Error processing {input_path}: {e}")


class ImageFileHandler(FileSystemEventHandler):
    """Handles file system events for new image files"""
    
    def __init__(self, canvas_path, args):
        self.canvas_path = canvas_path
        self.args = args
        self.processed_files = set()
        
    def on_created(self, event):
        """Called when a file is created"""
        if event.is_directory:
            return
        
        file_path = event.src_path
        file_ext = os.path.splitext(file_path)[1].lower()
        
        # Check if it's an image file we support
        if file_ext in ['.jpg', '.jpeg', '.png']:
            # Avoid processing the same file twice
            if file_path not in self.processed_files:
                # Wait a moment to ensure file is fully written
                time.sleep(0.5)
                
                # Check if file exists and is readable
                if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                    self.processed_files.add(file_path)
                    process_single_image(file_path, self.canvas_path, self.args)


def watch_directory(watch_path, canvas_path, args):
    """
    Watch a directory for new image files and process them
    
    Args:
        watch_path: Directory to watch
        canvas_path: Path to the canvas
        args: Command line arguments
    """
    print(f"\n{'='*60}")
    print(f"👀 Watching directory: {watch_path}")
    print(f"Canvas: {canvas_path}")
    print(f"Position: ({args.x_position}, {args.y_position})")
    if args.resize_width or args.resize_height:
        print(f"Resize: {args.resize_width or 'auto'}x{args.resize_height or 'auto'}")
    print(f"Actions: ", end="")
    actions = []
    if args.save:
        actions.append(f"save to {args.save}")
    if args.pdf:
        actions.append(f"pdf to {args.pdf}")
    if args.print:
        printer = args.printer or get_default_printer() or "default"
        actions.append(f"print to {printer}")
    print(", ".join(actions) if actions else "none")
    print(f"\nWaiting for new JPG/PNG files...")
    print(f"Press Ctrl+C to stop\n")
    print(f"{'='*60}\n")
    
    # Create event handler and observer
    event_handler = ImageFileHandler(canvas_path, args)
    observer = Observer()
    observer.schedule(event_handler, watch_path, recursive=False)
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n✓ Stopping watch mode...")
        observer.stop()
    
    observer.join()
    print("✓ Watch mode stopped.")


def main():
    parser = argparse.ArgumentParser(
        description='Place an image on a canvas and export/print it',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Save composed image
  python image_composer.py input.jpg canvas.png -x 100 -y 50 --save output.png
  
  # Save as PDF
  python image_composer.py input.jpg canvas.png -x 100 -y 50 --pdf output.pdf
  
  # Print the composed image (uses default printer)
  python image_composer.py input.jpg canvas.png -x 100 -y 50 --print
  
  # Print to specific printer
  python image_composer.py input.jpg canvas.png -x 100 -y 50 --print --printer _0_0_0_0
  
  # Watch a directory for new images and print them
  python image_composer.py --watch /path/to/watch canvas.png -x 100 -y 50 --print
  
  # Watch and save with custom output directory
  python image_composer.py --watch /path/to/watch canvas.png -x 100 -y 50 --save output/result.png
  
  # List available printers
  python image_composer.py --list-printers
        """
    )
    
    parser.add_argument('input_image', nargs='?', help='Input image file (JPG, PNG, or PDF). Optional when using --watch')
    parser.add_argument('canvas', help='Canvas/background image file (JPG, PNG, or PDF)')
    parser.add_argument('--watch', metavar='DIRECTORY',
                        help='Watch a directory for new JPG/PNG files and process them automatically')
    parser.add_argument('-x', '--x-position', type=int, default=0,
                        help='X position in pixels (default: 0)')
    parser.add_argument('-y', '--y-position', type=int, default=0,
                        help='Y position in pixels (default: 0)')
    parser.add_argument('--resize-width', type=int, metavar='WIDTH',
                        help='Resize input image to specified width in pixels')
    parser.add_argument('--resize-height', type=int, metavar='HEIGHT',
                        help='Resize input image to specified height in pixels')
    parser.add_argument('--save', metavar='OUTPUT', 
                        help='Save the composed image to specified file')
    parser.add_argument('--pdf', metavar='PDF_FILE',
                        help='Save the composed image as PDF')
    parser.add_argument('--print', action='store_true',
                        help='Print the composed image')
    parser.add_argument('--printer', metavar='PRINTER_NAME',
                        help='Specify printer name (use with --print)')
    parser.add_argument('--list-printers', action='store_true',
                        help='List available printers and exit')
    
    args = parser.parse_args()
    
    # Handle list-printers option
    if args.list_printers:
        printers = get_available_printers()
        default = get_default_printer()
        
        if printers:
            print("Available printers:")
            for p in printers:
                marker = " (default)" if p == default else ""
                print(f"  {p}{marker}")
        else:
            print("No printers found.")
        
        if default and default not in printers:
            print(f"\nDefault printer: {default}")
        
        sys.exit(0)
    
    # Validate canvas file
    if not os.path.exists(args.canvas):
        print(f"Error: Canvas image not found: {args.canvas}")
        sys.exit(1)
    
    # Check if at least one action is specified
    if not (args.save or args.pdf or args.print):
        print("Error: Please specify at least one action: --save, --pdf, or --print")
        parser.print_help()
        sys.exit(1)
    
    # Handle watch mode
    if args.watch:
        if not os.path.isdir(args.watch):
            print(f"Error: Watch directory not found: {args.watch}")
            sys.exit(1)
        
        # Enter watch mode
        watch_directory(args.watch, args.canvas, args)
        return
    
    # Regular single-file mode - validate input image
    if not args.input_image:
        print("Error: input_image is required when not using --watch mode")
        parser.print_help()
        sys.exit(1)
    
    if not os.path.exists(args.input_image):
        print(f"Error: Input image not found: {args.input_image}")
        sys.exit(1)
    
    # Create the composed image
    print(f"Composing image...")
    print(f"  Input: {args.input_image}")
    print(f"  Canvas: {args.canvas}")
    print(f"  Position: ({args.x_position}, {args.y_position})")
    
    composed_image, temp_path = create_composed_image(
        args.input_image,
        args.canvas,
        args.x_position,
        args.y_position,
        resize_width=args.resize_width,
        resize_height=args.resize_height
    )
    
    # Handle save option
    if args.save:
        save_image(composed_image, args.save)
    
    # Handle PDF option
    if args.pdf:
        save_as_pdf(composed_image, args.pdf)
    
    # Handle print option
    if args.print:
        # Determine which file to print
        file_to_print = None
        
        if args.save:
            # Use the saved file
            file_to_print = args.save
        elif args.pdf:
            # Use the PDF file
            file_to_print = args.pdf
        else:
            # Create a temporary file for printing
            temp_print_file = 'temp_print_image.png'
            composed_image.save(temp_print_file)
            file_to_print = temp_print_file
        
        # Print the file
        print_image(file_to_print, printer_name=args.printer)
        
        # Clean up temp file if it was created
        if not args.save and not args.pdf:
            os.remove(temp_print_file)
    
    print("\n✓ Done!")


if __name__ == '__main__':
    main()

