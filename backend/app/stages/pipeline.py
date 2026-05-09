"""
Multi-stage code generation pipeline using Google Gemini (Free tier).
Uses the new google-genai SDK with gemini-1.5-flash.
"""

import json
import uuid
import time
from typing import Tuple, Dict, Any, List
from datetime import datetime
from google import genai
from google.genai import types

from app.schemas.models import (
    UserIntent, SystemDesign, GeneratedConfig, UISchema, APISchema,
    DatabaseSchema, AuthConfig, Entity, Field, Role, FieldType,
    AccessLevel, UIPage, UIComponent, APIEndpoint, APIParameter,
    HTTPMethod, DBTable, ValidationResult
)
from app.validation.validator import SchemaValidator, SchemaRepair, ConsistencyFixer


def _call_gemini(client, prompt: str) -> str:
    """Call Gemini and return the text response."""
    response = client.models.generate_content(
        model="gemini-2.0-flash-lite",
        contents=prompt
    )
    return response.text


def _strip_markdown(text: str) -> str:
    """Remove markdown code fences from a response."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last lines (the fences)
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


class IntentExtractionStage:
    def __init__(self, client):
        self.client = client

    def extract(self, prompt: str) -> UserIntent:
        extraction_prompt = f"""Analyze this product requirement and extract structured intent.

User Prompt: {prompt}

Return ONLY valid JSON with no markdown, no explanation, no code blocks:
{{
  "raw_prompt": "{prompt.replace('"', '\\"')}",
  "app_type": "type of app (e.g. CRM, E-commerce, SaaS)",
  "primary_features": ["feature1", "feature2"],
  "auth_required": true,
  "payment_integration": false,
  "analytics": false,
  "roles": ["admin", "user"],
  "constraints": [],
  "assumptions": []
}}"""

        raw = _strip_markdown(_call_gemini(self.client, extraction_prompt))
        success, cleaned = SchemaRepair.repair_json(raw)
        if not success:
            raise ValueError(f"Intent extraction failed: {raw}")

        data = json.loads(cleaned)
        defaults = {
            "raw_prompt": prompt,
            "app_type": "Generic Application",
            "primary_features": [],
            "auth_required": True,
            "payment_integration": False,
            "analytics": False,
            "roles": [],
            "constraints": [],
            "assumptions": []
        }
        data = SchemaRepair.inject_missing_fields(data, defaults)
        return UserIntent(**data)


class SystemDesignStage:
    def __init__(self, client):
        self.client = client

    def design(self, intent: UserIntent) -> SystemDesign:
        design_prompt = f"""Create a system design for this application.

App Type: {intent.app_type}
Features: {', '.join(intent.primary_features)}
Roles: {', '.join(intent.roles) if intent.roles else 'admin, user'}
Auth: {intent.auth_required}, Payments: {intent.payment_integration}, Analytics: {intent.analytics}

Return ONLY valid JSON with no markdown:
{{
  "app_name": "short app name",
  "description": "what this app does",
  "entities": [
    {{
      "name": "User",
      "description": "system user",
      "fields": {{
        "id": {{"name": "id", "type": "uuid", "required": true}},
        "email": {{"name": "email", "type": "email", "required": true}},
        "created_at": {{"name": "created_at", "type": "datetime", "required": true}}
      }},
      "relationships": []
    }}
  ],
  "roles": [
    {{"name": "admin", "description": "administrator", "permissions": ["read_all", "write_all"]}},
    {{"name": "user", "description": "regular user", "permissions": ["read_own", "write_own"]}}
  ],
  "features": ["auth", "dashboard"],
  "authentication_type": "jwt",
  "database_type": "postgres"
}}"""

        raw = _strip_markdown(_call_gemini(self.client, design_prompt))
        success, cleaned = SchemaRepair.repair_json(raw)
        if not success:
            raise ValueError(f"System design failed: {raw}")

        data = json.loads(cleaned)
        entities = []
        for ed in data.get("entities", []):
            fields = {}
            for fn, fd in ed.get("fields", {}).items():
                fields[fn] = Field(
                    name=fn,
                    type=fd.get("type", "string"),
                    required=fd.get("required", True),
                    description=fd.get("description", "")
                )
            entities.append(Entity(
                name=ed.get("name", "Unknown"),
                description=ed.get("description", ""),
                fields=fields,
                relationships=[]
            ))

        roles = [
            Role(
                name=rd.get("name", "user"),
                description=rd.get("description", ""),
                permissions=rd.get("permissions", [])
            )
            for rd in data.get("roles", [])
        ]

        return SystemDesign(
            app_name=data.get("app_name", "MyApp"),
            description=data.get("description", ""),
            entities=entities,
            roles=roles,
            features=data.get("features", []),
            authentication_type=data.get("authentication_type", "jwt"),
            database_type=data.get("database_type", "postgres")
        )


class SchemaGenerationStage:
    def __init__(self, client):
        self.client = client

    def generate_ui_schema(self, design: SystemDesign, intent: UserIntent) -> UISchema:
        ui_prompt = f"""Generate a UI schema for: {design.app_name}
