"""
Script to run the evaluation suite and generate metrics.
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from evaluation.evaluator import EvaluationSuite, TestDataset


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Run evaluation suite')
    parser.add_argument('--real-only', action='store_true', help='Run only real product prompts')
    parser.add_argument('--edge-only', action='store_true', help='Run only edge case prompts')
    parser.add_argument('--limit', type=int, help='Limit number of tests')
    parser.add_argument('--output', default='evaluation_results.json', help='Output file path')
    
    args = parser.parse_args()
    
    # Get API key
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)
    
    # Initialize evaluator
    suite = EvaluationSuite(api_key)
    
    # Determine which tests to run
    categories = []
    if args.real_only:
        categories = ["Project Management", "E-commerce Marketplace", "Social Network", 
                     "Fitness & Health", "Analytics Platform", "Blogging Platform", 
                     "Real Estate", "EdTech", "Food Delivery", "Automation/No-code"]
    elif args.edge_only:
        categories = ["Minimal/Vague", "Over-specified/Unrealistic", "Scope Creep",
                     "Conflicting Domains", "Complex Authorization", "Empty Prompt",
                     "Ambiguous ML Requirements", "Unrealistic Non-functional Requirements",
                     "Intentionally Vague & Contradictory", "Circular Dependencies"]
    
    # Run tests
    print("Starting evaluation suite...")
    print(f"API Key: {api_key[:20]}...")
    
    results = suite.run_tests(max_tests=args.limit, categories=categories if categories else None)
    
    # Generate report
    suite.print_report()
    
    # Save results
    suite.save_results(args.output)
    print(f"\nDetailed results saved to {args.output}")


if __name__ == '__main__':
    main()
