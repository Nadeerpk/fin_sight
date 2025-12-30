import os
import uuid
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, Receipt, Expense
from utils.ocr_processor import process_receipt_image

receipts_blueprint = Blueprint('receipts', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@receipts_blueprint.route('/upload', methods=['POST'])
@login_required
def upload_receipt():
    """Upload a receipt image and process it with OCR"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
    
    file = request.files['file']
    expense_id = request.form.get('expense_id', type=int)
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only JPEG, PNG, and GIF are allowed'}), 400
    
    # Generate unique filename
    file_ext = file.filename.rsplit('.', 1)[1].lower()
    unique_filename = f"{uuid.uuid4()}.{file_ext}"
    file_path = os.path.join('uploads', unique_filename)
    
    # Save file
    file.save(file_path)
    
    try:
        # Process receipt with OCR
        ocr_data = process_receipt_image(file_path)
        
        # If expense_id is provided, link receipt to expense
        if expense_id:
            expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
            if not expense:
                os.remove(file_path)  # Clean up file
                return jsonify({'error': 'Expense not found'}), 404
            
            # Check if receipt already exists for this expense
            existing_receipt = Receipt.query.filter_by(expense_id=expense_id).first()
            if existing_receipt:
                # Update existing receipt
                existing_receipt.image_path = file_path
                existing_receipt.ocr_data = ocr_data
                receipt = existing_receipt
            else:
                # Create new receipt
                receipt = Receipt(
                    expense_id=expense_id,
                    image_path=file_path,
                    ocr_data=ocr_data
                )
                db.session.add(receipt)
        else:
            # Create receipt without expense link (can be linked later)
            receipt = Receipt(
                expense_id=None,  # Will be set when expense is created
                image_path=file_path,
                ocr_data=ocr_data
            )
            db.session.add(receipt)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Receipt uploaded and processed successfully',
            'receipt': receipt.to_dict(),
            'ocr_data': ocr_data
        }), 200
    
    except Exception as e:
        # Clean up file on error
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.rollback()
        return jsonify({'error': f'Failed to process receipt: {str(e)}'}), 500


@receipts_blueprint.route('/<int:receipt_id>', methods=['GET'])
@login_required
def get_receipt(receipt_id):
    """Get receipt information"""
    receipt = Receipt.query.get_or_404(receipt_id)
    
    # Verify expense belongs to current user
    if receipt.expense and receipt.expense.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    return jsonify(receipt.to_dict()), 200


@receipts_blueprint.route('/expense/<int:expense_id>', methods=['GET'])
@login_required
def get_receipt_by_expense(expense_id):
    """Get receipt for a specific expense"""
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
    
    if not expense:
        return jsonify({'error': 'Expense not found'}), 404
    
    if not expense.receipt:
        return jsonify({'error': 'No receipt found for this expense'}), 404
    
    return jsonify(expense.receipt.to_dict()), 200


@receipts_blueprint.route('/process', methods=['POST'])
@login_required
def process_receipt():
    """Process receipt image and return OCR data without saving"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only JPEG, PNG, and GIF are allowed'}), 400
    
    # Save temporarily
    file_ext = file.filename.rsplit('.', 1)[1].lower()
    temp_filename = f"temp_{uuid.uuid4()}.{file_ext}"
    temp_path = os.path.join('uploads', temp_filename)
    file.save(temp_path)
    
    try:
        # Process receipt with OCR
        ocr_data = process_receipt_image(temp_path)
        
        return jsonify({
            'message': 'Receipt processed successfully',
            'ocr_data': ocr_data
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Failed to process receipt: {str(e)}'}), 500
    finally:
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