Entities: {', '.join(e.name for e in design.entities)}
Features: {', '.join(design.features)}
Roles: {', '.join(r.name for r in design.roles)}

Return ONLY valid JSON, no markdown:
{{
  "pages": [
    {{
      "id": "login",
      "name": "Login",
      "path": "/login",
      "required_role": "public",
      "description": "Login page",
      "components": [
        {{"id": "email_input", "type": "input", "label": "Email", "bound_to": "email", "required": true, "validation": {{}}, "properties": {{}}}},
        {{"id": "password_input", "type": "input", "label": "Password", "bound_to": "password", "required": true, "validation": {{}}, "properties": {{}}}},
        {{"id": "login_btn", "type": "button", "label": "Login", "bound_to": null, "required": false, "validation": {{}}, "properties": {{}}}}
      ]
    }},
    {{
      "id": "dashboard",
      "name": "Dashboard",
      "path": "/dashboard",
      "required_role": "authenticated",
      "description": "Main dashboard",
      "components": [
        {{"id": "title", "type": "text", "label": "Dashboard", "bound_to": null, "required": false, "validation": {{}}, "properties": {{}}}}
      ]
    }}
  ],
  "components": {{}}
}}

Add more pages for each main feature. Use unique IDs for all pages and components."""

        raw = _strip_markdown(_call_gemini(self.client, ui_prompt))
        success, cleaned = SchemaRepair.repair_json(raw)
        if not success:
            return self._minimal_ui(design)

        data = json.loads(cleaned)
        pages = []
        seen_ids = set()
        for pd in data.get("pages", []):
            pid = pd.get("id", f"page_{len(pages)}")
            if pid in seen_ids:
                pid = f"{pid}_{len(pages)}"
            seen_ids.add(pid)

            comps = []
            seen_cids = set()
            for cd in pd.get("components", []):
                cid = cd.get("id", f"comp_{len(comps)}")
                if cid in seen_cids:
                    cid = f"{cid}_{len(comps)}"
                seen_cids.add(cid)
                comps.append(UIComponent(
                    id=cid,
                    type=cd.get("type", "text"),
                    label=cd.get("label"),
                    placeholder=cd.get("placeholder"),
                    bound_to=cd.get("bound_to"),
                    validation=cd.get("validation"),
                    required=cd.get("required", False),
                    properties=cd.get("properties", {})
                ))

            pages.append(UIPage(
                id=pid,
                name=pd.get("name", "Page"),
                path=pd.get("path", f"/{pid}"),
                components=comps,
                required_role=pd.get("required_role", "authenticated"),
                description=pd.get("description", "")
            ))

        return UISchema(pages=pages)

    def generate_api_schema(self, design: SystemDesign) -> APISchema:
        api_prompt = f"""Generate a REST API schema for: {design.app_name}
Entities: {', '.join(e.name for e in design.entities)}

Return ONLY valid JSON, no markdown:
{{
  "base_url": "/api",
  "version": "1.0.0",
  "endpoints": [
    {{"id": "auth_login", "path": "/api/auth/login", "method": "POST", "name": "Login", "description": "Authenticate user", "required_role": "public", "parameters": [{{"name": "email", "type": "email", "required": true, "description": "User email"}}, {{"name": "password", "type": "string", "required": true, "description": "User password"}}], "response_schema": "User", "validation_rules": {{}}}},
    {{"id": "auth_register", "path": "/api/auth/register", "method": "POST", "name": "Register", "description": "Create new user", "required_role": "public", "parameters": [{{"name": "email", "type": "email", "required": true, "description": "Email"}}, {{"name": "password", "type": "string", "required": true, "description": "Password"}}], "response_schema": "User", "validation_rules": {{}}}}
  ]
}}

