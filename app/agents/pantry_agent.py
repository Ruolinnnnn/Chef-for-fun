"""
PantryAgent: Responsible for analyzing user inputs and identifying available ingredients.
"""

import os
from typing import Dict, Any, List, Optional
from autogen import ConversableAgent
from loguru import logger

from core.state import PantryState
from core.prompts import PANTRY_AGENT_SYSTEM
from llm.tool_registry import (
    analyze_pantry_image,
    analyze_ingredient_compatibility,
    tool_registry
)
from utils.io import image_processor, file_manager
from utils.logging_config import get_agent_logger


class PantryAgent(ConversableAgent):
    """
    Agent responsible for ingredient analysis and pantry management.
    
    Capabilities:
    - Analyze uploaded refrigerator/pantry images
    - Process user-provided ingredient lists
    - Validate and clean ingredient data
    - Assess ingredient compatibility
    """
    
    def __init__(self, name: str = "PantryAgent"):
        # Get agent-specific logger
        self.agent_logger = get_agent_logger(name)
        
        # Initialize AutoGen agent
        super().__init__(
            name=name,
            system_message=PANTRY_AGENT_SYSTEM,
            llm_config={
                "config_list": [{
                    "model": os.getenv("DEFAULT_MODEL", "gpt-4o"),
                    "api_key": os.getenv("OPENAI_API_KEY"),
                    "base_url": os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
                }],
                "temperature": 0.1,
                "timeout": 60
            },
            human_input_mode="NEVER",
            max_consecutive_auto_reply=3
        )
        
        # Register tools
        self._register_tools()
        
        self.agent_logger.info("PantryAgent initialized")
    
    def _register_tools(self):
        """Register available tools for this agent"""
        
        # Register image analysis tool
        self.register_for_execution(name="analyze_pantry_image")(analyze_pantry_image)
        self.register_for_llm(
            description="Analyze refrigerator or pantry images to identify available ingredients",
            name="analyze_pantry_image"
        )(analyze_pantry_image)
        
        # Register compatibility analysis tool
        self.register_for_execution(name="analyze_ingredient_compatibility")(analyze_ingredient_compatibility)
        self.register_for_llm(
            description="Analyze compatibility between ingredients for cooking together",
            name="analyze_ingredient_compatibility"
        )(analyze_ingredient_compatibility)
        
        self.agent_logger.debug("Tools registered for PantryAgent")
    
    def process_images(self, state: PantryState) -> PantryState:
        """
        Process uploaded images to identify ingredients.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with ingredient recognition results
        """
        try:
            state.add_log("PantryAgent", "process_images_start", {
                "image_count": len(state.uploaded_images)
            })
            
            if not state.uploaded_images:
                self.agent_logger.info("No images to process")
                return state
            
            all_ingredients = []
            confidence_scores = []
            
            for image_path in state.uploaded_images:
                try:
                    # Validate and preprocess image
                    if not image_processor.validate_image(image_path):
                        error_msg = f"Invalid image file: {image_path}"
                        state.add_error(error_msg, "PantryAgent")
                        continue
                    
                    # Preprocess image for better recognition
                    processed_path = image_processor.preprocess_image(image_path)
                    
                    # Analyze image using LLM tool
                    self.agent_logger.info(f"Analyzing image: {image_path}")
                    result = analyze_pantry_image(processed_path)
                    
                    # Extract ingredients and confidence
                    if result and "ingredients" in result:
                        ingredients = result["ingredients"]
                        confidence = result.get("confidence", 0.0)
                        
                        all_ingredients.extend([ing["name"] for ing in ingredients])
                        confidence_scores.append(confidence)
                        
                        self.agent_logger.info(f"Found {len(ingredients)} ingredients with confidence {confidence:.2f}")
                    
                except Exception as e:
                    error_msg = f"Failed to process image {image_path}: {str(e)}"
                    self.agent_logger.error(error_msg)
                    state.add_error(error_msg, "PantryAgent")
            
            # Create combined recognition result
            if all_ingredients:
                from core.json_schemas import IngredientRecognitionResult, Ingredient
                
                # Remove duplicates while preserving order
                unique_ingredients = []
                seen = set()
                for ingredient in all_ingredients:
                    if ingredient.lower() not in seen:
                        seen.add(ingredient.lower())
                        unique_ingredients.append(Ingredient(name=ingredient))
                
                # Calculate overall confidence
                overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
                
                state.ingredient_recognition = IngredientRecognitionResult(
                    ingredients=unique_ingredients,
                    confidence=overall_confidence,
                    notes=f"Processed {len(state.uploaded_images)} images"
                )
                
                self.agent_logger.info(f"Image processing complete: {len(unique_ingredients)} unique ingredients found")
            
            state.add_log("PantryAgent", "process_images_complete", {
                "ingredients_found": len(all_ingredients),
                "unique_ingredients": len(state.ingredient_recognition.ingredients) if state.ingredient_recognition else 0
            })
            
            return state
        
        except Exception as e:
            error_msg = f"Image processing failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "PantryAgent")
            return state
    
    def validate_ingredients(self, state: PantryState) -> PantryState:
        """
        Validate and clean ingredient data.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with validated ingredients
        """
        try:
            state.add_log("PantryAgent", "validate_ingredients_start")
            
            all_ingredients = state.get_all_ingredients()
            
            if not all_ingredients:
                self.agent_logger.info("No ingredients to validate")
                return state
            
            # Clean and validate ingredient names
            cleaned_ingredients = []
            for ingredient in all_ingredients:
                # Basic cleaning
                cleaned = ingredient.strip().lower()
                
                # Remove common prefixes/suffixes
                prefixes_to_remove = ["fresh ", "organic ", "frozen ", "canned "]
                for prefix in prefixes_to_remove:
                    if cleaned.startswith(prefix):
                        cleaned = cleaned[len(prefix):]
                
                # Skip very short or invalid names
                if len(cleaned) < 2 or cleaned.isdigit():
                    continue
                
                # Capitalize properly
                cleaned = cleaned.title()
                
                if cleaned not in cleaned_ingredients:
                    cleaned_ingredients.append(cleaned)
            
            # Update additional ingredients with cleaned list
            state.additional_ingredients = cleaned_ingredients
            
            self.agent_logger.info(f"Validated {len(cleaned_ingredients)} ingredients")
            
            state.add_log("PantryAgent", "validate_ingredients_complete", {
                "original_count": len(all_ingredients),
                "validated_count": len(cleaned_ingredients)
            })
            
            return state
        
        except Exception as e:
            error_msg = f"Ingredient validation failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "PantryAgent")
            return state
    
    def analyze_compatibility(self, state: PantryState) -> PantryState:
        """
        Analyze ingredient compatibility for cooking recommendations.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with compatibility analysis
        """
        try:
            state.add_log("PantryAgent", "analyze_compatibility_start")
            
            all_ingredients = state.get_all_ingredients()
            
            if len(all_ingredients) < 2:
                self.agent_logger.info("Not enough ingredients for compatibility analysis")
                return state
            
            # Limit to top ingredients to avoid overwhelming the analysis
            ingredients_to_analyze = all_ingredients[:10]
            
            self.agent_logger.info(f"Analyzing compatibility for {len(ingredients_to_analyze)} ingredients")
            
            # Perform compatibility analysis
            compatibility_result = analyze_ingredient_compatibility(ingredients_to_analyze)
            
            if compatibility_result:
                # Store compatibility info in state for later use
                state.add_log("PantryAgent", "compatibility_analysis", {
                    "overall_harmony": compatibility_result.get("overall_harmony", 0.0),
                    "recommendations_count": len(compatibility_result.get("recommendations", []))
                })
                
                self.agent_logger.info(f"Compatibility analysis complete. Harmony score: {compatibility_result.get('overall_harmony', 0.0):.2f}")
            
            state.add_log("PantryAgent", "analyze_compatibility_complete")
            
            return state
        
        except Exception as e:
            error_msg = f"Compatibility analysis failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "PantryAgent")
            return state
    
    def process_pantry_data(self, state: PantryState) -> PantryState:
        """
        Main processing method that coordinates all pantry analysis tasks.
        
        Args:
            state: Current pantry state
            
        Returns:
            Updated state with complete pantry analysis
        """
        try:
            self.agent_logger.info("Starting pantry data processing")
            state.processing_stage = "pantry_analysis"
            
            # Process images if available
            if state.uploaded_images:
                state = self.process_images(state)
            
            # Validate and clean ingredients
            state = self.validate_ingredients(state)
            
            # Analyze ingredient compatibility
            state = self.analyze_compatibility(state)
            
            # Update processing stage
            state.processing_stage = "pantry_complete"
            
            self.agent_logger.info("Pantry data processing complete")
            
            return state
        
        except Exception as e:
            error_msg = f"Pantry processing failed: {str(e)}"
            self.agent_logger.error(error_msg)
            state.add_error(error_msg, "PantryAgent")
            state.processing_stage = "pantry_error"
            return state
