"""
Pydantic schemas for structured LLM tool inputs and outputs.
All LLM tools must return JSON conforming to these schemas.
"""

from typing import List, Dict, Optional, Union
from pydantic import BaseModel, Field
from enum import Enum


class DietaryRestriction(str, Enum):
    """Supported dietary restrictions"""
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    GLUTEN_FREE = "gluten_free"
    DAIRY_FREE = "dairy_free"
    NUT_FREE = "nut_free"
    LOW_CARB = "low_carb"
    KETO = "keto"
    HALAL = "halal"
    KOSHER = "kosher"


class Ingredient(BaseModel):
    """Single ingredient with metadata"""
    name: str = Field(description="Ingredient name")
    quantity: Optional[str] = Field(default=None, description="Estimated quantity if visible")
    freshness: Optional[str] = Field(default=None, description="Freshness assessment: fresh/ok/expired")
    category: Optional[str] = Field(default=None, description="Food category: protein/vegetable/dairy/etc")


class IngredientRecognitionResult(BaseModel):
    """Result from pantry image analysis"""
    ingredients: List[Ingredient] = Field(description="List of identified ingredients")
    confidence: float = Field(ge=0.0, le=1.0, description="Overall confidence score")
    notes: Optional[str] = Field(default=None, description="Additional observations")


class NutritionInfo(BaseModel):
    """Nutritional information per serving"""
    calories: Optional[int] = Field(default=None, description="Calories per serving")
    protein_g: Optional[float] = Field(default=None, description="Protein in grams")
    carbs_g: Optional[float] = Field(default=None, description="Carbohydrates in grams")
    fat_g: Optional[float] = Field(default=None, description="Fat in grams")
    fiber_g: Optional[float] = Field(default=None, description="Fiber in grams")
    sodium_mg: Optional[float] = Field(default=None, description="Sodium in milligrams")


class RecipeIngredient(BaseModel):
    """Single ingredient in a recipe"""
    name: str = Field(description="Ingredient name")
    quantity: str = Field(description="Quantity needed (e.g., '1 cup', '2 tbsp')")
    available: bool = Field(description="Whether ingredient is available")


class Recipe(BaseModel):
    """Complete recipe with all details"""
    name: str = Field(description="Recipe name")
    description: str = Field(description="Brief recipe description")
    servings: int = Field(ge=1, description="Number of servings")
    prep_time_minutes: int = Field(ge=0, description="Preparation time in minutes")
    cook_time_minutes: int = Field(ge=0, description="Cooking time in minutes")
    total_time_minutes: int = Field(ge=0, description="Total time in minutes")
    
    ingredients: List[RecipeIngredient] = Field(description="List of ingredients with quantities")
    instructions: List[str] = Field(description="Step-by-step cooking instructions")
    
    difficulty: str = Field(description="Difficulty level: easy/medium/hard")
    cuisine_type: Optional[str] = Field(default=None, description="Cuisine type if applicable")
    
    nutrition: Optional[NutritionInfo] = Field(default=None, description="Nutritional information")
    additional_ingredients_needed: List[str] = Field(default=[], description="Ingredients to purchase")
    estimated_cost: Optional[float] = Field(default=None, description="Estimated cost for additional ingredients")
    tags: List[str] = Field(default=[], description="Recipe tags and categories")


class RecipeGenerationRequest(BaseModel):
    """Input for recipe generation"""
    available_ingredients: List[str] = Field(description="Available ingredients")
    dietary_restrictions: List[DietaryRestriction] = Field(default=[], description="Dietary restrictions")
    max_prep_time: Optional[int] = Field(default=None, description="Maximum prep time in minutes")
    max_budget: Optional[float] = Field(default=None, description="Maximum budget for additional ingredients")
    cuisine_preference: Optional[str] = Field(default=None, description="Preferred cuisine type")
    servings_needed: int = Field(default=4, ge=1, description="Number of servings needed")


class RecipeGenerationResult(BaseModel):
    """Result from recipe generation"""
    recipes: List[Recipe] = Field(description="Generated recipe options")
    total_estimated_cost: Optional[float] = Field(default=None, description="Total estimated cost for additional ingredients")
    notes: Optional[str] = Field(default=None, description="Additional recommendations")


class IngredientCompatibility(BaseModel):
    """Compatibility analysis between ingredients"""
    ingredient_a: str = Field(description="First ingredient")
    ingredient_b: str = Field(description="Second ingredient")
    compatibility_score: float = Field(ge=0.0, le=1.0, description="Compatibility score")
    reasoning: str = Field(description="Explanation of compatibility")


class CompatibilityAnalysisResult(BaseModel):
    """Result from ingredient compatibility analysis"""
    compatibilities: List[IngredientCompatibility] = Field(description="Pairwise compatibility scores")
    overall_harmony: float = Field(ge=0.0, le=1.0, description="Overall ingredient harmony score")
    recommendations: List[str] = Field(default=[], description="Cooking recommendations")


class CostEstimate(BaseModel):
    """Cost estimation for ingredients"""
    ingredient: str = Field(description="Ingredient name")
    estimated_price: float = Field(ge=0.0, description="Estimated price in local currency")
    unit: str = Field(description="Price unit (per kg, per piece, etc.)")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in price estimate")


class CostAnalysisResult(BaseModel):
    """Result from cost analysis"""
    estimates: List[CostEstimate] = Field(description="Individual ingredient cost estimates")
    total_estimated_cost: float = Field(ge=0.0, description="Total estimated cost")
    budget_status: str = Field(description="within_budget/over_budget/unknown")
    cost_saving_tips: List[str] = Field(default=[], description="Tips to reduce costs")


class RecipeCritique(BaseModel):
    """Critique of a generated recipe"""
    overall_score: float = Field(ge=0.0, le=10.0, description="Overall recipe score out of 10")
    
    # Individual aspect scores
    ingredient_utilization: float = Field(ge=0.0, le=10.0, description="How well available ingredients are used")
    nutritional_balance: float = Field(ge=0.0, le=10.0, description="Nutritional balance score")
    feasibility: float = Field(ge=0.0, le=10.0, description="Feasibility given constraints")
    flavor_harmony: float = Field(ge=0.0, le=10.0, description="Expected flavor combination")
    
    strengths: List[str] = Field(description="Recipe strengths")
    weaknesses: List[str] = Field(description="Areas for improvement")
    suggestions: List[str] = Field(description="Specific improvement suggestions")
    
    approved: bool = Field(description="Whether recipe meets quality standards")


class SessionState(BaseModel):
    """Current session state for persistence"""
    session_id: str = Field(description="Unique session identifier")
    timestamp: str = Field(description="Last update timestamp")
    
    # User inputs
    uploaded_images: List[str] = Field(default=[], description="Paths to uploaded images")
    additional_ingredients: List[str] = Field(default=[], description="User-added ingredients")
    dietary_restrictions: List[DietaryRestriction] = Field(default=[], description="User dietary restrictions")
    budget_limit: Optional[float] = Field(default=None, description="Budget constraint")
    
    # Processing results
    recognized_ingredients: Optional[IngredientRecognitionResult] = Field(default=None)
    generated_recipes: Optional[RecipeGenerationResult] = Field(default=None)
    recipe_critiques: Dict[str, RecipeCritique] = Field(default={}, description="Critiques by recipe name")
    
    # Processing status
    processing_stage: str = Field(default="initial", description="Current processing stage")
    error_messages: List[str] = Field(default=[], description="Any error messages")
