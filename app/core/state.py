"""
Centralized state management for the Chef application.
Implements a blackboard pattern for agent communication.
"""

import json
import os
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict
from pathlib import Path

from .json_schemas import (
    SessionState, 
    IngredientRecognitionResult, 
    RecipeGenerationResult, 
    RecipeCritique,
    DietaryRestriction
)


@dataclass
class PantryState:
    """
    Central state object shared between agents.
    Acts as a blackboard for inter-agent communication.
    """
    session_id: str
    
    # User inputs
    uploaded_images: List[str] = None
    additional_ingredients: List[str] = None
    dietary_restrictions: List[DietaryRestriction] = None
    budget_limit: Optional[float] = None
    max_prep_time: Optional[int] = None
    cuisine_preference: Optional[str] = None
    servings_needed: int = 4
    
    # Agent processing results
    ingredient_recognition: Optional[IngredientRecognitionResult] = None
    recipe_generation: Optional[RecipeGenerationResult] = None
    recipe_critiques: Dict[str, RecipeCritique] = None
    
    # Processing metadata
    processing_stage: str = "initial"
    error_messages: List[str] = None
    agent_logs: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Initialize mutable default values"""
        if self.uploaded_images is None:
            self.uploaded_images = []
        if self.additional_ingredients is None:
            self.additional_ingredients = []
        if self.dietary_restrictions is None:
            self.dietary_restrictions = []
        if self.recipe_critiques is None:
            self.recipe_critiques = {}
        if self.error_messages is None:
            self.error_messages = []
        if self.agent_logs is None:
            self.agent_logs = []
    
    def add_log(self, agent_name: str, action: str, details: Dict[str, Any] = None):
        """Add a log entry for agent actions"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "action": action,
            "details": details or {}
        }
        self.agent_logs.append(log_entry)
    
    def add_error(self, error_message: str, agent_name: str = None):
        """Add an error message"""
        if agent_name:
            error_message = f"[{agent_name}] {error_message}"
        self.error_messages.append(error_message)
    
    def get_all_ingredients(self) -> List[str]:
        """Get combined list of recognized and additional ingredients"""
        ingredients = []
        
        # Add recognized ingredients
        if self.ingredient_recognition:
            ingredients.extend([ing.name for ing in self.ingredient_recognition.ingredients])
        
        # Add user-provided additional ingredients
        ingredients.extend(self.additional_ingredients)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_ingredients = []
        for ingredient in ingredients:
            if ingredient.lower() not in seen:
                seen.add(ingredient.lower())
                unique_ingredients.append(ingredient)
        
        return unique_ingredients
    
    def to_session_state(self) -> SessionState:
        """Convert to SessionState for persistence"""
        return SessionState(
            session_id=self.session_id,
            timestamp=datetime.now().isoformat(),
            uploaded_images=self.uploaded_images,
            additional_ingredients=self.additional_ingredients,
            dietary_restrictions=self.dietary_restrictions,
            budget_limit=self.budget_limit,
            recognized_ingredients=self.ingredient_recognition,
            generated_recipes=self.recipe_generation,
            recipe_critiques=self.recipe_critiques,
            processing_stage=self.processing_stage,
            error_messages=self.error_messages
        )
    
    @classmethod
    def from_session_state(cls, session_state: SessionState) -> 'PantryState':
        """Create PantryState from SessionState"""
        return cls(
            session_id=session_state.session_id,
            uploaded_images=session_state.uploaded_images,
            additional_ingredients=session_state.additional_ingredients,
            dietary_restrictions=session_state.dietary_restrictions,
            budget_limit=session_state.budget_limit,
            ingredient_recognition=session_state.recognized_ingredients,
            recipe_generation=session_state.generated_recipes,
            recipe_critiques=session_state.recipe_critiques,
            processing_stage=session_state.processing_stage,
            error_messages=session_state.error_messages
        )


class StateManager:
    """
    Manages state persistence and retrieval.
    Handles session data storage and caching.
    """
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.sessions_dir = self.data_dir / "sessions"
        self.cache_dir = self.data_dir / "cache"
        
        # Ensure directories exist
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def save_state(self, state: PantryState) -> bool:
        """Save state to persistent storage"""
        try:
            session_file = self.sessions_dir / f"{state.session_id}.json"
            session_state = state.to_session_state()
            
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_state.model_dump(), f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Error saving state: {e}")
            return False
    
    def load_state(self, session_id: str) -> Optional[PantryState]:
        """Load state from persistent storage"""
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            
            if not session_file.exists():
                return None
            
            with open(session_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            session_state = SessionState(**data)
            return PantryState.from_session_state(session_state)
        
        except Exception as e:
            print(f"Error loading state: {e}")
            return None
    
    def list_sessions(self) -> List[str]:
        """List all available session IDs"""
        try:
            return [f.stem for f in self.sessions_dir.glob("*.json")]
        except Exception:
            return []
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session"""
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            if session_file.exists():
                session_file.unlink()
                return True
            return False
        except Exception:
            return False
    
    def cache_result(self, cache_key: str, result: Any, category: str = "general") -> bool:
        """Cache a computation result"""
        try:
            cache_category_dir = self.cache_dir / category
            cache_category_dir.mkdir(exist_ok=True)
            
            cache_file = cache_category_dir / f"{cache_key}.json"
            
            # Convert pydantic models to dict if needed
            if hasattr(result, 'model_dump'):
                result_data = result.model_dump()
            else:
                result_data = result
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "result": result_data
                }, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Error caching result: {e}")
            return False
    
    def get_cached_result(self, cache_key: str, category: str = "general", max_age_hours: int = 24) -> Optional[Any]:
        """Retrieve cached result if still valid"""
        try:
            cache_file = self.cache_dir / category / f"{cache_key}.json"
            
            if not cache_file.exists():
                return None
            
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check if cache is still valid
            cache_time = datetime.fromisoformat(data["timestamp"])
            age_hours = (datetime.now() - cache_time).total_seconds() / 3600
            
            if age_hours > max_age_hours:
                return None
            
            return data["result"]
        
        except Exception:
            return None
