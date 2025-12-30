"""
ML-based expense categorization using scikit-learn.
Trains a model on user's historical expenses to predict categories.
"""
import pickle
import os
import re
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import numpy as np

MODELS_DIR = 'ml_models'
os.makedirs(MODELS_DIR, exist_ok=True)


def get_model_path(user_id):
    """Get path to user's ML model"""
    return os.path.join(MODELS_DIR, f'user_{user_id}_model.pkl')


def extract_features(text):
    """Extract features from merchant/description text"""
    if not text:
        return ""
    
    # Normalize text
    text = text.lower()
    
    # Extract keywords (common merchant patterns)
    keywords = []
    
    # Common merchant patterns
    patterns = {
        'restaurant': ['restaurant', 'cafe', 'diner', 'pizza', 'burger', 'food', 'eat', 'dining'],
        'transport': ['uber', 'lyft', 'taxi', 'gas', 'fuel', 'parking', 'metro', 'bus', 'train'],
        'shopping': ['store', 'shop', 'mall', 'amazon', 'walmart', 'target', 'retail'],
        'bills': ['electric', 'water', 'internet', 'phone', 'utility', 'bill', 'payment'],
        'entertainment': ['movie', 'cinema', 'theater', 'netflix', 'spotify', 'game', 'entertainment'],
        'healthcare': ['pharmacy', 'drug', 'doctor', 'hospital', 'medical', 'health'],
        'education': ['school', 'university', 'book', 'course', 'education', 'tuition']
    }
    
    for category, words in patterns.items():
        if any(word in text for word in words):
            keywords.append(category)
    
    # Add original text for TF-IDF
    return text + " " + " ".join(keywords)


def train_model(user_id, expenses):
    """
    Train a categorization model for a user based on their expenses.
    
    Args:
        user_id: User ID
        expenses: List of expense dicts with 'merchant', 'description', 'category_id'
    
    Returns:
        Trained model pipeline
    """
    if len(expenses) < 5:
        # Not enough data to train
        return None
    
    # Prepare training data
    texts = []
    labels = []
    
    for expense in expenses:
        merchant = expense.get('merchant', '') or ''
        description = expense.get('description', '') or ''
        combined_text = f"{merchant} {description}".strip()
        
        if combined_text:
            texts.append(extract_features(combined_text))
            labels.append(expense['category_id'])
    
    if len(set(labels)) < 2:
        # Need at least 2 different categories
        return None
    
    # Train model
    model = Pipeline([
        ('tfidf', TfidfVectorizer(max_features=100, ngram_range=(1, 2))),
        ('classifier', MultinomialNB(alpha=1.0))
    ])
    
    try:
        model.fit(texts, labels)
        
        # Save model
        model_path = get_model_path(user_id)
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
        
        return model
    except Exception as e:
        print(f"Error training model: {e}")
        return None


def predict_category(user_id, merchant, description, db_session=None, Expense=None, Category=None):
    """
    Predict category for a new expense.
    
    Args:
        user_id: User ID
        merchant: Merchant name
        description: Expense description
        db_session: Optional database session (to auto-train if needed)
        Expense: Optional Expense model class (to auto-train if needed)
        Category: Optional Category model class (to auto-train if needed)
    
    Returns:
        Predicted category_id and confidence score, or None if model doesn't exist
    """
    model_path = get_model_path(user_id)
    
    # If model doesn't exist but we have DB access, try to train it
    if not os.path.exists(model_path) and db_session and Expense:
        try:
            expense_count = db_session.query(Expense).filter_by(user_id=user_id).count()
            if expense_count >= 5:
                # User has enough data, train the model now
                retrain_user_model(user_id, db_session, Expense, Category)
        except Exception as e:
            print(f"Auto-training failed: {e}")
    
    if not os.path.exists(model_path):
        return None
    
    try:
        # Load model
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        
        # Prepare text
        combined_text = f"{merchant or ''} {description or ''}".strip()
        if not combined_text:
            return None
        
        text_features = extract_features(combined_text)
        
        # Predict
        predicted_category = model.predict([text_features])[0]
        probabilities = model.predict_proba([text_features])[0]
        confidence = max(probabilities)
        
        # Only return prediction if confidence is reasonable
        if confidence > 0.3:  # 30% minimum confidence
            return {
                'category_id': int(predicted_category),
                'confidence': float(confidence)
            }
        
        return None
    except Exception as e:
        print(f"Error predicting category: {e}")
        return None


def retrain_user_model(user_id, db_session, Expense, Category):
    """
    Retrain model for a user with their latest expenses.
    Called periodically or when user has enough new expenses.
    """
    # Get user's expenses
    expenses = db_session.query(Expense).filter_by(user_id=user_id).all()
    
    if len(expenses) < 5:
        return False
    
    # Prepare data
    expense_data = []
    for expense in expenses:
        expense_data.append({
            'merchant': expense.merchant,
            'description': expense.description,
            'category_id': expense.category_id
        })
    
    # Train model
    model = train_model(user_id, expense_data)
    return model is not None

