"""
RecipeAgent: Responsible for generating creative and practical recipes.
"""

import os
from typing import Dict, Any, List, Optional
from autogen import ConversableAgent
from loguru import logger

from core.state import PantryState
from core.prompts import RECIPE_AGENT_SYSTEM
from llm.tool_registry import (
    generate_recipes,
    estimate_ingredient_costs,
    tool_registry
)
from utils.logging_config import get_agent_logger


class RecipeAgent(ConversableAgent):
    """
    Agent responsible for recipe generation and optimization.
    
    Capabilities:
    - Generate recipe options based on available ingredients
    - Consider dietary restrictions and constraints
    - Optimize for ingredient utilization and practicality
    - Estimate costs for additional ingredients
    """
    
    def __init__(self, name: str = "RecipeAgent"):
        # Get agent-specific logger
        self.agent_logger = get_agent_logger(name)
        
        # Initialize AutoGen agent
        super().__init__(
            name=name,
            system_message=RECIPE_AGENT_SYSTEM,
            llm_config={
                "config_list": [{
                    "model": os.getenv("DEFAULT_MODEL", "gpt-4o"),
                    "api_key": os.getenv("OPENAI_API_KEY"),
                    "base_url": os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
                }],
                "temperature": 0.3,  # Slightly higher for creativity
                "timeout": 90
            },
            human_input_mode="NEVER",
            max_consecutive_auto_reply=5
        )
        
        # Register tools
        self._register_tools()
        
        self.agent_logger.info("RecipeAgent initialized")
    
    def _register_tools(self):
        """Register available tools for this agent"""
        
        # Register recipe generation tool
        self.register_for_execution(name="generate_recipes")(generate_recipes)
        self.register_for_llm(
            description="Generate recipe options based on available ingredients and constraints",
            name="generate_recipes"
        )(generate_recipes)
        
        # Register cost estimation tool
        self.register_for_execution(name="estimate_ingredient_costs")(estimate_ingredient_costs)
        self.register_for_llm(
            description="Estimate costs for purchasing additional ingredients",
            name="estimate_ingredient_costs"
        )(estimate_ingredient_costs)
        
        self.agent_logger.debug("Tools registered for RecipeAgent")
    
    def generate_initial_recipes(self, state: PantryState, num_recipes: int = 3) -> PantryState:
        """
        Generate initial recipe options based on available ingredients.
        
        Args:
            state: Current pantry state
            num_recipes: Number of recipes to generate
            
        Returns:
            Updated state with generated recipes
        """
        try:
            state.add_log("RecipeAgent", "generate_initial_recipes_start", {
                "num_recipes": num_recipes
            })
            
            all_ingredients = state.get_all_ingredients()
            
            if not all_ingredients:
                error_msg = "No ingredients available for recipe generation"
                state.add_error(error_msg, "RecipeAgent")
                return state
            
            self.agent_logger.info(f"Generating {num_recipes} recipes from {len(all_ingredients)} ingredients")
            
            # Prepare parameters for recipe generation
            generation_params = {
                "ingredients": all_ingredients,
                "num_recipes": num_recipes,
                "servings_needed": state.servings_needed
            }
            
            # Add optional constraints if specified
            if state.dietary_restrictions:
                generation_params["dietary_restrictions"] = [dr.value for dr in state.dietary_restrictions]
            
            if state.max_prep_time:
                generation_params["max_prep_time"] = state.max_prep_time
            
            if state.budget_limit:
                generation_params["max_budget"] = state.budget_limit
            
            if state.cuisine_preference:
                generation_params["cuisine_preference"] = state.cuisine_preference
            
            # Generate recipes using LLM tool
            recipe_result = generate_recipes(**generation_params)
            
            if recipe_result and "recipes" in recipe_result:
                from core.json_schemas import RecipeGenerationResult
                
                # Convert to proper schema object
                state.recipe_generation = RecipeGenerationResult(**recipe_result)
                
                self.agent_logger.info(f"Generated {len(state.recipe_generation.recipes)} recipes")
                
                # Log recipe details
                for i, recipe in enumerate(state.recipe_generation.recipes):
                    # Handle both dict and Pydantic object
                    if hasattr(recipe, 'name'):
                        recipe_name = recipe.name
                        prep_time = recipe.prep_time_minutes
                        difficulty = recipe.difficulty
                    else:
                        recipe_name = recipe.get('name', 'Unknown')
                        prep_time = recipe.get('prep_time_minutes', 0)
                        difficulty = recipe.get('difficulty', 'unknown')
                    
                    self.agent_logger.debug(f"Recipe {i+1}: {recipe_name} - {prep_time}min prep, {difficulty} difficulty")
            
            else:
                error_msg = "Recipe generation returned no results"
                state.add_error(error_msg, "RecipeAgent")
            
            state.add_log("RecipeAgent", "generate_initial_recipes_complete", {
                "recipes_generated": len(state.recipe_generation.recipes) if state.recipe_generation else 0
            })
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe generation failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "RecipeAgent")
            return state
    
    def estimate_additional_costs(self, state: PantryState) -> PantryState:
        """
        Estimate costs for additional ingredients needed for recipes.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with cost estimates
        """
        try:
            state.add_log("RecipeAgent", "estimate_costs_start")
            
            if not state.recipe_generation or not state.recipe_generation.recipes:
                self.agent_logger.info("No recipes available for cost estimation")
                return state
            
            # Collect all additional ingredients needed from all recipes
            missing_ingredients = []
            for recipe in state.recipe_generation.recipes:
                if hasattr(recipe, 'additional_ingredients_needed'):
                    missing_ingredients.extend(recipe.additional_ingredients_needed)
                elif isinstance(recipe, dict) and 'additional_ingredients_needed' in recipe:
                    missing_ingredients.extend(recipe['additional_ingredients_needed'])
            
            # Remove duplicates
            missing_ingredients = list(set(missing_ingredients))
            
            if not missing_ingredients:
                self.agent_logger.info("No additional ingredients to cost")
                return state
            
            self.agent_logger.info(f"Estimating costs for {len(missing_ingredients)} additional ingredients")
            
            # Estimate costs using LLM tool
            cost_params = {
                "ingredients": missing_ingredients
            }
            
            if state.budget_limit:
                cost_params["budget_limit"] = state.budget_limit
            
            cost_result = estimate_ingredient_costs(**cost_params)
            
            if cost_result:
                # Update recipe generation with cost info
                if state.recipe_generation:
                    state.recipe_generation.estimated_cost = cost_result.get("total_estimated_cost", 0.0)
                
                # Log cost analysis
                total_cost = cost_result.get("total_estimated_cost", 0.0)
                budget_status = cost_result.get("budget_status", "unknown")
                
                self.agent_logger.info(f"Estimated additional cost: ${total_cost:.2f}, Budget status: {budget_status}")
                
                state.add_log("RecipeAgent", "cost_estimate", {
                    "total_cost": total_cost,
                    "budget_status": budget_status,
                    "ingredients_count": len(missing_ingredients)
                })
            
            state.add_log("RecipeAgent", "estimate_costs_complete")
            
            return state
        
        except Exception as e:
            error_msg = f"Cost estimation failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "RecipeAgent")
            return state
    
    def refine_recipes_based_on_feedback(self, state: PantryState, feedback: Dict[str, Any]) -> PantryState:
        """
        Refine recipes based on critic feedback.
        
        Args:
            state: Current pantry state
            feedback: Feedback from CriticAgent
            
        Returns:
            Updated state with refined recipes
        """
        try:
            state.add_log("RecipeAgent", "refine_recipes_start", {
                "feedback_items": len(feedback)
            })
            
            if not state.recipe_generation or not state.recipe_generation.recipes:
                self.agent_logger.warning("No recipes to refine")
                return state
            
            # Analyze feedback and identify recipes that need improvement
            recipes_to_improve = []
            
            for recipe_name, critique in feedback.items():
                if not critique.get("approved", False):
                    recipes_to_improve.append({
                        "name": recipe_name,
                        "critique": critique,
                        "suggestions": critique.get("suggestions", [])
                    })
            
            if not recipes_to_improve:
                self.agent_logger.info("All recipes approved, no refinement needed")
                return state
            
            self.agent_logger.info(f"Refining {len(recipes_to_improve)} recipes based on feedback")
            
            # For each recipe that needs improvement, generate a replacement
            refined_recipes = []
            
            for recipe_info in recipes_to_improve:
                try:
                    # Create refined generation parameters based on feedback
                    refinement_params = {
                        "ingredients": state.get_all_ingredients(),
                        "num_recipes": 1,  # Generate one replacement
                        "servings_needed": state.servings_needed
                    }
                    
                    # Add constraints
                    if state.dietary_restrictions:
                        refinement_params["dietary_restrictions"] = [dr.value for dr in state.dietary_restrictions]
                    
                    if state.max_prep_time:
                        refinement_params["max_prep_time"] = state.max_prep_time
                    
                    if state.budget_limit:
                        refinement_params["max_budget"] = state.budget_limit
                    
                    # Generate refined recipe
                    refined_result = generate_recipes(**refinement_params)
                    
                    if refined_result and "recipes" in refined_result and refined_result["recipes"]:
                        refined_recipe = refined_result["recipes"][0]
                        refined_recipes.append(refined_recipe)
                        
                        self.agent_logger.info(f"Generated refined recipe: {refined_recipe['name']}")
                
                except Exception as e:
                    self.agent_logger.error(f"Failed to refine recipe {recipe_info['name']}: {e}")
            
            # Replace original recipes with refined ones
            if refined_recipes:
                # Keep approved recipes and add refined ones
                approved_recipes = []
                
                for recipe in state.recipe_generation.recipes:
                    recipe_name = recipe["name"]
                    if recipe_name not in [r["name"] for r in recipes_to_improve]:
                        approved_recipes.append(recipe)
                
                # Combine approved and refined recipes
                all_recipes = approved_recipes + refined_recipes
                state.recipe_generation.recipes = all_recipes
                
                self.agent_logger.info(f"Recipe refinement complete: {len(approved_recipes)} approved + {len(refined_recipes)} refined")
            
            state.add_log("RecipeAgent", "refine_recipes_complete", {
                "refined_count": len(refined_recipes),
                "total_recipes": len(state.recipe_generation.recipes)
            })
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe refinement failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "RecipeAgent")
            return state
    
    def process_recipe_generation(self, state: PantryState) -> PantryState:
        """
        Main processing method that coordinates recipe generation tasks.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with generated recipes
        """
        try:
            self.agent_logger.info("Starting recipe generation process")
            state.processing_stage = "recipe_generation"
            
            # Generate initial recipes
            state = self.generate_initial_recipes(state)
            
            # Estimate costs for additional ingredients
            if state.recipe_generation:
                state = self.estimate_additional_costs(state)
            
            # Update processing stage
            state.processing_stage = "recipe_complete"
            
            self.agent_logger.info("Recipe generation process complete")
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe processing failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "RecipeAgent")
            state.processing_stage = "recipe_error"
            return state
