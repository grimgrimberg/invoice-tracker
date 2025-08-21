import os
import google.generativeai as genai
from dotenv import load_dotenv
import mimetypes
from PIL import Image
import PyPDF2
import io

# Load environment variables if not already loaded
if not os.getenv("GOOGLE_API_KEY"):
    load_dotenv()

try:
    genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
except KeyError:
    raise Exception("GOOGLE_API_KEY environment variable not set. Please check your .env file.")

# Initialize the model
model = genai.GenerativeModel('gemini-2.5-flash')

def analyze_invoice(file_path):
    """
    Analyze an invoice from either a PDF or image file
    """
    try:
        # Detect file type
        mime_type, _ = mimetypes.guess_type(file_path)
        
        if mime_type and mime_type.startswith('image/'):
            # Handle image files
            return analyze_image_invoice(file_path)
        elif mime_type == 'application/pdf':
            # Handle PDF files
            return analyze_pdf_invoice(file_path)
        else:
            # Try to detect by file extension as fallback
            file_ext = os.path.splitext(file_path)[1].lower()
            if file_ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp']:
                return analyze_image_invoice(file_path)
            elif file_ext == '.pdf':
                return analyze_pdf_invoice(file_path)
            else:
                return "Unsupported file type. Please upload a PDF or image file."
                
    except Exception as e:
        return f"Error analyzing file: {str(e)}"

def analyze_image_invoice(image_path):
    """
    Analyze an invoice from an image file using Gemini Vision
    """
    try:
        # Open and process the image
        image = Image.open(image_path)
        
        prompt = """
        Analyze this invoice image and extract the following information:
        1. Vendor/Company name
        2. Invoice date
        3. Invoice number
        4. Total amount
        5. Items purchased (if visible)
        6. Invoice category (utilities, pharmacy, grocery, restaurant, etc.)
        
        Please format the response as JSON with these fields:
        - vendor
        - date
        - invoice_number
        - total_amount
        - items
        - category
        """
        
        response = model.generate_content([prompt, image])
        return response.text
        
    except Exception as e:
        return f"Error analyzing image: {str(e)}"

def analyze_pdf_invoice(pdf_path):
    """
    Analyze an invoice from a PDF file
    """
    try:
        # Extract text from PDF
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
        
        if not text.strip():
            return "No text could be extracted from the PDF. Please try with an image file."
        
        prompt = f"""
        Analyze this invoice text and extract the following information:
        1. Vendor/Company name
        2. Invoice date
        3. Invoice number
        4. Total amount
        5. Items purchased
        6. Invoice category (utilities, pharmacy, grocery, restaurant, etc.)
        
        Invoice text:
        {text}
        
        Please format the response as JSON with these fields:
        - vendor
        - date
        - invoice_number
        - total_amount
        - items
        - category
        """
        
        response = model.generate_content(prompt)
        return response.text
        
    except Exception as e:
        return f"Error analyzing PDF: {str(e)}"