"""
Orchestrator: Coordinates the multi-agent recipe generation process.
"""

import os
from typing import Dict, Any, List, Optional
from autogen import GroupChat, GroupChatManager
from loguru import logger

from core.state import PantryState, StateManager
from core.prompts import ORCHESTRATOR_SYSTEM
from .pantry_agent import PantryAgent
from .recipe_agent import RecipeAgent
from .critic_agent import CriticAgent
from utils.logging_config import get_agent_logger


class ChefOrchestrator:
    """
    Orchestrates the multi-agent recipe generation workflow.
    
    Workflow:
    1. PantryAgent analyzes ingredients
    2. RecipeAgent generates initial recipes
    3. CriticAgent evaluates recipes
    4. RecipeAgent refines recipes based on feedback (if needed)
    5. Present final results
    """
    
    def __init__(self):
        # Get orchestrator logger
        self.agent_logger = get_agent_logger("Orchestrator")
        
        # Initialize state manager
        self.state_manager = StateManager()
        
        # Initialize agents
        self.pantry_agent = PantryAgent()
        self.recipe_agent = RecipeAgent()
        self.critic_agent = CriticAgent()
        
        # Create group chat manager
        self.group_chat_manager = None
        self._setup_group_chat()
        
        self.agent_logger.info("ChefOrchestrator initialized")
    
    def _setup_group_chat(self):
        """Setup AutoGen group chat for agent coordination"""
        try:
            # Create group chat with all agents
            agents = [self.pantry_agent, self.recipe_agent, self.critic_agent]
            
            self.group_chat = GroupChat(
                agents=agents,
                messages=[],
                max_round=10,  # Maximum conversation rounds
                speaker_selection_method="round_robin"  # Simple round-robin for now
            )
            
            # Create group chat manager
            self.group_chat_manager = GroupChatManager(
                groupchat=self.group_chat,
                llm_config={
                    "config_list": [{
                        "model": os.getenv("DEFAULT_MODEL", "gpt-4o"),
                        "api_key": os.getenv("OPENAI_API_KEY"),
                        "base_url": os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
                    }],
                    "temperature": 0.1,
                    "timeout": 60
                },
                system_message=ORCHESTRATOR_SYSTEM
            )
            
            self.agent_logger.debug("Group chat setup complete")
        
        except Exception as e:
            self.agent_logger.error(f"Failed to setup group chat: {e}")
            raise
    
    def process_recipe_request(self, state: PantryState, max_iterations: int = 2) -> PantryState:
        """
        Process a complete recipe generation request.
        
        Args:
            state: Initial pantry state
            max_iterations: Maximum refinement iterations
            
        Returns:
            Updated state with final results
        """
        try:
            self.agent_logger.info(f"Starting recipe generation for session: {state.session_id}")
            
            # Save initial state
            self.state_manager.save_state(state)
            
            # Step 1: Pantry Analysis
            state = self._execute_pantry_analysis(state)
            if state.processing_stage == "pantry_error":
                return state
            
            # Step 2: Initial Recipe Generation
            state = self._execute_recipe_generation(state)
            if state.processing_stage == "recipe_error":
                return state
            
            # Step 3: Recipe Evaluation and Refinement Loop
            iteration = 0
            while iteration < max_iterations:
                iteration += 1
                self.agent_logger.info(f"Starting refinement iteration {iteration}/{max_iterations}")
                
                # Evaluate recipes
                state = self._execute_recipe_evaluation(state)
                if state.processing_stage == "evaluation_error":
                    break
                
                # Check if refinement is needed
                improvement_feedback = self.critic_agent.get_improvement_feedback(state)
                
                if not improvement_feedback:
                    self.agent_logger.info("All recipes approved, no refinement needed")
                    break
                
                if iteration < max_iterations:
                    # Refine recipes based on feedback
                    state = self._execute_recipe_refinement(state, improvement_feedback)
                    if state.processing_stage == "recipe_error":
                        break
                else:
                    self.agent_logger.info("Maximum iterations reached, using current recipes")
            
            # Finalize results
            state.processing_stage = "complete"
            self.state_manager.save_state(state)
            
            self.agent_logger.info("Recipe generation process completed successfully")
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe processing failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "Orchestrator")
            state.processing_stage = "error"
            self.state_manager.save_state(state)
            return state
    
    def _execute_pantry_analysis(self, state: PantryState) -> PantryState:
        """Execute pantry analysis phase"""
        try:
            self.agent_logger.info("Executing pantry analysis phase")
            
            state = self.pantry_agent.process_pantry_data(state)
            
            # Save intermediate state
            self.state_manager.save_state(state)
            
            if state.processing_stage == "pantry_complete":
                ingredients_count = len(state.get_all_ingredients())
                self.agent_logger.info(f"Pantry analysis complete: {ingredients_count} ingredients identified")
            
            return state
        
        except Exception as e:
            error_msg = f"Pantry analysis failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "Orchestrator")
            state.processing_stage = "pantry_error"
            return state
    
    def _execute_recipe_generation(self, state: PantryState) -> PantryState:
        """Execute recipe generation phase"""
        try:
            self.agent_logger.info("Executing recipe generation phase")
            
            state = self.recipe_agent.process_recipe_generation(state)
            
            # Save intermediate state
            self.state_manager.save_state(state)
            
            if state.processing_stage == "recipe_complete":
                recipe_count = len(state.recipe_generation.recipes) if state.recipe_generation else 0
                self.agent_logger.info(f"Recipe generation complete: {recipe_count} recipes generated")
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe generation failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "Orchestrator")
            state.processing_stage = "recipe_error"
            return state
    
    def _execute_recipe_evaluation(self, state: PantryState) -> PantryState:
        """Execute recipe evaluation phase"""
        try:
            self.agent_logger.info("Executing recipe evaluation phase")
            
            state = self.critic_agent.process_recipe_evaluation(state)
            
            # Save intermediate state
            self.state_manager.save_state(state)
            
            if state.processing_stage == "evaluation_complete":
                approved_count = sum(1 for critique in state.recipe_critiques.values() 
                                   if (hasattr(critique, 'approved') and critique.approved) or 
                                      (isinstance(critique, dict) and critique.get("approved", False)))
                total_count = len(state.recipe_critiques)
                self.agent_logger.info(f"Recipe evaluation complete: {approved_count}/{total_count} recipes approved")
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe evaluation failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "Orchestrator")
            state.processing_stage = "evaluation_error"
            return state
    
    def _execute_recipe_refinement(self, state: PantryState, feedback: Dict[str, Any]) -> PantryState:
        """Execute recipe refinement phase"""
        try:
            self.agent_logger.info(f"Executing recipe refinement phase for {len(feedback)} recipes")
            
            state = self.recipe_agent.refine_recipes_based_on_feedback(state, feedback)
            
            # Save intermediate state
            self.state_manager.save_state(state)
            
            if state.processing_stage != "recipe_error":
                recipe_count = len(state.recipe_generation.recipes) if state.recipe_generation else 0
                self.agent_logger.info(f"Recipe refinement complete: {recipe_count} recipes available")
            
            return state
        
        except Exception as e:
            error_msg = f"Recipe refinement failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "Orchestrator")
            state.processing_stage = "recipe_error"
            return state
    
    def get_processing_status(self, session_id: str) -> Dict[str, Any]:
        """
        Get current processing status for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Status information dictionary
        """
        try:
            state = self.state_manager.load_state(session_id)
            
            if not state:
                return {
                    "status": "not_found",
                    "message": "Session not found"
                }
            
            # Calculate progress percentage
            stage_progress = {
                "initial": 0,
                "pantry_analysis": 20,
                "pantry_complete": 30,
                "recipe_generation": 50,
                "recipe_complete": 70,
                "recipe_evaluation": 80,
                "evaluation_complete": 90,
                "complete": 100,
                "error": 0,
                "pantry_error": 20,
                "recipe_error": 50,
                "evaluation_error": 80
            }
            
            progress = stage_progress.get(state.processing_stage, 0)
            
            # Prepare status info
            status_info = {
                "session_id": session_id,
                "status": state.processing_stage,
                "progress": progress,
                "ingredients_count": len(state.get_all_ingredients()),
                "recipes_count": len(state.recipe_generation.recipes) if state.recipe_generation else 0,
                "approved_recipes": sum(1 for critique in state.recipe_critiques.values() 
                                      if (hasattr(critique, 'approved') and critique.approved) or 
                                         (isinstance(critique, dict) and critique.get("approved", False))) if state.recipe_critiques else 0,
                "error_count": len(state.error_messages),
                "last_update": state.agent_logs[-1]["timestamp"] if state.agent_logs else None
            }
            
            return status_info
        
        except Exception as e:
            self.agent_logger.error(f"Failed to get processing status: {e}")
            return {
                "status": "error",
                "message": f"Failed to get status: {str(e)}"
            }
    
    def get_final_results(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get final results for a completed session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Final results dictionary or None if not ready
        """
        try:
            state = self.state_manager.load_state(session_id)
            
            if not state or state.processing_stage != "complete":
                return None
            
            # Prepare final results
            results = {
                "session_id": session_id,
                "ingredients": state.get_all_ingredients(),
                "recipes": [],
                "processing_summary": {
                    "total_ingredients": len(state.get_all_ingredients()),
                    "total_recipes": len(state.recipe_generation.recipes) if state.recipe_generation else 0,
                    "approved_recipes": 0,
                    "processing_time": None  # Could calculate from logs
                }
            }
            
            # Add recipe details with critiques
            if state.recipe_generation and state.recipe_generation.recipes:
                for recipe in state.recipe_generation.recipes:
                    # Handle both dict and Pydantic object
                    if hasattr(recipe, 'name'):
                        recipe_name = recipe.name
                        recipe_dict = recipe.model_dump() if hasattr(recipe, 'model_dump') else recipe
                    else:
                        recipe_name = recipe.get("name", "Unknown Recipe")
                        recipe_dict = recipe
                    
                    critique = state.recipe_critiques.get(recipe_name, {})
                    
                    # Handle both dict and Pydantic object for critique
                    if hasattr(critique, 'approved'):
                        approved = critique.approved
                        overall_score = critique.overall_score
                        critique_dict = critique.model_dump() if hasattr(critique, 'model_dump') else critique
                    else:
                        approved = critique.get("approved", False)
                        overall_score = critique.get("overall_score", 0.0)
                        critique_dict = critique
                    
                    recipe_result = {
                        "recipe": recipe_dict,
                        "critique": critique_dict,
                        "approved": approved,
                        "overall_score": overall_score
                    }
                    
                    results["recipes"].append(recipe_result)
                    
                    if recipe_result["approved"]:
                        results["processing_summary"]["approved_recipes"] += 1
            
            # Sort recipes by score (highest first)
            results["recipes"].sort(key=lambda x: x["overall_score"], reverse=True)
            
            return results
        
        except Exception as e:
            self.agent_logger.error(f"Failed to get final results: {e}")
            return None
