"""
Validation and repair engine for the code generation system.
This is the most critical component - handles:
- Invalid JSON
- Missing keys
- Hallucinated fields
- Schema mismatches
- Logical inconsistencies
"""

import json
import re
from typing import Any, Dict, List, Tuple, Optional
from app.schemas.models import (
    GeneratedConfig, ValidationIssue, ValidationResult,
    UISchema, APISchema, DatabaseSchema, Entity, APIEndpoint, UIPage
)


class SchemaValidator:
    """Validates generated schemas for correctness and consistency."""
    
    def __init__(self):
        self.issues: List[ValidationIssue] = []
        self.config: Optional[GeneratedConfig] = None
    
    def validate_full_config(self, config: GeneratedConfig) -> ValidationResult:
        """Run all validation checks on the complete configuration."""
        self.issues = []
        self.config = config
        
        # Stage-specific validations
        self._validate_ui_schema(config.ui_schema)
        self._validate_api_schema(config.api_schema)
        self._validate_database_schema(config.database_schema)
        
        # Cross-layer consistency checks
        self._validate_ui_api_consistency()
        self._validate_api_db_consistency()
        self._validate_auth_consistency()
        
        return ValidationResult(
            valid=len([i for i in self.issues if i.severity == "error"]) == 0,
            issues=self.issues
        )
    
    def _validate_ui_schema(self, ui_schema: UISchema) -> None:
        """Validate UI schema internal consistency."""
        # Check page uniqueness
        page_ids = [p.id for p in ui_schema.pages]
        if len(page_ids) != len(set(page_ids)):
            self.issues.append(ValidationIssue(
                severity="error",
                stage="ui",
                field="pages",
                message="Duplicate page IDs found",
                suggestion="Ensure all page IDs are unique"
            ))
        
        # Check component types
        for page in ui_schema.pages:
            for comp in page.components:
                # Verify component type is valid
                if not hasattr(comp, 'type'):
                    self.issues.append(ValidationIssue(
                        severity="error",
                        stage="ui",
                        field=f"page.{page.id}.component.{comp.id}",
                        message=f"Component missing type",
                        suggestion=f"Set valid type for component {comp.id}"
                    ))
    
    def _validate_api_schema(self, api_schema: APISchema) -> None:
        """Validate API schema internal consistency."""
        # Check endpoint path + method uniqueness
        signatures = [(e.path, e.method) for e in api_schema.endpoints]
        duplicates = [s for s in signatures if signatures.count(s) > 1]
        if duplicates:
            self.issues.append(ValidationIssue(
                severity="error",
                stage="api",
                field="endpoints",
                message=f"Duplicate endpoint signatures: {duplicates}",
                suggestion="Ensure each path+method combination is unique"
            ))
        
        # Validate parameter types
        for endpoint in api_schema.endpoints:
            for param in endpoint.parameters:
                if not param.type:
                    self.issues.append(ValidationIssue(
                        severity="error",
                        stage="api",
                        field=f"endpoint.{endpoint.id}.param.{param.name}",
                        message="Parameter missing type",
                        suggestion=f"Specify type for parameter {param.name}"
                    ))
    
    def _validate_database_schema(self, db_schema: DatabaseSchema) -> None:
        """Validate database schema internal consistency."""
        # Check table name uniqueness
        table_names = [t.name for t in db_schema.tables]
        if len(table_names) != len(set(table_names)):
            self.issues.append(ValidationIssue(
                severity="error",
                stage="database",
                field="tables",
                message="Duplicate table names",
                suggestion="Ensure all table names are unique"
            ))
        
        # Check primary key exists
        for table in db_schema.tables:
            if table.primary_key not in table.columns:
                self.issues.append(ValidationIssue(
                    severity="error",
                    stage="database",
                    field=f"table.{table.name}",
                    message=f"Primary key '{table.primary_key}' not found in columns",
                    suggestion=f"Add column '{table.primary_key}' or specify existing column as primary key"
                ))
    
    def _validate_ui_api_consistency(self) -> None:
        """Ensure UI components bind to valid API fields."""
        if not self.config:
            return
        
        api_endpoints = {e.id: e for e in self.config.api_schema.endpoints}
        
        for page in self.config.ui_schema.pages:
            for comp in page.components:
                if comp.bound_to:
                    # Find if this field exists in API
                    found = any(
                        param.name == comp.bound_to
                        for endpoint in self.config.api_schema.endpoints
                        for param in endpoint.parameters
                    )
                    if not found:
                        self.issues.append(ValidationIssue(
                            severity="warning",
                            stage="ui_api_consistency",
                            field=f"page.{page.id}.component.{comp.id}",
                            message=f"Component bound to non-existent API field '{comp.bound_to}'",
                            suggestion="Bind to a valid API parameter or remove binding"
                        ))
    
    def _validate_api_db_consistency(self) -> None:
        """Ensure API response schemas map to database tables."""
        if not self.config:
            return
        
        table_names = {t.name for t in self.config.database_schema.tables}
        entity_names = {e.name for e in self.config.system_design.entities}
        
        for endpoint in self.config.api_schema.endpoints:
            if endpoint.response_schema:
                if endpoint.response_schema not in entity_names:
                    self.issues.append(ValidationIssue(
                        severity="warning",
                        stage="api_db_consistency",
                        field=f"endpoint.{endpoint.id}",
                        message=f"API response references unknown entity '{endpoint.response_schema}'",
                        suggestion=f"Reference valid entity from system design"
                    ))
    
    def _validate_auth_consistency(self) -> None:
        """Ensure authorization rules are internally consistent."""
        if not self.config:
            return
        
        auth_roles = {r.name for r in self.config.auth_config.roles}
        
        # Check all pages reference valid roles
        for page in self.config.ui_schema.pages:
            role_str = str(page.required_role)
            # AccessLevel values should match defined roles or be public/authenticated
            if role_str not in ["public", "authenticated", "admin", "owner"]:
                if role_str not in auth_roles:
                    self.issues.append(ValidationIssue(
                        severity="warning",
                        stage="auth",
                        field=f"page.{page.id}",
                        message=f"Page requires undefined role '{role_str}'",
                        suggestion="Use defined role or standard access level"
                    ))


