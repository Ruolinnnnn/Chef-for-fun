"""
Tool registration system for AutoGen agents.
Registers function metadata without exposing implementation details.
"""

import json
from typing import Dict, Any, List, Callable, Optional
from functools import wraps
from loguru import logger

from core.json_schemas import (
    IngredientRecognitionResult,
    RecipeGenerationResult,
    CompatibilityAnalysisResult,
    CostAnalysisResult,
    RecipeCritique
)
from core.prompts import (
    INGREDIENT_RECOGNITION_SYSTEM,
    INGREDIENT_RECOGNITION_USER_TEMPLATE,
    RECIPE_GENERATION_SYSTEM,
    RECIPE_GENERATION_USER_TEMPLATE,
    COMPATIBILITY_ANALYSIS_SYSTEM,
    COMPATIBILITY_ANALYSIS_USER_TEMPLATE,
    COST_ANALYSIS_SYSTEM,
    COST_ANALYSIS_USER_TEMPLATE,
    RECIPE_CRITIQUE_SYSTEM,
    RECIPE_CRITIQUE_USER_TEMPLATE
)
from .client import LLMClient


class ToolRegistry:
    """
    Registry for LLM-based tools with metadata-only registration.
    Tools are registered with their function signatures and descriptions.
    """
    
    def __init__(self):
        self.tools = {}
        self._llm_client = None
        logger.info("Tool registry initialized")
    
    @property
    def llm_client(self):
        """Lazy initialization of LLM client"""
        if self._llm_client is None:
            self._llm_client = LLMClient()
        return self._llm_client
    
    def register_tool(self, name: str, description: str, parameters: Dict[str, Any]):
        """
        Register a tool with metadata only.
        
        Args:
            name: Tool name
            description: Tool description
            parameters: JSON Schema for parameters
        """
        self.tools[name] = {
            "name": name,
            "description": description,
            "parameters": parameters
        }
        logger.info(f"Registered tool: {name}")
    
    def get_tool_metadata(self, name: str) -> Optional[Dict[str, Any]]:
        """Get tool metadata by name"""
        return self.tools.get(name)
    
    def list_tools(self) -> List[str]:
        """List all registered tool names"""
        return list(self.tools.keys())
    
    def get_all_tools_metadata(self) -> List[Dict[str, Any]]:
        """Get metadata for all registered tools"""
        return list(self.tools.values())


# Global tool registry instance
tool_registry = ToolRegistry()


def register_llm_tool(name: str, description: str, parameters: Dict[str, Any]):
    """
    Decorator to register LLM tools with metadata.
    
    Args:
        name: Tool name
        description: Tool description  
        parameters: JSON Schema for parameters
    """
    def decorator(func: Callable) -> Callable:
        tool_registry.register_tool(name, description, parameters)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger.debug(f"Executing tool: {name}")
            try:
                result = func(*args, **kwargs)
                logger.debug(f"Tool {name} completed successfully")
                return result
            except Exception as e:
                logger.error(f"Tool {name} failed: {e}")
                raise
        
        return wrapper
    return decorator


# Tool implementations using LLM client
@register_llm_tool(
    name="analyze_pantry_image",
    description="Analyze refrigerator or pantry images to identify available ingredients",
    parameters={
        "type": "object",
        "properties": {
            "image_path": {
                "type": "string",
                "description": "Path to the image file to analyze"
            },
            "additional_context": {
                "type": "string", 
                "description": "Additional context about the image (optional)"
            }
        },
        "required": ["image_path"]
    }
)
def analyze_pantry_image(image_path: str, additional_context: str = "") -> Dict[str, Any]:
    """
    Analyze pantry/refrigerator image to identify ingredients.
    
    Args:
        image_path: Path to image file
        additional_context: Additional context about the image
        
    Returns:
        IngredientRecognitionResult as dictionary
    """
    prompt = INGREDIENT_RECOGNITION_USER_TEMPLATE
    if additional_context:
        prompt += f"\n\nAdditional context: {additional_context}"
    
    result = tool_registry.llm_client.analyze_image_structured(
        image_path=image_path,
        prompt=prompt,
        system_prompt=INGREDIENT_RECOGNITION_SYSTEM,
        schema_class=IngredientRecognitionResult
    )
    
    return result


