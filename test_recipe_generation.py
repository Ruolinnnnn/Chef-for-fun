#!/usr/bin/env python3
"""
Test script for recipe generation functionality
"""

import sys
import warnings
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Suppress warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)

# Add app directory to path
sys.path.insert(0, str(Path("app").absolute()))

def test_recipe_generation():
    """Test the recipe generation tool"""
    print("🧪 Testing Recipe Generation Tool")
    print("=" * 40)
    
    try:
        # Import required modules
        from llm.tool_registry import generate_recipes
        
        print("✅ Modules imported successfully")
        
        # Test with sample ingredients
        test_ingredients = ["tomato", "cheese", "bread", "eggs", "milk"]
        
        print(f"🔍 Testing recipe generation with ingredients: {test_ingredients}")
        
        try:
            result = generate_recipes(
                ingredients=test_ingredients,
                dietary_restrictions=[],
                max_prep_time=30,
                max_budget=10.0,
                cuisine_preference="any",
                servings_needed=2,
                num_recipes=2
            )
            print(f"✅ Recipe generation successful!")
            print(f"📊 Generated {len(result.get('recipes', []))} recipes")
            
            # Print recipe names
            for i, recipe in enumerate(result.get('recipes', []), 1):
                print(f"  {i}. {recipe.get('name', 'Unnamed Recipe')}")
            
            return True
            
        except Exception as e:
            print(f"❌ Recipe generation failed: {e}")
            
            # Check if it's a JSON parsing error
            if "Invalid JSON response" in str(e):
                print("🔍 This is a JSON parsing error - the fix should help")
                return False
            else:
                print(f"❓ Different error type: {e}")
                return False
        
    except Exception as e:
        print(f"❌ Test setup failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_llm_text_generation():
    """Test basic LLM text generation with JSON mode"""
    print("\n🧪 Testing LLM Text Generation (JSON Mode)")
    print("=" * 40)
    
    try:
        from llm.client import LLMClient
        
        # Initialize client
        client = LLMClient()
        print("✅ LLM Client initialized")
        
        # Test structured response generation
        try:
            response = client.generate_structured_response(
                prompt="Create a simple recipe for scrambled eggs. Include name, ingredients, and instructions.",
                system_prompt="You are a chef. Respond with valid JSON only.",
                schema_class=None  # No schema validation for this test
            )
            print(f"✅ Structured response generation successful!")
            print(f"📊 Response type: {type(response)}")
            print(f"📝 Response keys: {list(response.keys()) if isinstance(response, dict) else 'Not a dict'}")
            return True
            
        except Exception as e:
            print(f"❌ Structured response generation failed: {e}")
            return False
            
    except Exception as e:
        print(f"❌ LLM client test failed: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Smart Chef Assistant - Recipe Generation Test")
    print("=" * 50)
    
    # Test basic LLM functionality first
    llm_test_passed = test_llm_text_generation()
    
    # Test recipe generation
    recipe_test_passed = test_recipe_generation()
    
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS")
    print("=" * 50)
    print(f"LLM Text Generation: {'✅ PASS' if llm_test_passed else '❌ FAIL'}")
    print(f"Recipe Generation: {'✅ PASS' if recipe_test_passed else '❌ FAIL'}")
    
    if llm_test_passed and recipe_test_passed:
        print("\n🎉 All tests passed! Recipe generation is working.")
    else:
        print("\n⚠️  Some tests failed. The JSON parsing fixes should resolve this.")
