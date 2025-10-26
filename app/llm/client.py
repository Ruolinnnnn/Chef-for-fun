"""
Thin wrapper over OpenAI-compatible API client.
Handles authentication, retries, and response formatting.
"""

import os
import json
import time
import base64
from typing import Dict, Any, List, Optional, Union
from openai import OpenAI
from loguru import logger
import requests
from PIL import Image
import io


class LLMClient:
    """
    Unified client for LLM API calls with retry logic and error handling.
    Supports both text and vision models.
    """
    
    def __init__(self):
        self.api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.default_model = os.getenv("DEFAULT_MODEL", "gpt-4o")
        self.vision_model = os.getenv("VISION_MODEL", "gpt-4o")
        self.max_retries = int(os.getenv("MAX_RETRIES", "3"))
        self.request_timeout = int(os.getenv("REQUEST_TIMEOUT", "30"))
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        
        # Initialize OpenAI client
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.api_base
        )
        
        logger.info(f"LLM Client initialized with base URL: {self.api_base}")
    
    def _encode_image(self, image_path: str, max_size: int = 1024) -> str:
        """
        Encode image to base64 with optional resizing.
        
        Args:
            image_path: Path to image file
            max_size: Maximum dimension for resizing
            
        Returns:
            Base64 encoded image string with data URL format
        """
        try:
            # Simple base64 encoding following reference implementation
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode("utf-8")
                return f"data:image/jpeg;base64,{base64_image}"
        
        except Exception as e:
            logger.error(f"Image encoding failed: {e}")
            return None
    
    def _make_request_with_retry(self, messages: List[Dict], model: str = None, 
                                response_format: Dict = None, **kwargs) -> Dict[str, Any]:
        """
        Make API request with retry logic.
        
        Args:
            messages: List of message dictionaries
            model: Model to use (defaults to default_model)
            response_format: Response format specification
            **kwargs: Additional parameters
            
        Returns:
            API response dictionary
        """
        model = model or self.default_model
        
        for attempt in range(self.max_retries):
            try:
                request_params = {
                    "model": model,
                    "messages": messages,
                    "timeout": self.request_timeout,
                    **kwargs
                }
                
                # Add response format if specified
                if response_format:
                    request_params["response_format"] = response_format
                
                logger.debug(f"Making API request (attempt {attempt + 1}/{self.max_retries})")
                
                response = self.client.chat.completions.create(**request_params)
                
                # Convert to dictionary for easier handling
                result = {
                    "content": response.choices[0].message.content,
                    "model": response.model,
                    "usage": {
                        "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                        "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                        "total_tokens": response.usage.total_tokens if response.usage else 0
                    }
                }
                
                logger.debug(f"API request successful. Tokens used: {result['usage']['total_tokens']}")
                return result
            
            except Exception as e:
                logger.warning(f"API request attempt {attempt + 1} failed: {e}")
                
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"All {self.max_retries} attempts failed")
                    raise
    
    def generate_text(self, prompt: str, system_prompt: str = None, 
                     model: str = None, json_mode: bool = False, **kwargs) -> str:
        """
        Generate text response from prompt.
        
        Args:
            prompt: User prompt
            system_prompt: System prompt (optional)
            model: Model to use
            json_mode: Whether to request JSON response format
            **kwargs: Additional parameters
            
        Returns:
            Generated text response
        """
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        response_format = {"type": "json_object"} if json_mode else None
        
        result = self._make_request_with_retry(
            messages=messages,
            model=model,
            response_format=response_format,
            **kwargs
        )
        
        return result["content"]
    
    def analyze_image(self, image_path: str, prompt: str, system_prompt: str = None,
                     model: str = None, json_mode: bool = False, **kwargs) -> str:
        """
        Analyze image with text prompt.
        
        Args:
            image_path: Path to image file
            prompt: Text prompt for analysis
            system_prompt: System prompt (optional)
            model: Model to use (defaults to vision_model)
            json_mode: Whether to request JSON response format
            **kwargs: Additional parameters
            
        Returns:
            Analysis result as text
        """
        model = model or self.vision_model
        
        # Encode image
        image_data = self._encode_image(image_path)
        
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        # Create message with image and text
        user_message = {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_data}}
            ]
        }
        messages.append(user_message)
        
        response_format = {"type": "json_object"} if json_mode else None
        
        result = self._make_request_with_retry(
            messages=messages,
            model=model,
            response_format=response_format,
            **kwargs
        )
        
        return result["content"]
    
    def generate_structured_response(self, prompt: str, system_prompt: str = None,
                                   schema_class = None, model: str = None, **kwargs) -> Dict[str, Any]:
        """
        Generate structured JSON response and validate against schema.
        
        Args:
            prompt: User prompt
            system_prompt: System prompt
            schema_class: Pydantic model class for validation
            model: Model to use
            **kwargs: Additional parameters
            
        Returns:
            Validated response as dictionary
        """
        # Generate JSON response
        response_text = self.generate_text(
            prompt=prompt,
            system_prompt=system_prompt,
            model=model,
            json_mode=True,
            **kwargs
        )
        
        try:
            # Check if response is empty or None
            if not response_text or response_text.strip() == "":
                logger.error("Empty response from LLM")
                raise ValueError("Empty response from LLM")
            
            # Log the raw response for debugging
            logger.debug(f"Raw LLM response: {response_text[:500]}...")
            
            # Try to clean up the response if it contains markdown code blocks
            cleaned_response = response_text.strip()
            if cleaned_response.startswith("```json"):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.endswith("```"):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()
            
            # Parse JSON
            response_data = json.loads(cleaned_response)
            
            # Validate with schema if provided
            if schema_class:
                validated = schema_class(**response_data)
                return validated.model_dump()
            
            return response_data
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Raw response (first 1000 chars): {response_text[:1000]}")
            logger.error(f"Cleaned response (first 1000 chars): {cleaned_response[:1000] if 'cleaned_response' in locals() else 'N/A'}")
            raise ValueError(f"Invalid JSON response from LLM: {e}")
        
        except Exception as e:
            logger.error(f"Schema validation failed: {e}")
            if 'response_data' in locals():
                logger.error(f"Response data: {response_data}")
            raise ValueError(f"Response validation failed: {e}")
    
    def analyze_image_structured(self, image_path: str, prompt: str, 
                               system_prompt: str = None, schema_class = None,
                               model: str = None, **kwargs) -> Dict[str, Any]:
        """
        Analyze image and return structured JSON response.
        
        Args:
            image_path: Path to image file
            prompt: Analysis prompt
            system_prompt: System prompt
            schema_class: Pydantic model class for validation
            model: Model to use
            **kwargs: Additional parameters
            
        Returns:
            Validated response as dictionary
        """
        # Generate JSON response
        response_text = self.analyze_image(
            image_path=image_path,
            prompt=prompt,
            system_prompt=system_prompt,
            model=model,
            json_mode=True,
            **kwargs
        )
        
        try:
            # Check if response is empty or None
            if not response_text or response_text.strip() == "":
                logger.error("Empty response from LLM")
                raise ValueError("Empty response from LLM")
            
            # Log the raw response for debugging
            logger.debug(f"Raw LLM response: {response_text[:500]}...")
            
            # Try to clean up the response if it contains markdown code blocks
            cleaned_response = response_text.strip()
            if cleaned_response.startswith("```json"):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.endswith("```"):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()
            
            # Parse JSON
            response_data = json.loads(cleaned_response)
            
            # Validate with schema if provided
            if schema_class:
                validated = schema_class(**response_data)
                return validated.model_dump()
            
            return response_data
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Raw response (first 1000 chars): {response_text[:1000]}")
            logger.error(f"Cleaned response (first 1000 chars): {cleaned_response[:1000] if 'cleaned_response' in locals() else 'N/A'}")
            raise ValueError(f"Invalid JSON response from LLM: {e}")
        
        except Exception as e:
            logger.error(f"Schema validation failed: {e}")
            if 'response_data' in locals():
                logger.error(f"Response data: {response_data}")
            raise ValueError(f"Response validation failed: {e}")