@register_llm_tool(
    name="generate_recipes",
    description="Generate recipe options based on available ingredients and constraints",
    parameters={
        "type": "object",
        "properties": {
            "ingredients": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of available ingredients"
            },
            "dietary_restrictions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of dietary restrictions"
            },
            "max_prep_time": {
                "type": "integer",
                "description": "Maximum preparation time in minutes"
            },
            "max_budget": {
                "type": "number",
                "description": "Maximum budget for additional ingredients"
            },
            "cuisine_preference": {
                "type": "string",
                "description": "Preferred cuisine type"
            },
            "servings_needed": {
                "type": "integer",
                "description": "Number of servings needed"
            },
            "num_recipes": {
                "type": "integer",
                "description": "Number of recipe options to generate"
            }
        },
        "required": ["ingredients"]
    }
)
def generate_recipes(ingredients: List[str], dietary_restrictions: List[str] = None,
                    max_prep_time: int = None, max_budget: float = None,
                    cuisine_preference: str = None, servings_needed: int = 4,
                    num_recipes: int = 3) -> Dict[str, Any]:
    """
    Generate recipe options based on available ingredients.
    
    Args:
        ingredients: Available ingredients
        dietary_restrictions: Dietary restrictions
        max_prep_time: Maximum prep time in minutes
        max_budget: Maximum budget for additional ingredients
        cuisine_preference: Preferred cuisine
        servings_needed: Number of servings
        num_recipes: Number of recipes to generate
        
    Returns:
        RecipeGenerationResult as dictionary
    """
    prompt = RECIPE_GENERATION_USER_TEMPLATE.format(
        num_recipes=num_recipes,
        ingredients=", ".join(ingredients),
        dietary_restrictions=", ".join(dietary_restrictions or []) or "None",
        max_prep_time=max_prep_time or "No limit",
        max_budget=max_budget or "No limit",
        cuisine_preference=cuisine_preference or "Any",
        servings_needed=servings_needed
    )
    
    result = tool_registry.llm_client.generate_structured_response(
        prompt=prompt,
        system_prompt=RECIPE_GENERATION_SYSTEM,
        schema_class=RecipeGenerationResult
    )
    
    return result


@register_llm_tool(
    name="analyze_ingredient_compatibility",
    description="Analyze compatibility between ingredients for cooking together",
    parameters={
        "type": "object",
        "properties": {
            "ingredients": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of ingredients to analyze for compatibility"
            }
        },
        "required": ["ingredients"]
    }
)
def analyze_ingredient_compatibility(ingredients: List[str]) -> Dict[str, Any]:
    """
    Analyze compatibility between ingredients.
    
    Args:
        ingredients: List of ingredients to analyze
        
    Returns:
        CompatibilityAnalysisResult as dictionary
    """
    prompt = COMPATIBILITY_ANALYSIS_USER_TEMPLATE.format(
        ingredients=", ".join(ingredients)
    )
    
    result = tool_registry.llm_client.generate_structured_response(
        prompt=prompt,
        system_prompt=COMPATIBILITY_ANALYSIS_SYSTEM,
        schema_class=CompatibilityAnalysisResult
    )
    
    return result


@register_llm_tool(
    name="estimate_ingredient_costs",
    description="Estimate costs for purchasing ingredients",
    parameters={
        "type": "object",
        "properties": {
            "ingredients": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of ingredients to estimate costs for"
            },
            "budget_limit": {
                "type": "number",
                "description": "Budget limit for comparison"
            },
            "location": {
                "type": "string",
                "description": "Location context for pricing (optional)"
            }
        },
        "required": ["ingredients"]
    }
)
def estimate_ingredient_costs(ingredients: List[str], budget_limit: float = None,
                            location: str = "") -> Dict[str, Any]:
    """
    Estimate costs for purchasing ingredients.
    
    Args:
        ingredients: List of ingredients
        budget_limit: Budget limit
        location: Location context
        
    Returns:
        CostAnalysisResult as dictionary
    """
    prompt = COST_ANALYSIS_USER_TEMPLATE.format(
        ingredients=", ".join(ingredients),
        budget_limit=budget_limit or "No limit specified",
        location=location or "General/unspecified"
    )
    
    result = tool_registry.llm_client.generate_structured_response(
        prompt=prompt,
        system_prompt=COST_ANALYSIS_SYSTEM,
        schema_class=CostAnalysisResult
    )
    
    return result


@register_llm_tool(
    name="critique_recipe",
    description="Evaluate and critique a recipe for quality and feasibility",
    parameters={
        "type": "object",
        "properties": {
            "recipe": {
                "type": "object",
                "description": "Recipe object to critique"
            },
            "available_ingredients": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of available ingredients"
            },
            "dietary_restrictions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Dietary restrictions to consider"
            },
            "time_limit": {
                "type": "integer",
                "description": "Time limit in minutes"
            },
            "budget_limit": {
                "type": "number",
                "description": "Budget limit"
            }
        },
        "required": ["recipe", "available_ingredients"]
    }
)
def critique_recipe(recipe: Dict[str, Any], available_ingredients: List[str],
                   dietary_restrictions: List[str] = None, time_limit: int = None,
                   budget_limit: float = None) -> Dict[str, Any]:
    """
    Critique a recipe for quality and feasibility.
    
    Args:
        recipe: Recipe to critique
        available_ingredients: Available ingredients
        dietary_restrictions: Dietary restrictions
        time_limit: Time limit in minutes
        budget_limit: Budget limit
        
    Returns:
        RecipeCritique as dictionary
    """
    prompt = RECIPE_CRITIQUE_USER_TEMPLATE.format(
        recipe_json=json.dumps(recipe, indent=2),
        available_ingredients=", ".join(available_ingredients),
        dietary_restrictions=", ".join(dietary_restrictions or []) or "None",
        time_limit=time_limit or "No limit",
        budget_limit=budget_limit or "No limit"
    )
    
    result = tool_registry.llm_client.generate_structured_response(
        prompt=prompt,
        system_prompt=RECIPE_CRITIQUE_SYSTEM,
        schema_class=RecipeCritique
    )
    
    return result


# Export the registry and tools for use by agents
__all__ = [
    'tool_registry',
    'register_llm_tool',
    'analyze_pantry_image',
    'generate_recipes', 
    'analyze_ingredient_compatibility',
    'estimate_ingredient_costs',
    'critique_recipe'
]
