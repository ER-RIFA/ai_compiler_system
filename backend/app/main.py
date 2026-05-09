"""
FastAPI application for the code generation system.
Exposes the pipeline as REST endpoints.
"""

import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import logging

from app.stages.pipeline import CodeGenerationPipeline
from app.schemas.models import GeneratedConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="AI Code Generation Platform",
    description="Compiler-like system for generating complete applications from natural language",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pipeline
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise ValueError("GOOGLE_API_KEY environment variable not set. Get a free key at aistudio.google.com/apikey")

pipeline = CodeGenerationPipeline(api_key)


# ============================================================================
# Models
# ============================================================================

class GenerateRequest(BaseModel):
    """Request to generate application configuration."""
    prompt: str
    max_retries: int = 2


class GenerateResponse(BaseModel):
    """Response with generated configuration."""
    success: bool
    generation_id: str
    config: Optional[dict] = None
    error: Optional[str] = None
    metadata: dict


# ============================================================================
# Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """
    Generate a complete application configuration from a natural language prompt.
    
    This endpoint runs the complete pipeline:
    1. Intent Extraction
    2. System Design
    3. Schema Generation
    4. Refinement & Validation
    
    Returns the complete, validated configuration ready for code generation.
    """
    
    try:
        logger.info(f"Generating config for prompt: {request.prompt[:100]}...")
        
        config, metadata = pipeline.generate(request.prompt, max_retries=request.max_retries)
        
        # Convert config to dict for JSON serialization
        config_dict = config.model_dump(mode='json')
        
        logger.info(f"Generation successful: {metadata['generation_id']}")
        
        return GenerateResponse(
            success=True,
            generation_id=metadata['generation_id'],
            config=config_dict,
            metadata=metadata
        )
    
    except Exception as e:
        logger.error(f"Generation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__
            }
        )


@app.post("/api/validate")
async def validate(config: dict):
    """
    Validate an existing configuration.
    
    Can be used to validate manually-created or modified configurations.
    """
    
    try:
        from app.validation.validator import SchemaValidator
        
        # Attempt to parse as GeneratedConfig
        config_obj = GeneratedConfig(**config)
        
        validator = SchemaValidator()
        result = validator.validate_full_config(config_obj)
        
        return {
            "valid": result.valid,
            "issues": [
                {
                    "severity": issue.severity,
                    "stage": issue.stage,
                    "field": issue.field,
                    "message": issue.message,
                    "suggestion": issue.suggestion
                }
                for issue in result.issues
            ]
        }
    
    except Exception as e:
        logger.error(f"Validation failed: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@app.get("/api/schema")
async def get_schema():
    """
    Get the JSON schema for GeneratedConfig.
    Useful for frontend validation and documentation.
    """
    return GeneratedConfig.model_json_schema()


@app.get("/api/examples")
async def get_examples():
    """Get example prompts and their expected outputs."""
    
    examples = [
        {
            "category": "SaaS",
            "prompt": "Build a project management tool with tasks, teams, comments, and real-time notifications",
            "description": "Complex multi-entity system with real-time features"
        },
        {
            "category": "E-commerce",
            "prompt": "Create an online store with products, categories, shopping cart, checkout, and inventory management",
            "description": "E-commerce with inventory tracking"
        },
        {
            "category": "CRM",
            "prompt": "Build a CRM for managing customer contacts, sales pipeline, deals, and activity history",
            "description": "Customer relationship management system"
        },
        {
            "category": "Marketplace",
            "prompt": "Create a peer-to-peer marketplace where sellers can list items, buyers can search and purchase, with ratings and reviews",
            "description": "Two-sided marketplace platform"
        },
        {
            "category": "Social",
            "prompt": "Build a social platform with user profiles, posts, comments, likes, and follower system",
            "description": "Social networking features"
        }
    ]
    
    return {"examples": examples}


@app.get("/docs")
async def docs():
    """API documentation."""
    return {
        "title": "AI Code Generation Platform",
        "version": "1.0.0",
        "endpoints": [
            {
                "method": "POST",
                "path": "/api/generate",
                "description": "Generate complete app config from prompt",
                "parameters": {
                    "prompt": "Natural language description",
                    "max_retries": "Maximum retry attempts (default: 2)"
                }
            },
            {
                "method": "POST",
                "path": "/api/validate",
                "description": "Validate a configuration"
            },
            {
                "method": "GET",
                "path": "/api/schema",
                "description": "Get JSON schema for config"
            },
            {
                "method": "GET",
                "path": "/api/examples",
                "description": "Get example prompts"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
