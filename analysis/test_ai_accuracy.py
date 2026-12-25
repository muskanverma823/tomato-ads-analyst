
import time

from app.semantic_layer.sql_generator import generate_sql
from app.semantic_layer.query_executor import execute_read_only_query


TEST_QUESTIONS = [
    {"question": "What is the total number of delivered orders?", "expected": 766975, "tolerance": 0},
    {"question": "What is the total delivered GMV?", "expected": 440228493, "tolerance": 1},
    {"question": "What is the total ad spend?", "expected": 7774394.02, "tolerance": 0.01},
    {"question": "What is the average order value?", "expected": 573.9802379477819, "tolerance": 0.01},
    {"question": "How many restaurants are running Boost campaigns?", "expected": 411, "tolerance": 0},
    {"question": "How many ad clicks were recorded?", "expected": 804876, "tolerance": 0},
    {"question": "How many total ad impressions were recorded?", "expected": 35090638, "tolerance": 0},
    {"question": "How many viewable ad impressions were recorded?", "expected": 22838649, "tolerance": 0},
    {"question": "What is the click through rate using viewable impressions?", "expected": 3.5242, "tolerance": 0.01},
    {"question": "What is the click through rate using total impressions?", "expected": 2.2937, "tolerance": 0.01},
    {"question": "What is the total attributed revenue?", "expected": 29440017, "tolerance": 100},
    {"question": "What is the sales ROAS?", "expected": 3.7868, "tolerance": 0.01},
    {"question": "What is the average cost per ad click?", "expected": 9.66, "tolerance": 0.02},
    {"question": "How many cancelled orders are there?", "expected": 32060, "tolerance": 0},
    {"question": "How many payment failed orders are there?", "expected": 12900, "tolerance": 0},
    {"question": "What percentage of orders were delivered?", "expected": 94.46, "tolerance": 0.02},
    {"question": "Which city had the highest click through rate using total impressions?", "expected": "Ahmedabad", "tolerance": 0},
    {"question": "Which restaurant had the highest ad spend?", "expected": "RCHE093", "tolerance": 0},
    {"question": "What was the delivered GMV in week 20 of 2026?", "expected": 16600390, "tolerance": 10},
    {"question": "What was the delivered GMV in week 21 of 2026?", "expected": 16482236, "tolerance": 10},
]


def generate_sql_with_retry(question, max_attempts=3):
    for attempt in range(max_attempts):
        try:
            return generate_sql(question)

        except Exception as error:
            message = str(error).upper()

            temporary_error = any(
                term in message
                for term in [
                    "503", "429", "UNAVAILABLE",
                    "RESOURCE_EXHAUSTED", "HIGH DEMAND",
                    "RATE LIMIT"
                ]
            )

            if not temporary_error:
                raise

            if attempt == max_attempts - 1:
                raise RuntimeError(
                    f"API_TEMPORARY_ERROR: {error}"
                )

            wait_time = 35 if "429" in message else 10 * (attempt + 1)
            print(f"Temporary API error. Retrying in {wait_time}s...")
            time.sleep(wait_time)


def run_tests():
    passed = 0
    failed = 0
    api_errors = 0

    print("\n========== AI ACCURACY TEST ==========\n")

    for index, test in enumerate(TEST_QUESTIONS, start=1):
        question = test["question"]
        expected = test["expected"]

        try:
            generated = generate_sql_with_retry(question)

            if generated.get("status") != "ok":
                raise ValueError("Agent did not generate SQL")

            result = execute_read_only_query(generated["sql"])

            if not result["rows"]:
                raise ValueError("Query returned no results")

            actual = next(iter(result["rows"][0].values()))

            if isinstance(expected, (int, float)):
                success = (
                    isinstance(actual, (int, float))
                    and abs(float(actual) - expected) <= test["tolerance"]
                )
            else:
                success = str(actual).strip().lower() == expected.lower()

            if success:
                passed += 1
            else:
                failed += 1

            print(f"Test {index}: {question}")
            print(f"Expected: {expected}")
            print(f"Actual: {actual}")
            print("Result:", "PASS" if success else "FAIL")
            print("SQL:", result["sql"])
            print("-" * 60)

        except Exception as error:
            if "API_TEMPORARY_ERROR" in str(error):
                api_errors += 1
                print(f"Test {index}: API ERROR - {error}")
            else:
                failed += 1
                print(f"Test {index}: FAIL - {error}")

            print("-" * 60)

    total = len(TEST_QUESTIONS)
    valid_tests = total - api_errors

    print("\n========== FINAL REPORT ==========")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"API Errors: {api_errors}")
    print(f"Total Questions: {total}")

    if valid_tests > 0:
        print(f"SQL Accuracy: {passed / valid_tests * 100:.2f}%")
    else:
        print("SQL Accuracy: N/A")


if __name__ == "__main__":
    run_tests()
