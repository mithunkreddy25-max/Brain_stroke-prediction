from flask import Flask, render_template, request, jsonify, send_from_directory
import pandas as pd
import joblib
import os
import numpy as np

app = Flask(__name__)

# Load the model - use absolute path relative to this script
script_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(script_dir, "model.joblib")
stroke_model = joblib.load(model_path)

# Helper function for prediction
def predict_input(single_input):
    # Ensure all required columns are present in the correct order
    required_cols = ['gender', 'age', 'hypertension', 'heart_disease', 'ever_married', 
                     'work_type', 'Residence_type', 'avg_glucose_level', 'bmi', 'smoking_status']
    
    # Create DataFrame with all required columns
    input_df = pd.DataFrame([single_input])
    
    # Ensure columns are in the right order
    input_df = input_df[required_cols]
    
    encoded_cols, numeric_cols = stroke_model["encoded_cols"], stroke_model["numeric_cols"]
    preprocessor = stroke_model["preprocessor"]
    
    # Transform categorical columns - this adds encoded columns directly to the dataframe
    # The preprocessor returns a numpy array that we assign to the encoded columns
    transformed = preprocessor.transform(input_df)
    
    # Convert to array if sparse matrix
    if hasattr(transformed, 'toarray'):
        transformed = transformed.toarray()
    elif hasattr(transformed, 'todense'):
        transformed = transformed.todense()
    
    # Assign transformed columns to the dataframe (matching notebook approach)
    input_df[encoded_cols] = transformed
    
    # Select features in the correct order
    X = input_df[numeric_cols + encoded_cols]
    
    # Try to get probability first, then use threshold
    model = stroke_model['model']
    if hasattr(model, 'predict_proba'):
        probabilities = model.predict_proba(X)
        # Get probability of class 1 (stroke)
        prob_stroke = probabilities[0][1]
        # Use threshold of 0.5 (can be adjusted)
        prediction = 1 if prob_stroke >= 0.5 else 0
        return np.array([prediction]), prob_stroke
    else:
        # Fallback to regular predict
        prediction = model.predict(X)
        return prediction, None

# Helper function to process form data
def process_form_data(data):
    """Process form data from either form submission or JSON request"""
    # Gender: capitalize first letter (Male, Female, Other)
    gender = data.get("gender", "").capitalize()
    age = int(data.get("age", 0))
    hypertension = int(data.get("hypertension", 0))
    heart_disease = int(data.get("heart_disease", 0))
    # Ever married: capitalize first letter (Yes, No)
    ever_married = data.get("ever_married", "").capitalize()
    work_type = data.get("work_type", "")
    # Residence type: capitalize first letter (Urban, Rural)
    residence_type = data.get("residence_type", "").capitalize()
    avg_glucose_level = float(data.get("avg_glucose_level", 0))
    bmi = float(data.get("bmi", 0))
    # Smoking status: handle special case for "Unknown" (capitalized), others lowercase
    smoking_status_raw = data.get("smoking_status", "").lower()
    if smoking_status_raw == "unknown":
        smoking_status = "Unknown"
    else:
        smoking_status = smoking_status_raw

    # Map work type
    work_type_mapping = {
        "Government job": "Govt_job",
        "Children": "children",
        "Never Worked": "Never_worked",
        "Private": "Private",
        "Self-employed": "Self-employed",
    }

    single_input = {
        "gender": gender,
        "age": age,
        "hypertension": hypertension,
        "heart_disease": heart_disease,
        "ever_married": ever_married,
        "work_type": work_type_mapping.get(work_type, work_type),
        "Residence_type": residence_type,
        "avg_glucose_level": avg_glucose_level,
        "bmi": bmi,
        "smoking_status": smoking_status,
    }
    
    return single_input

# API endpoint for JSON predictions
@app.route("/api/predict", methods=["POST"])
def api_predict():
    try:
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        single_input = process_form_data(data)
        prediction, probability = predict_input(single_input)
        result = "Likely" if prediction[0] == 1 else "Not Likely"
        
        # Debug: print prediction value (remove in production)
        print(f"Prediction value: {prediction[0]}, Result: {result}")
        if probability is not None:
            print(f"Probability of stroke: {probability:.4f}")
        print(f"Input data: {single_input}")
        
        response = {
            "success": True,
            "result": result,
            "prediction": int(prediction[0]),
            "processed_input": single_input
        }
        
        if probability is not None:
            response["probability"] = float(probability)
            response["probability_percent"] = round(float(probability) * 100, 2)
        
        return jsonify(response)
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error in prediction: {error_trace}")
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": error_trace
        }), 400

# Serve frontend files
@app.route("/")
def serve_frontend():
    # Get the project root directory (parent of "project data")
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend_path = os.path.join(project_root, "frontend")
    return send_from_directory(frontend_path, "index.html")

