#!/usr/bin/env python3
"""
Test script for object access fixes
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

def test_recipe_object_access():
    """Test Recipe object access patterns"""
    print("🧪 Testing Recipe Object Access")
    print("-" * 30)
    
    try:
        from core.json_schemas import Recipe, RecipeIngredient, NutritionInfo
        
        # Create a sample Recipe object
        recipe = Recipe(
            name="Test Recipe",
            description="A test recipe",
            servings=2,
            prep_time_minutes=15,
            cook_time_minutes=20,
            total_time_minutes=35,
            ingredients=[
                RecipeIngredient(name="eggs", quantity="2 large", available=True),
                RecipeIngredient(name="butter", quantity="1 tbsp", available=True)
            ],
            instructions=["Beat eggs", "Cook in butter"],
            difficulty="easy",
            additional_ingredients_needed=[],
            estimated_cost=5.0,
            tags=["quick", "breakfast"]
        )
        
        # Test attribute access (correct way)
        print(f"✅ Recipe name: {recipe.name}")
        print(f"✅ Prep time: {recipe.prep_time_minutes}")
        print(f"✅ Additional ingredients: {recipe.additional_ingredients_needed}")
        
        # Test model_dump (for dict conversion)
        recipe_dict = recipe.model_dump()
        print(f"✅ Dict conversion: {recipe_dict['name']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Recipe object test failed: {e}")
        return False

def test_critique_object_access():
    """Test RecipeCritique object access patterns"""
    print("\n🧪 Testing RecipeCritique Object Access")
    print("-" * 30)
    
    try:
        from core.json_schemas import RecipeCritique
        
        # Create a sample RecipeCritique object
        critique = RecipeCritique(
            overall_score=8.5,
            ingredient_utilization=9.0,
            nutritional_balance=8.0,
            feasibility=8.5,
            flavor_harmony=9.0,
            strengths=["Good use of ingredients", "Easy to make"],
            weaknesses=["Could use more seasoning"],
            suggestions=["Add herbs for flavor"],
            approved=True
        )
        
        # Test attribute access (correct way)
        print(f"✅ Overall score: {critique.overall_score}")
        print(f"✅ Approved: {critique.approved}")
        print(f"✅ Strengths: {len(critique.strengths)} items")
        
        # Test model_dump (for dict conversion)
        critique_dict = critique.model_dump()
        print(f"✅ Dict conversion: approved = {critique_dict['approved']}")
        
        return True
        
    except Exception as e:
        print(f"❌ RecipeCritique object test failed: {e}")
        return False

def test_generation_result_access():
    """Test RecipeGenerationResult object access patterns"""
    print("\n🧪 Testing RecipeGenerationResult Object Access")
    print("-" * 30)
    
    try:
        from core.json_schemas import RecipeGenerationResult, Recipe, RecipeIngredient
        
        # Create a sample recipe
        recipe = Recipe(
            name="Test Recipe",
            description="A test recipe",
            servings=2,
            prep_time_minutes=15,
            cook_time_minutes=20,
            total_time_minutes=35,
            ingredients=[
                RecipeIngredient(name="eggs", quantity="2 large", available=True)
            ],
            instructions=["Beat eggs", "Cook"],
            difficulty="easy",
            additional_ingredients_needed=["salt", "pepper"],
            estimated_cost=3.0,
            tags=["quick"]
        )
        
        # Create RecipeGenerationResult
        result = RecipeGenerationResult(
            recipes=[recipe],
            total_estimated_cost=3.0,
            notes="Simple recipe"
        )
        
        # Test access patterns
        print(f"✅ Number of recipes: {len(result.recipes)}")
        print(f"✅ Total cost: {result.total_estimated_cost}")
        
        # Test accessing additional ingredients from recipes
        all_additional = []
        for recipe in result.recipes:
            all_additional.extend(recipe.additional_ingredients_needed)
        print(f"✅ Additional ingredients: {all_additional}")
        
        return True
        
    except Exception as e:
        print(f"❌ RecipeGenerationResult object test failed: {e}")
        return False

def main():
    """Run all object access tests"""
    print("🔧 Smart Chef Assistant - Object Access Test")
    print("=" * 50)
    
    tests = [
        ("Recipe Object Access", test_recipe_object_access),
        ("RecipeCritique Object Access", test_critique_object_access),
        ("RecipeGenerationResult Access", test_generation_result_access)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(tests)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<30} {status}")
        if result:
            passed += 1
    
    print("-" * 50)
    print(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All object access patterns are working!")
        print("🚀 The Pydantic object fixes should resolve the runtime errors!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed.")
        print("🔧 Please check the errors above.")

if __name__ == "__main__":
    main()
