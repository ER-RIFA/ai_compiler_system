"""
Evaluation framework for the code generation system.
Tracks performance across test cases and generates metrics.
"""

import json
import time
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import statistics

from app.stages.pipeline import CodeGenerationPipeline
from app.schemas.models import GeneratedConfig


@dataclass
class TestResult:
    """Result of a single generation test."""
    test_id: str
    category: str
    prompt: str
    success: bool
    duration_seconds: float
    generation_id: str
    config: Dict[str, Any] = None
    error: str = None
    validation_issues: int = 0
    stages_executed: List[str] = None
    retry_count: int = 0
    
    def to_dict(self):
        return asdict(self)


class TestDataset:
    """Collection of test cases."""
    
    @staticmethod
    def get_real_product_prompts() -> List[Tuple[str, str]]:
        """
        10 real-world product prompts.
        Returns list of (prompt, description) tuples.
        """
        return [
            (
                "Build a project management tool where teams can create projects, assign tasks to team members, "
                "set deadlines, and track progress with status updates. Include activity feed and real-time notifications.",
                "Project Management"
            ),
            (
                "Create an online marketplace platform where sellers can list products in multiple categories, "
                "buyers can browse and purchase items with shopping cart and checkout, leave reviews and ratings, "
                "and both parties can message each other. Include admin dashboard for moderation.",
                "E-commerce Marketplace"
            ),
            (
                "Build a social media application with user profiles, ability to post text and images, "
                "comment on posts, like/react, follow other users, see feed from followed users, "
                "and receive notifications for interactions.",
                "Social Network"
            ),
            (
                "Create a fitness tracking application where users can log workouts, meals, and weight measurements. "
                "Provide progress tracking with charts and graphs. Include exercise library with instructions. "
                "Allow users to set goals and get personalized recommendations.",
                "Fitness & Health"
            ),
            (
                "Build a SaaS analytics dashboard where users can connect data sources, create custom reports, "
                "visualize data with interactive charts, set up automated alerts, share reports with team members, "
                "and export data in multiple formats.",
                "Analytics Platform"
            ),
            (
                "Create a content management system for blogs where users can create, edit, publish articles, "
                "organize posts by categories and tags, manage comments, track page views and engagement analytics, "
                "and customize website appearance.",
                "Blogging Platform"
            ),
            (
                "Build a real estate listing platform where agents can post property listings with photos and descriptions, "
                "buyers can search and filter by location, price, features, schedule viewings, and save favorites. "
                "Include map integration and mortgage calculator.",
                "Real Estate"
            ),
            (
                "Create an online learning platform where instructors can create courses with video lessons and quizzes, "
                "students can enroll, track progress, and earn certificates. Include community discussion boards and "
                "student performance analytics for instructors.",
                "EdTech"
            ),
            (
                "Build a restaurant management system for taking online orders, managing menu items and pricing, "
                "tracking order status and delivery, managing delivery personnel, handling payments, and generating sales reports.",
                "Food Delivery"
            ),
            (
                "Create a task automation platform where users can create workflows with if-then conditions, "
                "integrate with external APIs, schedule recurring tasks, monitor execution, and get notifications on failures.",
                "Automation/No-code"
            ),
        ]
    
    @staticmethod
    def get_edge_case_prompts() -> List[Tuple[str, str]]:
        """
        10 edge case prompts testing system robustness.
        Returns list of (prompt, description) tuples.
        """
        return [
            (
                "Build app",
                "Minimal/Vague"
            ),
            (
                "I need a system that is simultaneously a CRM, e-commerce platform, and social network with blockchain integration, "
                "AI-powered recommendations, real-time collaborative editing, and quantum encryption.",
                "Over-specified/Unrealistic"
            ),
            (
                "Build a todo app that manages tasks but also handles user profiles, payments, analytics, "
                "complex permissions, approval workflows, and integrations with external services.",
                "Scope Creep"
            ),
            (
                "Create a system for managing hospital patients but also needs weather forecasting, cryptocurrency tracking, "
                "game development, and artificial intelligence capabilities.",
                "Conflicting Domains"
            ),
            (
                "Build an admin dashboard with extremely granular permissions where every user can have custom roles with "
                "overlapping capabilities, inheritance, and conditional permissions based on time of day, location, and department.",
                "Complex Authorization"
            ),
            (
                "",
                "Empty Prompt"
            ),
            (
                "Build something that learns from user behavior, predicts future actions, and automatically adjusts itself. "
                "The system must be self-healing and require zero human intervention.",
                "Ambiguous ML Requirements"
            ),
            (
                "Create a scalable system that handles millions of concurrent users with zero latency, infinite storage, "
                "and processes petabytes of data in real-time.",
                "Unrealistic Non-functional Requirements"
            ),
            (
                "Build an app with users, but also entities, but also maybe data, or possibly something else. "
                "Definitely needs authentication, or maybe not. Should work on mobile and desktop and smartwatch.",
                "Intentionally Vague & Contradictory"
            ),
            (
                "System A connects to System B which connects to System C which connects back to System A. "
                "Also create roles where admin reports to user, user reports to admin.",
                "Circular Dependencies"
            ),
        ]


