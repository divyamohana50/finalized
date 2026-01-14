import json
import csv
from pathlib import Path
import pandas as pd
from src.generator import generate_questions_from_examples
from src.bot import get_enquiry_bot


def run(spec_path: str = 'data/openapi_spec.json', out_csv: str = 'data/evaluation_data.csv', results_csv: str = 'data/evaluation_results.csv'):
    print('Generating questions from spec examples...')
    df = generate_questions_from_examples(spec_path)
    if df.empty:
        print('No example-based questions generated. Exiting.')
        return

    df.to_csv(out_csv, index=False)
    print(f'Wrote {len(df)} questions to {out_csv}')

    print('Initializing bot...')
    bot = get_enquiry_bot(spec_path)

    results = []
    correct = 0

    for _, row in df.iterrows():
        q = row['Question']
        target = row['Target_Endpoint']
        expected_field = row.get('Expected_Field')

        resp = bot.invoke(q)
        used = resp.get('used_endpoint')
        extracted = resp.get('extracted') or {}

        match = False
        # match by endpoint
        if used == target:
            match = True
        # match by extracted field path
        elif extracted and extracted.get('field') and expected_field:
            if extracted.get('field') == expected_field:
                match = True

        results.append({
            'Question': q,
            'Target_Endpoint': target,
            'Expected_Field': expected_field,
            'Used_Endpoint': used,
            'Extracted_Field': extracted.get('field') if extracted else None,
            'Extracted_Value': extracted.get('value') if extracted else None,
            'Match': match
        })

        if match:
            correct += 1

    res_df = pd.DataFrame(results)
    res_df.to_csv(results_csv, index=False)

    total = len(df)
    accuracy = (correct / total) * 100 if total > 0 else 0.0
    print(f'Total: {total}, Correct: {correct}, Accuracy: {accuracy:.2f}%')

    # per-endpoint accuracy
    per = res_df.groupby('Target_Endpoint')['Match'].agg(['sum', 'count'])
    per['accuracy'] = per['sum'] / per['count']
    print('\nPer-endpoint accuracy:')
    print(per)

    print(f'Results written to {results_csv}')


if __name__ == '__main__':
    run()
