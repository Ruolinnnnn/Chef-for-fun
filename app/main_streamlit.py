"""
Streamlit UI for the Chef application.
Main entry point for the web interface.
"""

import os
import streamlit as st
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from PIL import Image
import uuid

# Import application components
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from core.state import PantryState
from core.json_schemas import DietaryRestriction
from agents.orchestrator import ChefOrchestrator
from utils.session import session_manager
from utils.io import file_manager, image_processor
from utils.logging_config import get_agent_logger

# Configure Streamlit page
st.set_page_config(
    page_title="🍳 Smart Chef Assistant",
    page_icon="🍳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize logger
logger = get_agent_logger("StreamlitUI")

# Initialize orchestrator (cached)
@st.cache_resource
def get_orchestrator():
    """Get cached orchestrator instance"""
    return ChefOrchestrator()

def initialize_session():
    """Initialize session state variables"""
    if "session_id" not in st.session_state:
        st.session_state.session_id = session_manager.create_session()
        logger.info(f"Created new session: {st.session_state.session_id}")
    
    if "processing_status" not in st.session_state:
        st.session_state.processing_status = "initial"
    
    if "uploaded_files" not in st.session_state:
        st.session_state.uploaded_files = []
    
    if "additional_ingredients" not in st.session_state:
        st.session_state.additional_ingredients = []

def render_header():
    """Render application header"""
    st.title("🍳 Smart Chef Assistant")
    st.markdown("*Transform your ingredients into delicious recipes with AI-powered cooking assistance*")
    
    # Session info in sidebar
    with st.sidebar:
        st.markdown("### Session Info")
        st.text(f"Session ID: {st.session_state.session_id[:8]}...")
        st.text(f"Status: {st.session_state.processing_status}")

def render_image_upload():
    """Render image upload section"""
    st.header("📸 Upload Pantry Images")
    st.markdown("Upload photos of your refrigerator, pantry, or ingredients")
    
    # Show previously uploaded images if any
    if hasattr(st.session_state, 'uploaded_files') and st.session_state.uploaded_files:
        st.subheader("📷 Previously Uploaded Images")
        cols = st.columns(min(len(st.session_state.uploaded_files), 4))
        
        for i, image_path in enumerate(st.session_state.uploaded_files):
            with cols[i % 4]:
                try:
                    # Display thumbnail
                    image = Image.open(image_path)
                    st.image(image, caption=f"Image {i+1}", use_column_width=True)
                except Exception as e:
                    st.error(f"Could not load image: {e}")
        
        st.markdown("---")
    
    uploaded_files = st.file_uploader(
        "Choose new images to add...",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
        key="image_uploader"
    )
    
    if uploaded_files:
        # Display newly uploaded images
        st.subheader("🆕 New Images")
        cols = st.columns(min(len(uploaded_files), 3))
        
        saved_paths = []
        for i, uploaded_file in enumerate(uploaded_files):
            with cols[i % 3]:
                # Display image
                image = Image.open(uploaded_file)
                st.image(image, caption=uploaded_file.name, use_column_width=True)
                
                # Save file
                try:
                    file_bytes = uploaded_file.getvalue()
                    saved_path = file_manager.save_uploaded_file(
                        file_bytes, uploaded_file.name, st.session_state.session_id
                    )
                    saved_paths.append(saved_path)
                except Exception as e:
                    st.error(f"Failed to save {uploaded_file.name}: {e}")
        
        # Combine with existing files
        existing_files = getattr(st.session_state, 'uploaded_files', [])
        all_files = existing_files + saved_paths
        st.session_state.uploaded_files = all_files
        
        st.success(f"Uploaded {len(saved_paths)} new images! Total: {len(all_files)} images")
        
        return all_files
    
    # Return existing files if no new uploads
    return getattr(st.session_state, 'uploaded_files', [])

def render_ingredient_input():
    """Render additional ingredient input"""
    st.header("🥕 Additional Ingredients")
    st.markdown("Add any ingredients not visible in photos or that you plan to buy")
    
    # Text area for ingredient list
    ingredient_text = st.text_area(
        "Enter ingredients (one per line):",
        height=100,
        placeholder="tomatoes\nchicken breast\nolive oil\ngarlic\n..."
    )
    
    if ingredient_text:
        # Parse ingredients
        ingredients = [ing.strip() for ing in ingredient_text.split('\n') if ing.strip()]
        st.session_state.additional_ingredients = ingredients
        
        if ingredients:
            st.success(f"Added {len(ingredients)} ingredients")
            
            # Display ingredients as tags
            ingredient_tags = " • ".join(ingredients[:10])  # Show first 10
            if len(ingredients) > 10:
                ingredient_tags += f" • ... and {len(ingredients) - 10} more"
            st.markdown(f"**Ingredients:** {ingredient_tags}")
    
    return st.session_state.additional_ingredients

def render_constraints():
    """Render cooking constraints and preferences"""
    st.header("⚙️ Cooking Preferences")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Dietary restrictions
        st.subheader("Dietary Restrictions")
        dietary_restrictions = []
        
        for restriction in DietaryRestriction:
            if st.checkbox(restriction.value.replace("_", " ").title(), key=f"diet_{restriction.value}"):
                dietary_restrictions.append(restriction)
        
        # Cuisine preference
        st.subheader("Cuisine Preference")
        cuisine_preference = st.selectbox(
            "Preferred cuisine (optional):",
            ["Any", "Italian", "Chinese", "Mexican", "Indian", "French", "Japanese", "Mediterranean", "American"]
        )
        if cuisine_preference == "Any":
            cuisine_preference = None
    
    with col2:
        # Time and budget constraints
        st.subheader("Time & Budget")
        
        max_prep_time = st.slider(
            "Maximum prep time (minutes):",
            min_value=15,
            max_value=180,
            value=60,
            step=15
        )
        
        budget_limit = st.number_input(
            "Budget for additional ingredients ($):",
            min_value=0.0,
            max_value=100.0,
            value=20.0,
            step=5.0
        )
        
        servings_needed = st.slider(
            "Number of servings:",
            min_value=1,
            max_value=12,
            value=4,
            step=1
        )
    
    return {
        "dietary_restrictions": dietary_restrictions,
        "cuisine_preference": cuisine_preference,
        "max_prep_time": max_prep_time,
        "budget_limit": budget_limit,
        "servings_needed": servings_needed
    }

def create_pantry_state(uploaded_files: List[str], additional_ingredients: List[str], 
                       constraints: Dict[str, Any]) -> PantryState:
    """Create PantryState from user inputs"""
    state = PantryState(session_id=st.session_state.session_id)
    
    # Set user inputs
    state.uploaded_images = uploaded_files
    state.additional_ingredients = additional_ingredients
    state.dietary_restrictions = constraints["dietary_restrictions"]
    state.cuisine_preference = constraints["cuisine_preference"]
    state.max_prep_time = constraints["max_prep_time"]
    state.budget_limit = constraints["budget_limit"]
    state.servings_needed = constraints["servings_needed"]
    
    return state

def render_processing_status(orchestrator: ChefOrchestrator):
    """Render processing status and progress"""
    status_info = orchestrator.get_processing_status(st.session_state.session_id)
    
    if status_info["status"] == "not_found":
        return False
    
    # Update session state
    st.session_state.processing_status = status_info["status"]
    
    # Display progress
    progress = status_info["progress"] / 100.0
    st.progress(progress)
    
    # Status message
    status_messages = {
        "initial": "Ready to start processing",
        "pantry_analysis": "🔍 Analyzing pantry images...",
        "pantry_complete": "✅ Pantry analysis complete",
        "recipe_generation": "👨‍🍳 Generating recipes...",
        "recipe_complete": "✅ Recipe generation complete",
        "recipe_evaluation": "🧐 Evaluating recipe quality...",
        "evaluation_complete": "✅ Recipe evaluation complete",
        "complete": "🎉 All done! Recipes ready!",
        "error": "❌ Processing error occurred",
        "pantry_error": "❌ Pantry analysis failed",
        "recipe_error": "❌ Recipe generation failed",
        "evaluation_error": "❌ Recipe evaluation failed"
    }
    
    message = status_messages.get(status_info["status"], "Processing...")
    st.markdown(f"**Status:** {message}")
    
    # Additional info
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Ingredients", status_info["ingredients_count"])
    with col2:
        st.metric("Recipes Generated", status_info["recipes_count"])
    with col3:
        st.metric("Approved Recipes", status_info["approved_recipes"])
    
    return status_info["status"] == "complete"

def render_results(orchestrator: ChefOrchestrator):
    """Render final results"""
    results = orchestrator.get_final_results(st.session_state.session_id)
    
    if not results:
        st.warning("Results not available yet")
        return
    
    st.header("🍽️ Your Personalized Recipes")
    
    # Summary
    summary = results["processing_summary"]
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Ingredients", summary["total_ingredients"])
    with col2:
        st.metric("Recipes Generated", summary["total_recipes"])
    with col3:
        st.metric("Approved Recipes", summary["approved_recipes"])
    
    # Display recipes
    if results["recipes"]:
        for i, recipe_result in enumerate(results["recipes"]):
            recipe = recipe_result["recipe"]
            critique = recipe_result["critique"]
            approved = recipe_result["approved"]
            score = recipe_result["overall_score"]
            
            # Recipe card
            with st.expander(f"{'✅' if approved else '⚠️'} {recipe['name']} (Score: {score:.1f}/10)", 
                           expanded=(i == 0)):  # Expand first recipe
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    # Recipe details
                    st.markdown(f"**Description:** {recipe['description']}")
                    st.markdown(f"**Servings:** {recipe['servings']} | **Prep Time:** {recipe['prep_time_minutes']} min | **Difficulty:** {recipe['difficulty']}")
                    
                    if recipe.get('cuisine_type'):
                        st.markdown(f"**Cuisine:** {recipe['cuisine_type']}")
                    
                    # Ingredients
                    st.markdown("**Ingredients:**")
                    for ingredient in recipe['ingredients']:
                        # Handle both dict and string formats
                        if isinstance(ingredient, dict):
                            name = ingredient.get('name', 'Unknown ingredient')
                            quantity = ingredient.get('quantity', '')
                            available = ingredient.get('available', True)
                            
                            # Format ingredient line
                            availability_icon = "✅" if available else "🛒"
                            ingredient_text = f"{availability_icon} **{quantity}** {name}"
                            
                            st.markdown(f"• {ingredient_text}")
                        else:
                            # Handle string format (fallback)
                            st.markdown(f"• {ingredient}")
                    
                    # Instructions
                    st.markdown("**Instructions:**")
                    for j, instruction in enumerate(recipe['instructions'], 1):
                        st.markdown(f"{j}. {instruction}")
                
                with col2:
                    # Critique and scores
                    st.markdown("**Quality Assessment:**")
                    
                    # Score bars
                    aspects = [
                        ("Overall", score),
                        ("Ingredient Use", critique.get("ingredient_utilization", 0)),
                        ("Nutrition", critique.get("nutritional_balance", 0)),
                        ("Feasibility", critique.get("feasibility", 0)),
                        ("Flavor Harmony", critique.get("flavor_harmony", 0))
                    ]
                    
                    for aspect, aspect_score in aspects:
                        st.metric(aspect, f"{aspect_score:.1f}/10")
                    
                    # Strengths and suggestions
                    if critique.get("strengths"):
                        st.markdown("**Strengths:**")
                        for strength in critique["strengths"][:3]:  # Show top 3
                            st.markdown(f"• {strength}")
                    
                    if critique.get("suggestions") and not approved:
                        st.markdown("**Suggestions:**")
                        for suggestion in critique["suggestions"][:3]:  # Show top 3
                            st.markdown(f"• {suggestion}")
                
                # Nutrition info if available
                if recipe.get("nutrition"):
                    nutrition = recipe["nutrition"]
                    st.markdown("**Nutrition (per serving):**")
                    
                    nut_cols = st.columns(4)
                    with nut_cols[0]:
                        if nutrition.get("calories"):
                            st.metric("Calories", nutrition["calories"])
                    with nut_cols[1]:
                        if nutrition.get("protein_g"):
                            st.metric("Protein", f"{nutrition['protein_g']}g")
                    with nut_cols[2]:
                        if nutrition.get("carbs_g"):
                            st.metric("Carbs", f"{nutrition['carbs_g']}g")
                    with nut_cols[3]:
                        if nutrition.get("fat_g"):
                            st.metric("Fat", f"{nutrition['fat_g']}g")
    
    else:
        st.warning("No recipes were generated. Please try with different ingredients or constraints.")

def main():
    """Main Streamlit application"""
    try:
        # Initialize session
        initialize_session()
        
        # Render header
        render_header()
        
        # Get orchestrator
        orchestrator = get_orchestrator()
        
        # Always show the input form first
        show_input_form = True
        
        # If we have results, we'll show them after the input form
        show_results = st.session_state.processing_status == "complete"
        
        # Check if processing is in progress (but don't return, show form too)
        if st.session_state.processing_status not in ["initial", "error", "complete"]:
            st.header("🔄 Processing Your Request")
            
            # Show status and auto-refresh
            is_complete = render_processing_status(orchestrator)
            
            if is_complete:
                st.success("Processing complete! Refreshing results...")
                time.sleep(2)
                st.rerun()
            else:
                # Auto-refresh every 3 seconds
                time.sleep(3)
                st.rerun()
        
        # Main input form (always show)
        with st.form("recipe_request_form"):
            # Image upload
            uploaded_files = render_image_upload()
            
            # Additional ingredients
            additional_ingredients = render_ingredient_input()
            
            # Constraints
            constraints = render_constraints()
            
            # Submit button
            submitted = st.form_submit_button("🚀 Generate Recipes", type="primary")
            
            if submitted:
                # Validate inputs
                if not uploaded_files and not additional_ingredients:
                    st.error("Please upload at least one image or add some ingredients!")
                    return
                
                # Create state and start processing
                state = create_pantry_state(uploaded_files, additional_ingredients, constraints)
                
                # Start processing in background
                st.session_state.processing_status = "pantry_analysis"
                
                # Show processing message
                st.success("Starting recipe generation! This may take a few minutes...")
                
                # Process the request
                try:
                    final_state = orchestrator.process_recipe_request(state)
                    st.session_state.processing_status = final_state.processing_stage
                    
                    # Refresh to show results
                    time.sleep(1)
                    st.rerun()
                
                except Exception as e:
                    st.error(f"Processing failed: {str(e)}")
                    logger.error(f"Processing failed: {e}")
                    st.session_state.processing_status = "error"
        
        # Show results if available (after the input form)
        if show_results:
            st.divider()
            st.header("🍳 Your Recipe Recommendations")
            render_results(orchestrator)
            
            # Option to start over
            if st.button("🔄 Start New Recipe Session", type="secondary"):
                # Clear session state
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
    
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        logger.error(f"Application error: {e}")

if __name__ == "__main__":
    main()