class SchemaRepair:
    """Automatically repairs common schema issues."""
    
    @staticmethod
    def repair_json(raw_text: str) -> Tuple[bool, str]:
        """
        Attempt to repair invalid JSON.
        Returns (success, repaired_json_string)
        """
        # Try direct parsing first
        try:
            json.loads(raw_text)
            return True, raw_text
        except json.JSONDecodeError:
            pass
        
        # Attempt common fixes
        text = raw_text
        
        # Fix common issues
        # 1. Missing quotes around keys
        text = re.sub(r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', text)
        
        # 2. Trailing commas
        text = re.sub(r',(\s*[\]}])', r'\1', text)
        
        # 3. Single quotes to double quotes (careful with strings)
        text = re.sub(r"'([^']*)'", r'"\1"', text)
        
        # 4. Missing commas between properties
        text = re.sub(r'"\s+([{"\[])', r'", \1', text)
        
        try:
            json.loads(text)
            return True, text
        except json.JSONDecodeError:
            # If all else fails, return original
            return False, raw_text
    
    @staticmethod
    def inject_missing_fields(data: Dict[str, Any], required_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Inject missing required fields with sensible defaults.
        """
        repaired = dict(data)
        
        for field, default_value in required_fields.items():
            if field not in repaired:
                if callable(default_value):
                    repaired[field] = default_value()
                else:
                    repaired[field] = default_value
        
        return repaired
    
    @staticmethod
    def remove_hallucinated_fields(data: Dict[str, Any], allowed_fields: set) -> Dict[str, Any]:
        """
        Remove fields that don't belong in the schema.
        """
        return {k: v for k, v in data.items() if k in allowed_fields}
    
    @staticmethod
    def fix_type_mismatches(data: Dict[str, Any], type_specs: Dict[str, type]) -> Dict[str, Any]:
        """
        Coerce data types to match specifications.
        """
        repaired = dict(data)
        
        for field, expected_type in type_specs.items():
            if field not in repaired:
                continue
            
            value = repaired[field]
            
            # Handle list types
            if expected_type == list and not isinstance(value, list):
                repaired[field] = [value] if value is not None else []
            
            # Handle dict types
            elif expected_type == dict and not isinstance(value, dict):
                repaired[field] = {} if value is None else {"value": value}
            
            # Handle string types
            elif expected_type == str and not isinstance(value, str):
                repaired[field] = str(value)
            
            # Handle bool types
            elif expected_type == bool and not isinstance(value, bool):
                repaired[field] = bool(value)
            
            # Handle int types
            elif expected_type == int and not isinstance(value, int):
                try:
                    repaired[field] = int(value)
                except (ValueError, TypeError):
                    repaired[field] = 0
        
        return repaired


class ConsistencyFixer:
    """Fixes cross-layer consistency issues."""
    
    @staticmethod
    def ensure_ui_api_bindings(ui_schema: UISchema, api_schema: APISchema) -> UISchema:
        """
        Ensure all UI component bindings point to valid API fields.
        Removes invalid bindings.
        """
        api_fields = set()
        for endpoint in api_schema.endpoints:
            for param in endpoint.parameters:
                api_fields.add(param.name)
        
        for page in ui_schema.pages:
            for comp in page.components:
                if comp.bound_to and comp.bound_to not in api_fields:
                    comp.bound_to = None
        
        return ui_schema
    
    @staticmethod
    def ensure_api_db_alignment(api_schema: APISchema, db_schema: DatabaseSchema) -> APISchema:
        """
        Ensure API response schemas reference valid database tables.
        """
        table_names = {t.name for t in db_schema.tables}
        
        for endpoint in api_schema.endpoints:
            if endpoint.response_schema and endpoint.response_schema not in table_names:
                # Try to find similar table name
                similar = [t for t in table_names if t.lower() in endpoint.response_schema.lower()]
                if similar:
                    endpoint.response_schema = similar[0]
                else:
                    endpoint.response_schema = None
        
        return api_schema
    
    @staticmethod
    def ensure_auth_consistency(auth_config, ui_schema: UISchema, api_schema: APISchema):
        """
        Ensure all access control references are valid roles.
        """
        valid_roles = {r.name for r in auth_config.roles}
        valid_roles.update(["public", "authenticated", "admin", "owner"])
        
        for page in ui_schema.pages:
            role_str = str(page.required_role)
            if role_str not in valid_roles:
                page.required_role = "authenticated"
        
        for endpoint in api_schema.endpoints:
            role_str = str(endpoint.required_role)
            if role_str not in valid_roles:
                endpoint.required_role = "authenticated"
        
        return auth_config, ui_schema, api_schema
