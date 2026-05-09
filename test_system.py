"""
Quick test script to validate the AI Code Generation Platform is working correctly.
Run this after starting the backend server to ensure all components work.
"""

import sys
import os
import json
import time
import subprocess
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

def check_api_server(host="localhost", port=8000):
    """Check if API server is running."""
    import socket
    try:
        socket.create_connection((host, port), timeout=2)
        print("✓ API server is running on port 8000")
        return True
    except (socket.timeout, ConnectionRefusedError):
        print("✗ API server is NOT running on port 8000")
        print(f"  Start it with: python -m uvicorn app.main:app --reload")
        return False

def check_api_key():
    """Check if ANTHROPIC_API_KEY is set."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if api_key:
        print(f"✓ ANTHROPIC_API_KEY is set ({api_key[:20]}...)")
        return True
    else:
        print("✗ ANTHROPIC_API_KEY is NOT set")
        print("  Set it with: export ANTHROPIC_API_KEY='your-key-here'")
        return False

def test_import():
    """Test that all modules can be imported."""
    try:
        from app.stages.pipeline import CodeGenerationPipeline
        from app.validation.validator import SchemaValidator, SchemaRepair
        from app.schemas.models import GeneratedConfig, UserIntent
        print("✓ All Python modules can be imported")
        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False

def test_json_repair():
    """Test JSON repair functionality."""
    from app.validation.validator import SchemaRepair
    
    invalid_json = '{app_name: "Test", type: "crm"}'
    success, repaired = SchemaRepair.repair_json(invalid_json)
    
    if success:
        data = json.loads(repaired)
        print(f"✓ JSON repair works (fixed: {invalid_json})")
        return True
    else:
        print(f"✗ JSON repair failed")
        return False

def test_schema_validation():
    """Test schema validation."""
    from app.validation.validator import SchemaValidator
    from app.schemas.models import (
        GeneratedConfig, UserIntent, SystemDesign, UISchema, 
        APISchema, DatabaseSchema, AuthConfig, UIPage, APIEndpoint, 
        HTTPMethod, FieldType, AccessLevel
    )
    
    # Create minimal valid config
    intent = UserIntent(
        raw_prompt="Test",
        app_type="Test",
        primary_features=["test"]
    )
    
    design = SystemDesign(
        app_name="Test",
        description="Test",
        entities=[]
    )
    
    ui_schema = UISchema(pages=[
        UIPage(id="test", name="Test", path="/test")
    ])
    
    api_schema = APISchema(endpoints=[
        APIEndpoint(
            id="test",
            path="/test",
            method=HTTPMethod.GET,
            name="Test",
            required_role=AccessLevel.PUBLIC
        )
    ])
    
    db_schema = DatabaseSchema(tables=[])
    
    auth_config = AuthConfig()
    
    config = GeneratedConfig(
        generation_id="test",
        intent=intent,
        system_design=design,
        ui_schema=ui_schema,
        api_schema=api_schema,
        database_schema=db_schema,
        auth_config=auth_config
    )
    
    validator = SchemaValidator()
    result = validator.validate_full_config(config)
    
    print(f"✓ Schema validation works (found {len(result.issues)} issues)")
    return True

def test_api_health():
    """Test API health endpoint."""
    import requests
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✓ API /health endpoint works")
            return True
        else:
            print(f"✗ API health check returned {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ API health check failed: {e}")
        return False

def test_api_endpoints():
    """Test API endpoints."""
    import requests
    try:
        # Test /api/examples
        response = requests.get("http://localhost:8000/api/examples", timeout=5)
        if response.status_code == 200:
            examples = response.json()
            print(f"✓ API /api/examples works ({len(examples.get('examples', []))} examples)")
        else:
            print(f"✗ /api/examples returned {response.status_code}")
            return False
        
        # Test /api/schema
        response = requests.get("http://localhost:8000/api/schema", timeout=5)
        if response.status_code == 200:
            schema = response.json()
            print(f"✓ API /api/schema works")
        else:
            print(f"✗ /api/schema returned {response.status_code}")
            return False
        
        return True
    except Exception as e:
        print(f"✗ API endpoint test failed: {e}")
        return False

def test_generation(prompt="Build a simple todo app"):
    """Test actual generation through API."""
    import requests
    try:
        payload = {
            "prompt": prompt,
            "max_retries": 1
        }
        
        print(f"\n🔄 Testing generation with prompt: '{prompt[:50]}...'")
        start = time.time()
        
        response = requests.post(
            "http://localhost:8000/api/generate",
            json=payload,
            timeout=60
        )
        
        duration = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                config = data.get("config", {})
                print(f"\n✓ Generation succeeded in {duration:.2f}s")
                print(f"  - Generation ID: {data.get('generation_id')}")
                print(f"  - Stages: {', '.join(data.get('metadata', {}).get('stages_executed', []))}")
                print(f"  - Pages: {len(config.get('ui_schema', {}).get('pages', []))}")
                print(f"  - Endpoints: {len(config.get('api_schema', {}).get('endpoints', []))}")
                print(f"  - Tables: {len(config.get('database_schema', {}).get('tables', []))}")
                print(f"  - Entities: {len(config.get('system_design', {}).get('entities', []))}")
                return True
            else:
                print(f"\n✗ Generation failed: {data.get('error')}")
                return False
        else:
            print(f"\n✗ Generation request returned {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            return False
            
    except requests.Timeout:
        print(f"\n✗ Generation timeout (>60s)")
        return False
    except Exception as e:
        print(f"\n✗ Generation test failed: {e}")
        return False

def print_header(text):
    """Print a formatted header."""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def main():
    """Run all tests."""
    
    print_header("AI Code Generation Platform - System Test")
    
    # Check prerequisites
    print_header("Checking Prerequisites")
    
    tests = [
        ("API Key Set", check_api_key),
        ("API Server Running", lambda: check_api_server()),
        ("Python Modules", test_import),
    ]
    
    results = []
    for name, test in tests:
        print(f"\nTesting: {name}...")
        try:
            passed = test()
            results.append((name, passed))
        except Exception as e:
            print(f"✗ {name} failed: {e}")
            results.append((name, False))
    
    if not all(r[1] for r in results):
        print_header("Setup Incomplete")
        print("\nPlease fix the issues above before continuing.")
        print("\nChecklist:")
        print("  [ ] Set ANTHROPIC_API_KEY environment variable")
        print("  [ ] Start backend server: python -m uvicorn app.main:app --reload")
        print("  [ ] Install dependencies: pip install -r requirements.txt")
        return False
    
    # Test core functionality
    print_header("Testing Core Functionality")
    
    functionality_tests = [
        ("JSON Repair Engine", test_json_repair),
        ("Schema Validation", test_schema_validation),
        ("API Health Check", test_api_health),
        ("API Endpoints", test_api_endpoints),
    ]
    
    for name, test in functionality_tests:
        print(f"\n{name}...")
        try:
            passed = test()
            results.append((name, passed))
        except Exception as e:
            print(f"✗ {name} failed: {e}")
            results.append((name, False))
    
    # Test generation
    print_header("Testing Generation Pipeline")
    
    passed_generation = test_generation("Build a simple todo app with tasks and categories")
    results.append(("Generation Pipeline", passed_generation))
    
    # Summary
    print_header("Test Summary")
    
    passed = sum(1 for _, p in results if p)
    total = len(results)
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {name}")
    
    if passed == total:
        print_header("All Tests Passed!")
        print("\n✨ System is ready to use!")
        print("\nNext steps:")
        print("  1. Open frontend/index.html in your browser")
        print("  2. Try generating configurations")
        print("  3. View API docs: http://localhost:8000/docs")
        print("  4. Run evaluation: python -m evaluation.run_evaluation")
        return True
    else:
        print_header("Some Tests Failed")
        print(f"\n{total - passed} test(s) failed. Please review the errors above.")
        return False

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
