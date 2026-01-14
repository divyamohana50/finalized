import os
import pandas as pd
from src.generator import generate_questions_from_examples
from src.bot import get_enquiry_bot
from src.run_evaluation import run_accuracy_test


def run_project_pipeline():
    spec_path = "data/openapi_spec.json"
    test_data_path = "data/evaluation_data.csv"

    # --- PHASE 1: GENERATION (field-level) ---
    print("🚀 Phase 1: Generating Evaluation Dataset from Spec (examples)...")
    # Use example-based generation so we have Expected_Field values
    test_df = generate_questions_from_examples(spec_path)
    if test_df.empty:
        print("No example-based questions found in spec; falling back to operation-level questions.")
        from src.generator import generate_questions_from_spec
        test_df = generate_questions_from_spec(spec_path)
    test_df.to_csv(test_data_path, index=False)

    # --- PHASE 2 + 3: Initialize bot and run field-level evaluation ---
    print("🤖 Initializing Enquiry Bot and running evaluation...")
    metrics = run_accuracy_test(data_path=test_data_path, spec_path=spec_path)

    print("\n" + "="*30)
    print(f"FINAL EVALUATION REPORT")
    print(f"Total Test Cases: {len(test_df)}")
    print(f"Endpoint Accuracy: {metrics['endpoint_accuracy']:.2f}%")
    print(f"Field Extraction Accuracy: {metrics['field_accuracy']:.2f}%")
    print("="*30)


if __name__ == "__main__":
    run_project_pipeline()