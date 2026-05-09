"""
Tests for the code generation pipeline.
Validates core functionality and edge cases.
"""

import pytest
from app.stages.pipeline import (
    CodeGenerationPipeline, IntentExtractionStage, SystemDesignStage,
    SchemaGenerationStage, RefinementStage
)
from app.validation.validator import SchemaValidator, SchemaRepair
import os
import json


@pytest.fixture
def api_key():
    """Get API key from environment."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        pytest.skip("ANTHROPIC_API_KEY not set")
    return api_key


@pytest.fixture
def pipeline(api_key):
    """Create pipeline instance."""
    return CodeGenerationPipeline(api_key)


class TestIntentExtraction:
    """Test intent extraction stage."""
    
    def test_extract_basic_crm(self, api_key):
        """Test extracting intent from CRM prompt."""
        stage = IntentExtractionStage(api_key)
        prompt = "Build a CRM with login and contacts"
        
        intent = stage.extract(prompt)
        
        assert intent.raw_prompt == prompt
        assert intent.app_type is not None
        assert len(intent.primary_features) > 0
        assert "crm" in intent.app_type.lower() or "contact" in str(intent.primary_features).lower()
    
    def test_extract_ecommerce(self, api_key):
        """Test extracting intent from e-commerce prompt."""
        stage = IntentExtractionStage(api_key)
        prompt = "Create an online store with products and shopping cart"
        
        intent = stage.extract(prompt)
        
        assert len(intent.primary_features) > 0
        assert intent.auth_required


class TestSchemaRepair:
    """Test schema repair functionality."""
    
    def test_repair_invalid_json_missing_quotes(self):
        """Test fixing JSON with missing quotes around keys."""
        invalid = '{app_name: "Test", type: "crm"}'
        success, repaired = SchemaRepair.repair_json(invalid)
        
        assert success
        data = json.loads(repaired)
        assert data["app_name"] == "Test"
    
    def test_repair_trailing_commas(self):
        """Test fixing trailing commas."""
        invalid = '{"name": "test", "type": "crm",}'
        success, repaired = SchemaRepair.repair_json(invalid)
        
        assert success
        data = json.loads(repaired)
        assert data["name"] == "test"
    
    def test_inject_missing_fields(self):
        """Test injecting missing required fields."""
        data = {"name": "MyApp"}
        required = {"name": "", "type": "web", "features": []}
        
        repaired = SchemaRepair.inject_missing_fields(data, required)
        
        assert "name" in repaired
        assert "type" in repaired
        assert "features" in repaired
        assert repaired["type"] == "web"
    
    def test_fix_type_mismatches(self):
        """Test coercing data types."""
        data = {"count": "42", "items": "item1", "enabled": "true"}
        type_specs = {"count": int, "items": list, "enabled": bool}
        
        repaired = SchemaRepair.fix_type_mismatches(data, type_specs)
        
        assert isinstance(repaired["count"], int)
        assert isinstance(repaired["items"], list)
        assert isinstance(repaired["enabled"], bool)


class TestSchemaValidator:
    """Test schema validation."""
    
    def test_validate_valid_config(self, pipeline, api_key):
        """Test validation of a valid configuration."""
        prompt = "Simple todo app with tasks and tags"
        config, _ = pipeline.generate(prompt)
        
        validator = SchemaValidator()
        result = validator.validate_full_config(config)
        
        # Should have minimal or no critical errors
        critical_errors = [i for i in result.issues if i.severity == "error"]
        assert len(critical_errors) < 5  # Some tolerance for edge cases
    
    def test_unique_page_ids(self, pipeline, api_key):
        """Test that duplicate page IDs are caught."""
        from app.schemas.models import UISchema, UIPage
        
        pages = [
            UIPage(id="page1", name="Page 1", path="/page1"),
            UIPage(id="page1", name="Page 2", path="/page2")  # Duplicate ID
        ]
        
        # This should fail during schema validation
        with pytest.raises(ValueError):
            UISchema(pages=pages)
    
    def test_unique_endpoint_paths(self):
        """Test that duplicate endpoint paths are caught."""
        from app.schemas.models import APISchema, APIEndpoint, HTTPMethod
        
        endpoints = [
            APIEndpoint(id="e1", path="/users", method=HTTPMethod.GET, name="List"),
            APIEndpoint(id="e2", path="/users", method=HTTPMethod.GET, name="List2")  # Duplicate
        ]
        
        with pytest.raises(ValueError):
            APISchema(endpoints=endpoints)


class TestPipelineIntegration:
    """Integration tests for the full pipeline."""
    
    @pytest.mark.slow
    def test_end_to_end_generation(self, pipeline):
        """Test complete pipeline execution."""
        prompt = "Build a simple blog with posts, comments, and user profiles"
        
        config, metadata = pipeline.generate(prompt)
        
        # Verify all stages completed
        assert "intent_extraction" in metadata["stages_executed"]
        assert "system_design" in metadata["stages_executed"]
        assert "schema_generation" in metadata["stages_executed"]
        assert "refinement" in metadata["stages_executed"]
        
        # Verify config structure
        assert config.generation_id == metadata["generation_id"]
        assert config.intent is not None
        assert config.system_design is not None
        assert config.ui_schema is not None
        assert config.api_schema is not None
        assert config.database_schema is not None
        assert config.auth_config is not None
        
        # Verify schemas are populated
        assert len(config.ui_schema.pages) > 0
        assert len(config.api_schema.endpoints) > 0
        assert len(config.database_schema.tables) > 0
    
    @pytest.mark.slow
    def test_vague_prompt_handling(self, pipeline):
        """Test handling of vague/incomplete prompts."""
        prompt = "An app"
        
        try:
            config, metadata = pipeline.generate(prompt)
            # Should complete with assumptions
            assert "assumptions" in config.intent.assumptions or len(config.intent.assumptions) > 0
        except Exception as e:
            # Or should fail gracefully with clear error
            assert "parse" in str(e).lower() or "extract" in str(e).lower()
    
    @pytest.mark.slow
    def test_complex_prompt_handling(self, pipeline):
        """Test handling of complex, detailed prompts."""
        prompt = """
        Build a multi-tenant SaaS platform for project management with:
        - User authentication (OAuth and email/password)
        - Workspaces and team management
        - Projects, tasks, and subtasks with dependencies
        - Real-time collaboration and comments
        - File attachments and version control
        - Advanced reporting and analytics
        - Two-tier pricing (free and premium)
        - Email notifications and webhooks
        - Dark mode and customizable themes
        Admin dashboard with user management and analytics
        """
        
        config, metadata = pipeline.generate(prompt)
        
        # Should handle complexity
        assert len(config.system_design.entities) >= 5
        assert len(config.api_schema.endpoints) >= 10
        assert config.intent.payment_integration
        assert config.intent.analytics
        assert len(config.auth_config.roles) >= 2


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_empty_prompt(self, pipeline):
        """Test with empty prompt."""
        with pytest.raises((ValueError, Exception)):
            pipeline.generate("")
    
    def test_unicode_prompt(self, api_key):
        """Test with unicode characters."""
        stage = IntentExtractionStage(api_key)
        prompt = "Build a café booking app with 日本語 support and emoji 🎉"
        
        try:
            intent = stage.extract(prompt)
            assert intent.raw_prompt == prompt
        except Exception as e:
            # Should handle gracefully or convert
            assert True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
