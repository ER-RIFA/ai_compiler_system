"""
Core data models for the code generation system.
These models enforce strict schema contracts across all pipeline stages.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Literal, Union
from pydantic import BaseModel, Field, field_validator, model_validator
from enum import Enum


class ComponentType(str, Enum):
    """Valid UI component types."""
    BUTTON = "button"
    INPUT = "input"
    TEXT = "text"
    FORM = "form"
    TABLE = "table"
    CARD = "card"
    MODAL = "modal"
    DROPDOWN = "dropdown"
    CHECKBOX = "checkbox"
    TEXTAREA = "textarea"
    SECTION = "section"
    LAYOUT = "layout"


class FieldType(str, Enum):
    """Valid data field types."""
    STRING = "string"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    DECIMAL = "decimal"
    DATE = "date"
    DATETIME = "datetime"
    EMAIL = "email"
    UUID = "uuid"
    ENUM = "enum"
    JSON = "json"
    ARRAY = "array"


class HTTPMethod(str, Enum):
    """Valid HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


class AccessLevel(str, Enum):
    """Access control levels."""
    PUBLIC = "public"
    AUTHENTICATED = "authenticated"
    ADMIN = "admin"
    OWNER = "owner"


# ============================================================================
# Intent Models
# ============================================================================

class UserIntent(BaseModel):
    """Structured user intent extracted from natural language."""
    raw_prompt: str = Field(..., description="Original user input")
    app_type: str = Field(..., description="Type of application (CRM, E-commerce, etc)")
    primary_features: List[str] = Field(..., description="Main features required")
    auth_required: bool = Field(default=True, description="Whether authentication is needed")
    payment_integration: bool = Field(default=False, description="Whether payments are needed")
    analytics: bool = Field(default=False, description="Whether analytics is needed")
    roles: List[str] = Field(default=[], description="User roles mentioned")
    constraints: List[str] = Field(default=[], description="Business constraints")
    assumptions: List[str] = Field(default=[], description="Assumptions made by the system")


# ============================================================================
# System Design Models
# ============================================================================

class Entity(BaseModel):
    """Domain entity definition."""
    name: str = Field(..., description="Entity name (e.g., User, Product)")
    description: str = Field(default="", description="What this entity represents")
    fields: Dict[str, "EntityField"] = Field(default_factory=dict, description="Fields in this entity")
    relationships: List["Relationship"] = Field(default=[], description="Relations to other entities")


class EntityField(BaseModel):
    """Entity field definition."""
    name: str
    type: FieldType
    required: bool = True
    description: str = ""
    enum_values: Optional[List[str]] = None
    constraints: List[str] = Field(default=[], description="e.g., min_length, max_length")


class Relationship(BaseModel):
    """Relationship between entities."""
    type: Literal["one_to_one", "one_to_many", "many_to_many"]
    target_entity: str
    cascade_delete: bool = False
    description: str = ""


class Role(BaseModel):
    """User role definition."""
    name: str
    description: str = ""
    permissions: List[str] = Field(default=[], description="Actions this role can perform")


class SystemDesign(BaseModel):
    """High-level system architecture."""
    app_name: str
    description: str
    entities: List[Entity] = Field(default=[], description="Domain entities")
    roles: List[Role] = Field(default=[], description="User roles and permissions")
    features: List[str] = Field(default=[], description="Major features")
    authentication_type: Literal["jwt", "session", "oauth", "custom"] = "jwt"
    database_type: Literal["postgres", "mysql", "mongodb"] = "postgres"


# ============================================================================
# Schema Models
# ============================================================================

class UIComponent(BaseModel):
    """Single UI component."""
    id: str = Field(..., description="Unique component ID")
    type: ComponentType
    label: Optional[str] = None
    placeholder: Optional[str] = None
    bound_to: Optional[str] = None  # Binds to API field
    validation: Optional[Dict[str, Any]] = None
    required: bool = False
    properties: Dict[str, Any] = Field(default_factory=dict)


class UIPage(BaseModel):
    """Single page/view in the application."""
    id: str = Field(..., description="Unique page ID")
    name: str = Field(..., description="Page name (e.g., Dashboard, Login)")
    path: str = Field(..., description="URL path (e.g., /dashboard)")
    components: List[UIComponent] = Field(default=[], description="Components on this page")
    required_role: AccessLevel = AccessLevel.AUTHENTICATED
    description: str = ""


class UISchema(BaseModel):
    """Complete UI schema."""
    pages: List[UIPage] = Field(..., description="All pages in the app")
    components: Dict[str, UIComponent] = Field(default_factory=dict, description="Reusable components")
    
    @model_validator(mode="after")
    def validate_page_ids_unique(self):
        """Ensure all page IDs are unique."""
        page_ids = [p.id for p in self.pages]
        if len(page_ids) != len(set(page_ids)):
            raise ValueError("Page IDs must be unique")
        return self


