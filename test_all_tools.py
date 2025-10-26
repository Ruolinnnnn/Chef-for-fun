#!/usr/bin/env python3
"""
Comprehensive test script for all LLM tools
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

def test_image_analysis():
    """Test image analysis tool"""
    print("🧪 Testing Image Analysis")
    print("-" * 30)
    
    try:
        from llm.tool_registry import analyze_pantry_image
        
        # Use the actual uploaded image
        test_image_path = "data/uploads/a2d9e0b6-91d1-4ea6-9828-8d6afe931ebb/1acc9f0dc8f5b4361c130ff87a1145ec.jpg"
        
        result = analyze_pantry_image(test_image_path, "Test image analysis")
        print(f"✅ Image analysis successful")
        print(f"📊 Found {len(result.get('ingredients', []))} ingredients")
        print(f"🎯 Confidence: {result.get('confidence', 0):.2f}")
        return True
        
    except Exception as e:
        print(f"❌ Image analysis failed: {e}")
        return False

def test_recipe_generation():
    """Test recipe generation tool"""
    print("\n🧪 Testing Recipe Generation")
    print("-" * 30)
    
    try:
        from llm.tool_registry import generate_recipes
        
        result = generate_recipes(
            ingredients=["tomato", "cheese", "bread", "eggs"],
            dietary_restrictions=[],
            max_prep_time=30,
            max_budget=10.0,
            cuisine_preference="any",
            servings_needed=2,
            num_recipes=1
        )
        
        print(f"✅ Recipe generation successful")
        print(f"📊 Generated {len(result.get('recipes', []))} recipes")
        if result.get('recipes'):
            recipe = result['recipes'][0]
            print(f"🍳 Recipe: {recipe.get('name', 'Unknown')}")
        return True
        
    except Exception as e:
        print(f"❌ Recipe generation failed: {e}")
        return False

def test_compatibility_analysis():
    """Test ingredient compatibility analysis"""
    print("\n🧪 Testing Compatibility Analysis")
    print("-" * 30)
    
    try:
        from llm.tool_registry import analyze_ingredient_compatibility
        
        result = analyze_ingredient_compatibility(
            ingredients=["tomato", "cheese", "basil"]
        )
        
        print(f"✅ Compatibility analysis successful")
        print(f"📊 Found {len(result.get('compatibilities', []))} compatibility pairs")
        print(f"🎯 Overall harmony: {result.get('overall_harmony', 0):.2f}")
        return True
        
    except Exception as e:
        print(f"❌ Compatibility analysis failed: {e}")
        return False

def test_cost_estimation():
    """Test ingredient cost estimation"""
    print("\n🧪 Testing Cost Estimation")
    print("-" * 30)
    
    try:
        from llm.tool_registry import estimate_ingredient_costs
        
        result = estimate_ingredient_costs(
            ingredients=["tomato", "cheese", "bread"],
            budget_limit=15.0
        )
        
        print(f"✅ Cost estimation successful")
        print(f"💰 Total cost: ${result.get('total_estimated_cost', 0):.2f}")
        print(f"📊 Budget status: {result.get('budget_status', 'unknown')}")
        return True
        
    except Exception as e:
        print(f"❌ Cost estimation failed: {e}")
        return False

def test_recipe_critique():
    """Test recipe critique tool"""
    print("\n🧪 Testing Recipe Critique")
    print("-" * 30)
    
    try:
        from llm.tool_registry import critique_recipe
        
        sample_recipe = {
            "name": "Simple Scrambled Eggs",
            "ingredients": [
                {"name": "eggs", "quantity": "2 large", "available": True},
                {"name": "butter", "quantity": "1 tbsp", "available": True}
            ],
            "instructions": [
                "Beat eggs in a bowl",
                "Heat butter in pan",
                "Add eggs and scramble"
            ],
            "prep_time_minutes": 5,
            "servings": 1
        }
        
        result = critique_recipe(
            recipe=sample_recipe,
            available_ingredients=["eggs", "butter"]
        )
        
        print(f"✅ Recipe critique successful")
        print(f"📊 Overall score: {result.get('overall_score', 0):.1f}/10")
        print(f"✅ Approved: {result.get('approved', False)}")
        return True
        
    except Exception as e:
        print(f"❌ Recipe critique failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🔧 Smart Chef Assistant - Comprehensive Tool Test")
    print("=" * 60)
    
    tests = [
        ("Image Analysis", test_image_analysis),
        ("Recipe Generation", test_recipe_generation),
        ("Compatibility Analysis", test_compatibility_analysis),
        ("Cost Estimation", test_cost_estimation),
        ("Recipe Critique", test_recipe_critique)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = 0
    total = len(tests)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<25} {status}")
        if result:
            passed += 1
    
    print("-" * 60)
    print(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tools are working perfectly!")
        print("🚀 Your Smart Chef Assistant is ready for production!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed.")
        print("🔧 Please check the errors above for debugging.")

if __name__ == "__main__":
    main()
