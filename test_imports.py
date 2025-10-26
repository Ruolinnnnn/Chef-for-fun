#!/usr/bin/env python3
"""
Quick import test for Smart Chef Assistant
"""

import sys
import warnings
from pathlib import Path

# Suppress warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)

# Add app directory to path
sys.path.insert(0, str(Path("app").absolute()))

def test_imports():
    """Test all critical imports"""
    print("Testing imports...")
    
    try:
        # Core imports
        from core.state import PantryState
        print("✓ Core state imported")
        
        from core.json_schemas import DietaryRestriction
        print("✓ JSON schemas imported")
        
        # LLM imports
        from llm.client import LLMClient
        print("✓ LLM client imported")
        
        # Utils imports
        from utils.session import session_manager
        print("✓ Session manager imported")
        
        from utils.logging_config import get_agent_logger
        print("✓ Logging config imported")
        
        # Agent imports (these might have warnings)
        from agents.pantry_agent import PantryAgent
        print("✓ Pantry agent imported")
        
        from agents.recipe_agent import RecipeAgent
        print("✓ Recipe agent imported")
        
        from agents.critic_agent import CriticAgent
        print("✓ Critic agent imported")
        
        from agents.orchestrator import ChefOrchestrator
        print("✓ Orchestrator imported")
        
        print("\n🎉 All imports successful!")
        return True
        
    except Exception as e:
        print(f"\n❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_basic_functionality():
    """Test basic functionality"""
    print("\nTesting basic functionality...")
    
    try:
        from core.state import PantryState
        
        # Test state creation
        state = PantryState(session_id="test-123")
        print("✓ State creation successful")
        
        # Test adding ingredients
        state.additional_ingredients = ["tomato", "cheese", "bread"]
        print("✓ Ingredient addition successful")
        
        print("\n🎉 Basic functionality test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Functionality test failed: {e}")
        return False

if __name__ == "__main__":
    print("Smart Chef Assistant - Import Test")
    print("=" * 40)
    
    success = test_imports()
    if success:
        success = test_basic_functionality()
    
    if success:
        print("\n✅ All tests passed! The system is ready.")
    else:
        print("\n❌ Tests failed. Please check the errors above.")
        sys.exit(1)