class APIParameter(BaseModel):
    """API request/response parameter."""
    name: str
    type: FieldType
    required: bool = True
    description: str = ""
    schema_ref: Optional[str] = None  # Reference to entity field


class APIEndpoint(BaseModel):
    """Single API endpoint."""
    id: str = Field(..., description="Unique endpoint ID")
    path: str = Field(..., description="URL path (e.g., /api/users)")
    method: HTTPMethod
    name: str = Field(..., description="Human-readable name")
    description: str = ""
    parameters: List[APIParameter] = Field(default=[], description="Input parameters")
    response_schema: Optional[str] = None  # Entity name
    required_role: AccessLevel = AccessLevel.AUTHENTICATED
    validation_rules: Dict[str, Any] = Field(default_factory=dict)


class APISchema(BaseModel):
    """Complete API schema."""
    base_url: str = "/api"
    version: str = "1.0.0"
    endpoints: List[APIEndpoint] = Field(..., description="All API endpoints")
    
    @model_validator(mode="after")
    def validate_endpoint_paths_unique(self):
        """Ensure endpoint paths + methods are unique."""
        signatures = [(e.path, e.method) for e in self.endpoints]
        if len(signatures) != len(set(signatures)):
            raise ValueError("Endpoint paths + methods must be unique")
        return self


class DBTable(BaseModel):
    """Database table schema."""
    name: str = Field(..., description="Table name")
    entity_ref: Optional[str] = None  # Reference to entity
    columns: Dict[str, "EntityField"] = Field(..., description="Column definitions")
    primary_key: str = "id"
    indexes: List[List[str]] = Field(default=[], description="Composite indexes")
    constraints: Dict[str, Any] = Field(default_factory=dict)


class DatabaseSchema(BaseModel):
    """Complete database schema."""
    tables: List[DBTable] = Field(..., description="All tables")
    
    @model_validator(mode="after")
    def validate_table_names_unique(self):
        """Ensure all table names are unique."""
        table_names = [t.name for t in self.tables]
        if len(table_names) != len(set(table_names)):
            raise ValueError("Table names must be unique")
        return self


class AuthConfig(BaseModel):
    """Authentication and authorization configuration."""
    type: Literal["jwt", "session", "oauth"] = "jwt"
    jwt_secret: Optional[str] = None
    token_expiry_hours: int = 24
    roles: List[Role] = Field(default=[], description="Available roles")
    permissions: Dict[str, List[str]] = Field(default_factory=dict, description="role -> permissions map")
    password_rules: Dict[str, Any] = Field(
        default_factory=lambda: {"min_length": 8, "require_uppercase": True, "require_numbers": True}
    )


# ============================================================================
# Complete Generation Output
# ============================================================================

class GeneratedConfig(BaseModel):
    """Complete, validated configuration for app generation."""
    generation_id: str = Field(..., description="Unique generation ID")
    intent: UserIntent
    system_design: SystemDesign
    ui_schema: UISchema
    api_schema: APISchema
    database_schema: DatabaseSchema
    auth_config: AuthConfig
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "generation_id": "gen_123456",
                "intent": {"raw_prompt": "Build a CRM"},
                "system_design": {"app_name": "My CRM"},
                "ui_schema": {"pages": []},
                "api_schema": {"endpoints": []},
                "database_schema": {"tables": []},
                "auth_config": {"type": "jwt"},
                "metadata": {}
            }
        }


# ============================================================================
# Validation & Repair Models
# ============================================================================

class ValidationIssue(BaseModel):
    """Single validation issue found during checks."""
    severity: Literal["error", "warning", "info"]
    stage: str  # Which stage this came from
    field: str  # Which field has the issue
    message: str
    suggestion: Optional[str] = None


class ValidationResult(BaseModel):
    """Result of validation checks."""
    valid: bool
    issues: List[ValidationIssue] = Field(default=[], description="Issues found")
    repair_attempted: bool = False
    repair_success: bool = False
    errors_fixed: Dict[str, str] = Field(default_factory=dict)


# ============================================================================
# Generation Execution Models
# ============================================================================

class ExecutionTest(BaseModel):
    """Test execution result."""
    test_name: str
    passed: bool
    details: str


class GenerationMetrics(BaseModel):
    """Metrics about the generation process."""
    generation_id: str
    prompt: str
    timestamp: str
    duration_seconds: float
    total_retries: int
    stages_executed: List[str]
    validation_issues_found: int
    validation_issues_fixed: int
    execution_tests_passed: int
    execution_tests_total: int
    cost_usd: float = 0.0
