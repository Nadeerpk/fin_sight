"""
OCR processor for receipt images.
Uses pytesseract for OCR and regex for data extraction.
"""
import cv2
import re
import numpy as np
from datetime import datetime
import pytesseract
from PIL import Image
import os

# Try to set tesseract path (common locations)
# This can be configured via environment variable TESSERACT_CMD
if os.name == 'nt':  # Windows
    # Common Windows installation path
    tesseract_cmd = os.environ.get('TESSERACT_CMD', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
    if os.path.exists(tesseract_cmd):
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd


def extract_amounts(text):
    print(text)
    """Extract monetary amounts from text"""
    # Patterns for currency amounts
    patterns = [
        r'(?:grand\s+)?total[\s:]*[\s\S]*?\$?(\d+\.\d{2})',
        r'amount\s+(?:due|total)[\s:]*[\s\S]*?\$?(\d+\.\d{2})',
        r'total\s+amount[\s:]*[\s\S]*?\$?(\d+\.\d{2})',
        r'(?:sub)?total[\s:]*[\s\S]*?\$?(\d+\.\d{2})',
        r'(?:final|final\s+total)[\s:]*[\s\S]*?\$?(\d+\.\d{2})',
    ]
    
    amounts = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                # Remove commas and convert to float
                amount_str = match.replace(',', '')
                amount = float(amount_str)
                if amount > 0:
                    amounts.append(amount)
                print(amount, match, pattern)
            except ValueError:
                continue
    
    # Return the largest amount (likely the total)
    return sorted(amounts, reverse=True) if amounts else []


def extract_dates(text):
    """Extract dates from text"""
    date_patterns = [
        r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})',  # MM/DD/YYYY or DD/MM/YYYY
        r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})',  # YYYY/MM/DD
        r'(\w+)\s+(\d{1,2}),\s+(\d{4})',  # Month DD, YYYY
    ]
    
    dates = []
    for pattern in date_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            try:
                if len(match) == 3:
                    if len(match[2]) == 4:  # YYYY format
                        if len(match[0]) == 4:  # YYYY/MM/DD
                            date_str = f"{match[0]}-{match[1].zfill(2)}-{match[2].zfill(2)}"
                        else:  # MM/DD/YYYY or DD/MM/YYYY
                            # Try both interpretations
                            date_str1 = f"{match[2]}-{match[0].zfill(2)}-{match[1].zfill(2)}"
                            date_str2 = f"{match[2]}-{match[1].zfill(2)}-{match[0].zfill(2)}"
                            for date_str in [date_str1, date_str2]:
                                try:
                                    datetime.strptime(date_str, '%Y-%m-%d')
                                    dates.append(date_str)
                                    break
                                except ValueError:
                                    continue
                    else:  # 2-digit year
                        year = '20' + match[2] if int(match[2]) < 50 else '19' + match[2]
                        date_str = f"{year}-{match[0].zfill(2)}-{match[1].zfill(2)}"
                    
                    try:
                        datetime.strptime(date_str, '%Y-%m-%d')
                        dates.append(date_str)
                    except ValueError:
                        continue
            except (ValueError, IndexError):
                continue
    
    return dates


def extract_merchant(text):
    """Extract merchant name from text (usually first line or after certain keywords)"""
    lines = text.split('\n')
    
    # Common merchant indicators
    merchant_keywords = ['merchant', 'store', 'vendor', 'company', 'business']
    
    # Look for merchant name in first few lines
    for i, line in enumerate(lines[:5]):
        line = line.strip()
        if line and len(line) > 2:
            # Skip lines that look like addresses, phone numbers, or dates
            if not re.search(r'\d{3,}', line):  # No long number sequences
                if not re.search(r'@', line):  # No email
                    if len(line) < 50:  # Not too long
                        return line
    
    # If not found, return first non-empty line
    for line in lines:
        line = line.strip()
        if line and len(line) > 2:
            return line
    
    return None


def extract_line_items(text):
    """Extract line items from receipt (item name and price)"""
    lines = text.split('\n')
    items = []
    
    # Pattern for line items: item name followed by price
    item_pattern = r'(.+?)\s+(\$?\d+\.\d{2})'
    
    for line in lines:
        match = re.search(item_pattern, line, re.IGNORECASE)
        if match:
            item_name = match.group(1).strip()
            price = match.group(2).replace('$', '').strip()
            
            # Skip if it looks like a total or tax
            if not re.search(r'(total|tax|subtotal|discount)', item_name, re.IGNORECASE):
                try:
                    items.append({
                        'name': item_name,
                        'price': float(price)
                    })
                except ValueError:
                    continue
    
    return items


def process_receipt_image(image_path):
    """
    Process a receipt image and extract structured data.
    
    Args:
        image_path: Path to the receipt image file
    
    Returns:
        dict: Extracted data including merchant, amount, date, line_items
    """
    try:
        image = cv2.imread(image_path)
        gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray_image = cv2.fastNlMeansDenoising(gray_image, None, 30, 7, 21)

        # 3. Adaptive threshold
        thresh = cv2.adaptiveThreshold(
            gray_image, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31, 10
        )

        # 4. Morphology (remove dots)
        kernel = np.ones((1, 1), np.uint8)
        processed = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

        # image = Image.fromarray(processed)
        # Perform OCR
        
        text = pytesseract.image_to_string(processed, lang='eng')
        print(text)
        
        # Extract data
        amounts = extract_amounts(text)
        dates = extract_dates(text)
        merchant = extract_merchant(text)
        line_items = extract_line_items(text)
        
        # Prepare result
        result = {
            'raw_text': text,
            'merchant': merchant,
            'total_amount': amounts[0] if amounts else None,
            'all_amounts': amounts,
            'date': dates[0] if dates else None,
            'all_dates': dates,
            'line_items': line_items,
            'confidence': 'medium'  # Could be enhanced with confidence scores
        }
        
        return result
    
    except Exception as e:
        # If OCR fails, return error info
        return {
            'error': str(e),
            'raw_text': '',
            'merchant': None,
            'total_amount': None,
            'date': None,
            'line_items': []
        }