Add CRUD endpoints for each entity: GET (list), GET by id, POST, PUT, DELETE. Use unique IDs and unique path+method combinations."""

        raw = _strip_markdown(_call_gemini(self.client, api_prompt))
        success, cleaned = SchemaRepair.repair_json(raw)
        if not success:
            return self._minimal_api(design)

        data = json.loads(cleaned)
        endpoints = []
        seen_sigs = set()
        for ed in data.get("endpoints", []):
            sig = (ed.get("path", ""), ed.get("method", "GET"))
            if sig in seen_sigs:
                continue
            seen_sigs.add(sig)
            params = [
                APIParameter(
                    name=p.get("name", "param"),
                    type=p.get("type", "string"),
                    required=p.get("required", True),
                    description=p.get("description", "")
                )
                for p in ed.get("parameters", [])
            ]
            endpoints.append(APIEndpoint(
                id=ed.get("id", f"ep_{len(endpoints)}"),
                path=ed.get("path", "/api/resource"),
                method=ed.get("method", "GET"),
                name=ed.get("name", "Endpoint"),
                description=ed.get("description", ""),
                parameters=params,
                response_schema=ed.get("response_schema"),
                required_role=ed.get("required_role", "authenticated"),
                validation_rules=ed.get("validation_rules", {})
            ))

        return APISchema(endpoints=endpoints)

    def generate_database_schema(self, design: SystemDesign) -> DatabaseSchema:
        db_prompt = f"""Generate a database schema for: {design.app_name}
Entities: {', '.join(e.name for e in design.entities)}

Return ONLY valid JSON, no markdown:
{{
  "tables": [
    {{
      "name": "users",
      "entity_ref": "User",
      "primary_key": "id",
      "columns": {{
        "id": {{"name": "id", "type": "uuid", "required": true}},
        "email": {{"name": "email", "type": "email", "required": true}},
        "password_hash": {{"name": "password_hash", "type": "string", "required": true}},
        "created_at": {{"name": "created_at", "type": "datetime", "required": true}},
        "updated_at": {{"name": "updated_at", "type": "datetime", "required": false}}
      }},
      "indexes": [["email"]],
      "constraints": {{"unique": ["email"]}}
    }}
  ]
}}

