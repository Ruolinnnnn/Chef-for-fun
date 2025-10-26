#!/usr/bin/env python3
"""
Simple system test to verify the Smart Chef Assistant setup.
"""

import os
import sys
import traceback
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables before importing app modules
load_dotenv()

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    
    try:
        # Test core imports
        from app.core.state import PantryState, StateManager
        from app.core.json_schemas import DietaryRestriction, Recipe
        print("✓ Core modules imported successfully")
        
        # Test agent imports
        from app.agents.pantry_agent import PantryAgent
        from app.agents.recipe_agent import RecipeAgent
        from app.agents.critic_agent import CriticAgent
        from app.agents.orchestrator import ChefOrchestrator
        print("✓ Agent modules imported successfully")
        
        # Test LLM imports
        from app.llm.client import LLMClient
        from app.llm.tool_registry import tool_registry
        print("✓ LLM modules imported successfully")
        
        # Test utility imports
        from app.utils.session import session_manager
        from app.utils.io import image_processor, file_manager
        print("✓ Utility modules imported successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Import failed: {e}")
        traceback.print_exc()
        return False

def test_environment():
    """Test environment configuration"""
    print("\nTesting environment...")
    
    # Check .env file
    if not os.path.exists('.env'):
        print("✗ .env file not found")
        return False
    
    print("✓ .env file exists")
    
    # Check required environment variables
    required_vars = ['OPENAI_API_KEY', 'OPENAI_API_BASE']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"✗ Missing environment variables: {missing_vars}")
        return False
    
    print("✓ Required environment variables set")
    return True

def test_directories():
    """Test that required directories exist or can be created"""
    print("\nTesting directories...")
    
    required_dirs = ['data', 'data/sessions', 'data/cache', 'data/logs']
    
    for dir_path in required_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        if os.path.exists(dir_path):
            print(f"✓ Directory exists: {dir_path}")
        else:
            print(f"✗ Failed to create directory: {dir_path}")
            return False
    
    return True

def test_basic_functionality():
    """Test basic system functionality"""
    print("\nTesting basic functionality...")
    
    try:
        # Test state creation
        from app.core.state import PantryState
        state = PantryState(session_id="test-session")
        print("✓ PantryState creation successful")
        
        # Test state manager
        from app.core.state import StateManager
        state_manager = StateManager()
        saved = state_manager.save_state(state)
        if saved:
            print("✓ State persistence successful")
        else:
            print("✗ State persistence failed")
            return False
        
        # Test session manager
        from app.utils.session import session_manager
        session_id = session_manager.create_session()
        if session_id:
            print("✓ Session creation successful")
        else:
            print("✗ Session creation failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        traceback.print_exc()
        return False

def test_llm_client():
    """Test LLM client initialization"""
    print("\nTesting LLM client...")
    
    try:
        from app.llm.client import LLMClient
        client = LLMClient()
        print("✓ LLM client initialization successful")
        return True
        
    except Exception as e:
        print(f"✗ LLM client test failed: {e}")
        print("Note: This may fail if API credentials are invalid")
        return False

def main():
    """Run all tests"""
    print("Smart Chef Assistant System Test")
    print("=" * 40)
    
    # Add app directory to Python path
    sys.path.insert(0, str(Path(__file__).parent))
    
    tests = [
        ("Import Test", test_imports),
        ("Environment Test", test_environment),
        ("Directory Test", test_directories),
        ("Basic Functionality Test", test_basic_functionality),
        ("LLM Client Test", test_llm_client)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}")
        print("-" * len(test_name))
        
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 40)
    print("TEST SUMMARY")
    print("=" * 40)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! The system is ready to use.")
        print("Run 'start_chef.bat' (Windows) or './start_chef.sh' (Linux/Mac) to start the application.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please check the issues above.")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