class EvaluationSuite:
    """Run evaluations and track metrics."""
    
    def __init__(self, api_key: str):
        self.pipeline = CodeGenerationPipeline(api_key)
        self.results: List[TestResult] = []
    
    def run_tests(self, max_tests: int = None, categories: List[str] = None) -> List[TestResult]:
        """Run all test cases and collect results."""
        
        all_prompts = (
            TestDataset.get_real_product_prompts() +
            TestDataset.get_edge_case_prompts()
        )
        
        # Filter by category if specified
        if categories:
            all_prompts = [(p, c) for p, c in all_prompts if c in categories]
        
        # Limit number of tests
        if max_tests:
            all_prompts = all_prompts[:max_tests]
        
        self.results = []
        
        for idx, (prompt, category) in enumerate(all_prompts, 1):
            print(f"\n[Test {idx}/{len(all_prompts)}] {category}")
            print(f"Prompt: {prompt[:100]}...")
            
            result = self._run_single_test(
                test_id=f"test_{idx:02d}",
                category=category,
                prompt=prompt
            )
            
            self.results.append(result)
            
            # Print result summary
            status = "✓" if result.success else "✗"
            print(f"{status} Duration: {result.duration_seconds:.2f}s | "
                  f"Stages: {len(result.stages_executed)} | "
                  f"Issues: {result.validation_issues}")
        
        return self.results
    
    def _run_single_test(self, test_id: str, category: str, prompt: str) -> TestResult:
        """Run a single test case."""
        
        start_time = time.time()
        
        try:
            config, metadata = self.pipeline.generate(prompt, max_retries=2)
            
            duration = time.time() - start_time
            
            return TestResult(
                test_id=test_id,
                category=category,
                prompt=prompt,
                success=True,
                duration_seconds=duration,
                generation_id=metadata['generation_id'],
                config=config.model_dump(mode='json'),
                validation_issues=metadata.get('validation_issues_found', 0),
                stages_executed=metadata.get('stages_executed', []),
                retry_count=metadata.get('retries', 0)
            )
        
        except Exception as e:
            duration = time.time() - start_time
            
            return TestResult(
                test_id=test_id,
                category=category,
                prompt=prompt,
                success=False,
                duration_seconds=duration,
                generation_id="",
                error=str(e),
                retry_count=0
            )
    
    def generate_metrics(self) -> Dict[str, Any]:
        """Generate evaluation metrics from results."""
        
        if not self.results:
            return {}
        
        successful = [r for r in self.results if r.success]
        failed = [r for r in self.results if not r.success]
        
        metrics = {
            "summary": {
                "total_tests": len(self.results),
                "successful": len(successful),
                "failed": len(failed),
                "success_rate": len(successful) / len(self.results) * 100 if self.results else 0,
            },
            "performance": {
                "avg_duration_seconds": statistics.mean([r.duration_seconds for r in self.results]),
                "median_duration_seconds": statistics.median([r.duration_seconds for r in self.results]),
                "min_duration_seconds": min([r.duration_seconds for r in self.results]),
                "max_duration_seconds": max([r.duration_seconds for r in self.results]),
            },
            "quality": {
                "avg_validation_issues": statistics.mean([r.validation_issues for r in successful]),
                "avg_stages_executed": statistics.mean([len(r.stages_executed) for r in successful]),
                "avg_retries": statistics.mean([r.retry_count for r in successful]),
            },
            "by_category": self._metrics_by_category(),
            "failure_analysis": self._failure_analysis(failed),
        }
        
        return metrics
    
    def _metrics_by_category(self) -> Dict[str, Dict[str, Any]]:
        """Break down metrics by test category."""
        
        categories = {}
        
        for result in self.results:
            if result.category not in categories:
                categories[result.category] = []
            categories[result.category].append(result)
        
        by_category = {}
        for category, results in categories.items():
            successful = [r for r in results if r.success]
            by_category[category] = {
                "total": len(results),
                "successful": len(successful),
                "success_rate": len(successful) / len(results) * 100 if results else 0,
                "avg_duration": statistics.mean([r.duration_seconds for r in results]),
            }
        
        return by_category
    
    def _failure_analysis(self, failed_results: List[TestResult]) -> Dict[str, Any]:
        """Analyze failure patterns."""
        
        if not failed_results:
            return {"total_failures": 0}
        
        error_types = {}
        for result in failed_results:
            error_type = type(result.error).__name__ if result.error else "Unknown"
            if error_type not in error_types:
                error_types[error_type] = []
            error_types[error_type].append(result.test_id)
        
        return {
            "total_failures": len(failed_results),
            "error_types": error_types,
            "failure_rate": len(failed_results) / (len(self.results)) * 100,
        }
    
    def save_results(self, filepath: str) -> None:
        """Save test results to JSON file."""
        
        metrics = self.generate_metrics()
        
        output = {
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics,
            "individual_results": [r.to_dict() for r in self.results],
        }
        
        with open(filepath, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\nResults saved to {filepath}")
    
    def print_report(self) -> None:
        """Print a formatted evaluation report."""
        
        metrics = self.generate_metrics()
        
        print("\n" + "="*80)
        print("EVALUATION REPORT")
        print("="*80)
        
        print("\n📊 SUMMARY")
        print(f"  Total Tests: {metrics['summary']['total_tests']}")
        print(f"  Successful: {metrics['summary']['successful']}")
        print(f"  Failed: {metrics['summary']['failed']}")
        print(f"  Success Rate: {metrics['summary']['success_rate']:.1f}%")
        
        print("\n⏱️  PERFORMANCE")
        print(f"  Average Duration: {metrics['performance']['avg_duration_seconds']:.2f}s")
        print(f"  Median Duration: {metrics['performance']['median_duration_seconds']:.2f}s")
        print(f"  Min Duration: {metrics['performance']['min_duration_seconds']:.2f}s")
        print(f"  Max Duration: {metrics['performance']['max_duration_seconds']:.2f}s")
        
        print("\n✅ QUALITY")
        print(f"  Avg Validation Issues: {metrics['quality']['avg_validation_issues']:.1f}")
        print(f"  Avg Stages Executed: {metrics['quality']['avg_stages_executed']:.1f}")
        print(f"  Avg Retries: {metrics['quality']['avg_retries']:.1f}")
        
        print("\n📈 BY CATEGORY")
        for category, stats in metrics['by_category'].items():
            print(f"  {category}:")
            print(f"    - Success Rate: {stats['success_rate']:.1f}%")
            print(f"    - Avg Duration: {stats['avg_duration']:.2f}s")
        
        print("\n❌ FAILURES")
        if metrics['failure_analysis']['total_failures'] > 0:
            print(f"  Total Failures: {metrics['failure_analysis']['total_failures']}")
            print(f"  Failure Rate: {metrics['failure_analysis']['failure_rate']:.1f}%")
            for error_type, tests in metrics['failure_analysis']['error_types'].items():
                print(f"    - {error_type}: {len(tests)} tests")
        else:
            print("  No failures!")
        
        print("\n" + "="*80)