@app.route("/<path:filename>")
def serve_frontend_files(filename):
    # Don't serve files for API routes
    if filename.startswith("api/"):
        return jsonify({"error": "Not found"}), 404
    
    # Get the project root directory (parent of "project data")
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend_path = os.path.join(project_root, "frontend")
    
    # Only serve allowed file types
    allowed_extensions = ['.html', '.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico']
    if not any(filename.lower().endswith(ext) for ext in allowed_extensions):
        return jsonify({"error": "File type not allowed"}), 403
    
    return send_from_directory(frontend_path, filename)

# Dashboard statistics endpoint
@app.route("/api/dashboard", methods=["GET"])
def dashboard_stats():
    """Get dashboard statistics from entire training data"""
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        train_path = os.path.join(script_dir, "train.csv")
        
        if not os.path.exists(train_path):
            return jsonify({
                "success": False,
                "error": "train.csv not found"
            }), 404
        
        # Read training data (no filtering)
        train_df = pd.read_csv(train_path)
        
        # Calculate statistics from entire dataset
        total_cases = len(train_df)
        stroke_cases = int(train_df['stroke'].sum())
        no_stroke_cases = total_cases - stroke_cases
        stroke_rate = round((stroke_cases / total_cases * 100), 2) if total_cases > 0 else 0
        
        # Calculate averages
        avg_age = round(train_df['age'].mean(), 1) if total_cases > 0 else 0
        avg_bmi = round(train_df['bmi'].mean(), 1) if total_cases > 0 else 0
        avg_glucose = round(train_df['avg_glucose_level'].mean(), 1) if total_cases > 0 else 0
        hypertension_rate = round((train_df['hypertension'].sum() / total_cases * 100), 2) if total_cases > 0 else 0
        heart_disease_rate = round((train_df['heart_disease'].sum() / total_cases * 100), 2) if total_cases > 0 else 0
        
        # Additional statistics
        min_age = int(train_df['age'].min()) if total_cases > 0 else 0
        max_age = int(train_df['age'].max()) if total_cases > 0 else 0
        
        # Gender distribution
        gender_counts = train_df['gender'].value_counts().to_dict()
        
        # Work type distribution
        work_type_counts = train_df['work_type'].value_counts().to_dict()
        
        # Smoking status distribution
        smoking_counts = train_df['smoking_status'].value_counts().to_dict()
        
        return jsonify({
            "success": True,
            "statistics": {
                "total_cases": int(total_cases),
                "stroke_cases": stroke_cases,
                "no_stroke_cases": no_stroke_cases,
                "stroke_rate": stroke_rate,
                "avg_age": avg_age,
                "min_age": min_age,
                "max_age": max_age,
                "avg_bmi": avg_bmi,
                "avg_glucose": avg_glucose,
                "hypertension_rate": hypertension_rate,
                "heart_disease_rate": heart_disease_rate,
                "gender_distribution": gender_counts,
                "work_type_distribution": work_type_counts,
                "smoking_distribution": smoking_counts
            }
        })
    except Exception as e:
        import traceback
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 400

# Validation endpoint to test against submission.csv
@app.route("/api/validate", methods=["GET"])
def validate_predictions():
    """Test predictions against test.csv and submission.csv"""
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        test_path = os.path.join(script_dir, "test.csv")
        submission_path = os.path.join(script_dir, "submission.csv")
        
        if not os.path.exists(test_path) or not os.path.exists(submission_path):
            return jsonify({
                "success": False,
                "error": "test.csv or submission.csv not found"
            }), 404
        
        # Read test data and submission
        test_df = pd.read_csv(test_path)
        submission_df = pd.read_csv(submission_path)
        
        # Test first 10 rows
        test_rows = test_df.head(10)
        results = []
        
        for idx, row in test_rows.iterrows():
            single_input = {
                "gender": row["gender"],
                "age": int(row["age"]),
                "hypertension": int(row["hypertension"]),
                "heart_disease": int(row["heart_disease"]),
                "ever_married": row["ever_married"],
                "work_type": row["work_type"],
                "Residence_type": row["Residence_type"],
                "avg_glucose_level": float(row["avg_glucose_level"]),
                "bmi": float(row["bmi"]),
                "smoking_status": row["smoking_status"],
            }
            
            prediction, probability = predict_input(single_input)
            expected = int(submission_df.iloc[idx, 0]) if idx < len(submission_df) else None
            
            results.append({
                "row": int(idx),
                "predicted": int(prediction[0]),
                "expected": expected,
                "match": int(prediction[0]) == expected if expected is not None else None,
                "probability": float(probability) if probability is not None else None
            })
        
        return jsonify({
            "success": True,
            "results": results,
            "summary": {
                "total_tested": len(results),
                "matches": sum(1 for r in results if r["match"] is True),
                "mismatches": sum(1 for r in results if r["match"] is False)
            }
        })
    except Exception as e:
        import traceback
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 400

# Legacy template-based routes (for backward compatibility)
@app.route("/template", methods=["GET", "POST"])
def template_index():
    if request.method == "POST":
        single_input = process_form_data(request.form.to_dict())
        prediction, _ = predict_input(single_input)
        result = "Likely" if prediction[0] == 1 else "Not Likely"
        return render_template("result.html", result=result)
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
