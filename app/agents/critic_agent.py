"""
CriticAgent: Responsible for evaluating and improving recipe quality.
"""

import os
from typing import Dict, Any, List, Optional
from autogen import ConversableAgent
from loguru import logger

from core.state import PantryState
from core.prompts import CRITIC_AGENT_SYSTEM
from llm.tool_registry import (
    critique_recipe,
    tool_registry
)
from utils.logging_config import get_agent_logger


class CriticAgent(ConversableAgent):
    """
    Agent responsible for recipe evaluation and quality assurance.
    
    Capabilities:
    - Critique generated recipes for quality and feasibility
    - Provide constructive feedback and improvement suggestions
    - Ensure recipes meet nutritional and practical standards
    - Approve or reject recipes based on quality criteria
    """
    
    def __init__(self, name: str = "CriticAgent"):
        # Get agent-specific logger
        self.agent_logger = get_agent_logger(name)
        
        # Initialize AutoGen agent
        super().__init__(
            name=name,
            system_message=CRITIC_AGENT_SYSTEM,
            llm_config={
                "config_list": [{
                    "model": os.getenv("DEFAULT_MODEL", "gpt-4o"),
                    "api_key": os.getenv("OPENAI_API_KEY"),
                    "base_url": os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
                }],
                "temperature": 0.1,  # Low temperature for consistent evaluation
                "timeout": 60
            },
            human_input_mode="NEVER",
            max_consecutive_auto_reply=3
        )
        
        # Register tools
        self._register_tools()
        
        # Quality thresholds
        self.min_overall_score = 6.0
        self.min_aspect_scores = {
            "ingredient_utilization": 5.0,
            "nutritional_balance": 5.0,
            "feasibility": 6.0,
            "flavor_harmony": 5.0
        }
        
        self.agent_logger.info("CriticAgent initialized")
    
    def _register_tools(self):
        """Register available tools for this agent"""
        
        # Register recipe critique tool
        self.register_for_execution(name="critique_recipe")(critique_recipe)
        self.register_for_llm(
            description="Evaluate and critique a recipe for quality and feasibility",
            name="critique_recipe"
        )(critique_recipe)
        
        self.agent_logger.debug("Tools registered for CriticAgent")
    
    def evaluate_recipe(self, recipe: Dict[str, Any], state: PantryState) -> Dict[str, Any]:
        """
        Evaluate a single recipe against quality criteria.
        
        Args:
            recipe: Recipe to evaluate
            state: Current pantry state for context
            
        Returns:
            Critique result dictionary
        """
        try:
            # Handle both dict and Pydantic object
            if hasattr(recipe, 'name'):
                recipe_name = recipe.name
                recipe_dict = recipe.model_dump() if hasattr(recipe, 'model_dump') else recipe
            else:
                recipe_name = recipe.get("name", "Unknown Recipe")
                recipe_dict = recipe
            
            self.agent_logger.info(f"Evaluating recipe: {recipe_name}")
            
            # Prepare critique parameters
            critique_params = {
                "recipe": recipe_dict,
                "available_ingredients": state.get_all_ingredients()
            }
            
            # Add constraints if available
            if state.dietary_restrictions:
                critique_params["dietary_restrictions"] = [dr.value for dr in state.dietary_restrictions]
            
            if state.max_prep_time:
                critique_params["time_limit"] = state.max_prep_time
            
            if state.budget_limit:
                critique_params["budget_limit"] = state.budget_limit
            
            # Perform critique using LLM tool
            critique_result = critique_recipe(**critique_params)
            
            if critique_result:
                # Validate critique result
                critique_result = self._validate_critique_scores(critique_result)
                
                # Log critique summary
                overall_score = critique_result.get("overall_score", 0.0)
                approved = critique_result.get("approved", False)
                
                self.agent_logger.info(f"Recipe '{recipe_name}' scored {overall_score:.1f}/10, Approved: {approved}")
                
                # Log detailed scores
                for aspect, score in critique_result.items():
                    if aspect.endswith("_score") or aspect in self.min_aspect_scores:
                        self.agent_logger.debug(f"  {aspect}: {score:.1f}/10")
                
                return critique_result
            
            else:
                self.agent_logger.error(f"Critique failed for recipe: {recipe_name}")
                return self._create_default_critique(recipe_name, approved=False, 
                                                   reason="Critique evaluation failed")
        
        except Exception as e:
            self.agent_logger.error(f"Recipe evaluation failed: {str(e)}")
            # Handle both dict and Pydantic object for error case
            if hasattr(recipe, 'name'):
                recipe_name = recipe.name
            else:
                recipe_name = recipe.get("name", "Unknown")
            return self._create_default_critique(recipe_name, 
                                               approved=False, reason=f"Evaluation error: {str(e)}")
    
    def _validate_critique_scores(self, critique: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalize critique scores.
        
        Args:
            critique: Raw critique result
            
        Returns:
            Validated critique with normalized scores
        """
        # Ensure all scores are within valid range (0-10)
        score_fields = [
            "overall_score", "ingredient_utilization", "nutritional_balance", 
            "feasibility", "flavor_harmony"
        ]
        
        for field in score_fields:
            if field in critique:
                score = critique[field]
                if not isinstance(score, (int, float)):
                    critique[field] = 0.0
                else:
                    critique[field] = max(0.0, min(10.0, float(score)))
        
        # Determine approval based on scores
        overall_score = critique.get("overall_score", 0.0)
        aspect_scores_ok = True
        
        for aspect, min_score in self.min_aspect_scores.items():
            if critique.get(aspect, 0.0) < min_score:
                aspect_scores_ok = False
                break
        
        # Recipe is approved if overall score and all aspect scores meet thresholds
        critique["approved"] = (overall_score >= self.min_overall_score and aspect_scores_ok)
        
        return critique
    
    def _create_default_critique(self, recipe_name: str, approved: bool = False, 
                                reason: str = "Unknown") -> Dict[str, Any]:
        """
        Create a default critique for error cases.
        
        Args:
            recipe_name: Name of the recipe
            approved: Whether to approve the recipe
            reason: Reason for the default critique
            
        Returns:
            Default critique dictionary
        """
        return {
            "overall_score": 3.0 if approved else 1.0,
            "ingredient_utilization": 3.0,
            "nutritional_balance": 3.0,
            "feasibility": 3.0,
            "flavor_harmony": 3.0,
            "strengths": ["Recipe provided"] if approved else [],
            "weaknesses": [reason],
            "suggestions": ["Please review recipe details"],
            "approved": approved
        }
    
    def evaluate_all_recipes(self, state: PantryState) -> PantryState:
        """
        Evaluate all generated recipes and provide feedback.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with recipe critiques
        """
        try:
            state.add_log("CriticAgent", "evaluate_all_recipes_start")
            
            if not state.recipe_generation or not state.recipe_generation.recipes:
                self.agent_logger.warning("No recipes to evaluate")
                return state
            
            recipes = state.recipe_generation.recipes
            self.agent_logger.info(f"Evaluating {len(recipes)} recipes")
            
            # Evaluate each recipe
            critiques = {}
            approved_count = 0
            
            for recipe in recipes:
                # Handle both dict and Pydantic object
                if hasattr(recipe, 'name'):
                    recipe_name = recipe.name
                else:
                    recipe_name = recipe.get("name", "Unknown Recipe")
                
                try:
                    critique = self.evaluate_recipe(recipe, state)
                    critiques[recipe_name] = critique
                    
                    if critique.get("approved", False):
                        approved_count += 1
                
                except Exception as e:
                    self.agent_logger.error(f"Failed to evaluate recipe '{recipe_name}': {e}")
                    critiques[recipe_name] = self._create_default_critique(
                        recipe_name, approved=False, reason=f"Evaluation failed: {str(e)}"
                    )
            
            # Store critiques in state
            state.recipe_critiques = critiques
            
            # Log evaluation summary
            total_recipes = len(recipes)
            approval_rate = (approved_count / total_recipes) * 100 if total_recipes > 0 else 0
            
            self.agent_logger.info(f"Recipe evaluation complete: {approved_count}/{total_recipes} approved ({approval_rate:.1f}%)")
            
            state.add_log("CriticAgent", "evaluate_all_recipes_complete", {
                "total_recipes": total_recipes,
                "approved_count": approved_count,
                "approval_rate": approval_rate
            })
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe evaluation failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "CriticAgent")
            return state
    
    def get_improvement_feedback(self, state: PantryState) -> Dict[str, Any]:
        """
        Generate feedback for recipes that need improvement.
        
        Args:
            state: Current pantry state
            
        Returns:
            Dictionary of feedback for recipes that need improvement
        """
        try:
            if not state.recipe_critiques:
                return {}
            
            improvement_feedback = {}
            
            for recipe_name, critique in state.recipe_critiques.items():
                if not critique.get("approved", False):
                    improvement_feedback[recipe_name] = {
                        "overall_score": critique.get("overall_score", 0.0),
                        "weaknesses": critique.get("weaknesses", []),
                        "suggestions": critique.get("suggestions", []),
                        "specific_issues": self._identify_specific_issues(critique)
                    }
            
            if improvement_feedback:
                self.agent_logger.info(f"Generated improvement feedback for {len(improvement_feedback)} recipes")
            
            return improvement_feedback
        
        except Exception as e:
            self.agent_logger.error(f"Failed to generate improvement feedback: {e}")
            return {}
    
    def _identify_specific_issues(self, critique: Dict[str, Any]) -> List[str]:
        """
        Identify specific issues based on critique scores.
        
        Args:
            critique: Recipe critique
            
        Returns:
            List of specific issues
        """
        issues = []
        
        # Check each aspect score against minimum thresholds
        for aspect, min_score in self.min_aspect_scores.items():
            score = critique.get(aspect, 0.0)
            if score < min_score:
                if aspect == "ingredient_utilization":
                    issues.append("Poor use of available ingredients")
                elif aspect == "nutritional_balance":
                    issues.append("Nutritional balance needs improvement")
                elif aspect == "feasibility":
                    issues.append("Recipe may be too complex or impractical")
                elif aspect == "flavor_harmony":
                    issues.append("Flavor combinations may not work well together")
        
        # Check overall score
        overall_score = critique.get("overall_score", 0.0)
        if overall_score < self.min_overall_score:
            issues.append("Overall recipe quality below acceptable standards")
        
        return issues
    
    def process_recipe_evaluation(self, state: PantryState) -> PantryState:
        """
        Main processing method that coordinates recipe evaluation tasks.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with recipe evaluations
        """
        try:
            self.agent_logger.info("Starting recipe evaluation process")
            state.processing_stage = "recipe_evaluation"
            
            # Evaluate all recipes
            state = self.evaluate_all_recipes(state)
            
            # Update processing stage
            state.processing_stage = "evaluation_complete"
            
            self.agent_logger.info("Recipe evaluation process complete")
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe evaluation processing failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "CriticAgent")
            state.processing_stage = "evaluation_error"
            return state