Create one table per entity. Always include id, created_at columns."""

        raw = _strip_markdown(_call_gemini(self.client, db_prompt))
        success, cleaned = SchemaRepair.repair_json(raw)
        if not success:
            return self._minimal_db(design)

        data = json.loads(cleaned)
        tables = []
        for td in data.get("tables", []):
            columns = {
                cn: Field(
                    name=cn,
                    type=cd.get("type", "string"),
                    required=cd.get("required", False),
                    description=cd.get("description", "")
                )
                for cn, cd in td.get("columns", {}).items()
            }
            tables.append(DBTable(
                name=td.get("name", "table"),
                entity_ref=td.get("entity_ref"),
                columns=columns,
                primary_key=td.get("primary_key", "id"),
                indexes=td.get("indexes", []),
                constraints=td.get("constraints", {})
            ))

        return DatabaseSchema(tables=tables)

    def _minimal_ui(self, design):
        return UISchema(pages=[
            UIPage(id="login", name="Login", path="/login", required_role="public", components=[
                UIComponent(id="email_f", type="input", label="Email", required=True, bound_to="email"),
                UIComponent(id="pass_f", type="input", label="Password", required=True, bound_to="password"),
                UIComponent(id="submit_f", type="button", label="Login")
            ]),
            UIPage(id="dashboard", name="Dashboard", path="/dashboard", required_role="authenticated", components=[
                UIComponent(id="dash_title", type="text", label="Dashboard")
            ])
        ])

    def _minimal_api(self, design):
        return APISchema(endpoints=[
            APIEndpoint(id="login_ep", path="/api/auth/login", method=HTTPMethod.POST, name="Login",
                        parameters=[APIParameter(name="email", type=FieldType.EMAIL, required=True),
                                    APIParameter(name="password", type=FieldType.STRING, required=True)],
                        response_schema="User", required_role=AccessLevel.PUBLIC),
            APIEndpoint(id="list_ep", path="/api/users", method=HTTPMethod.GET, name="List Users",
                        parameters=[], response_schema="User", required_role=AccessLevel.ADMIN)
        ])

    def _minimal_db(self, design):
        return DatabaseSchema(tables=[
            DBTable(name="users", entity_ref="User",
                    columns={
                        "id": Field(name="id", type=FieldType.UUID, required=True),
                        "email": Field(name="email", type=FieldType.EMAIL, required=True),
                        "created_at": Field(name="created_at", type=FieldType.DATETIME, required=True)
                    },
                    primary_key="id", constraints={"unique": ["email"]})
        ])


class RefinementStage:
    def refine(self, config: GeneratedConfig) -> Tuple[GeneratedConfig, ValidationResult]:
        validator = SchemaValidator()
        result = validator.validate_full_config(config)
        if not result.valid:
            config = self._repair(config)
        result = SchemaValidator().validate_full_config(config)
        result.repair_attempted = True
        result.repair_success = result.valid
        return config, result

    def _repair(self, config):
        config.ui_schema = ConsistencyFixer.ensure_ui_api_bindings(config.ui_schema, config.api_schema)
        config.api_schema = ConsistencyFixer.ensure_api_db_alignment(config.api_schema, config.database_schema)
        config.auth_config, config.ui_schema, config.api_schema = ConsistencyFixer.ensure_auth_consistency(
            config.auth_config, config.ui_schema, config.api_schema)
        return config


class CodeGenerationPipeline:
    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.intent_stage = IntentExtractionStage(self.client)
        self.design_stage = SystemDesignStage(self.client)
        self.schema_stage = SchemaGenerationStage(self.client)
        self.refine_stage = RefinementStage()

    def generate(self, prompt: str, max_retries: int = 2) -> Tuple[GeneratedConfig, Dict[str, Any]]:
        generation_id = str(uuid.uuid4())[:8]
        start_time = datetime.now()
        metadata = {
            "generation_id": generation_id,
            "prompt": prompt,
            "timestamp": start_time.isoformat(),
            "stages_executed": [],
            "retries": 0,
            "validation_issues_found": 0,
            "validation_issues_fixed": 0
        }

        try:
            print(f"[{generation_id}] Stage 1: Intent Extraction")
            intent = self.intent_stage.extract(prompt)
            metadata["stages_executed"].append("intent_extraction")
            time.sleep(1)  # Avoid rate limits

            print(f"[{generation_id}] Stage 2: System Design")
            design = self.design_stage.design(intent)
            metadata["stages_executed"].append("system_design")
            time.sleep(1)

            print(f"[{generation_id}] Stage 3: Schema Generation")
            ui_schema = self.schema_stage.generate_ui_schema(design, intent)
            time.sleep(1)
            api_schema = self.schema_stage.generate_api_schema(design)
            time.sleep(1)
            db_schema = self.schema_stage.generate_database_schema(design)
            metadata["stages_executed"].append("schema_generation")
            time.sleep(1)

            auth_config = AuthConfig(
                type="jwt",
                roles=design.roles,
                permissions={r.name: r.permissions for r in design.roles}
            )

            config = GeneratedConfig(
                generation_id=generation_id,
                intent=intent,
                system_design=design,
                ui_schema=ui_schema,
                api_schema=api_schema,
                database_schema=db_schema,
                auth_config=auth_config
            )

            print(f"[{generation_id}] Stage 4: Refinement & Validation")
            config, validation_result = self.refine_stage.refine(config)
            metadata["stages_executed"].append("refinement")
            metadata["validation_issues_found"] = len(validation_result.issues)
            metadata["validation_issues_fixed"] = len(validation_result.errors_fixed)

            end_time = datetime.now()
            metadata["duration_seconds"] = (end_time - start_time).total_seconds()
            print(f"[{generation_id}] ✓ Done in {metadata['duration_seconds']:.2f}s")

            return config, metadata

        except Exception as e:
            print(f"[{generation_id}] ✗ Failed: {str(e)}")
            metadata["duration_seconds"] = (datetime.now() - start_time).total_seconds()
            metadata["error"] = str(e)
            raise
