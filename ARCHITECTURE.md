# AI Code Generation Platform - Complete Architecture

## System Overview

A production-grade code generation system that transforms natural language into complete, validated application configurations. Designed like a compiler with strict type safety and intelligent error recovery.

## Design Philosophy

### Core Principles

1. **Multi-Stage Pipeline**: Compiler-like architecture with clear separation
2. **Type Safety First**: Pydantic models enforce contracts
3. **Intelligent Repair**: Targeted fixes instead of blind retries
4. **Cross-Layer Validation**: Ensures consistency between UI/API/DB
5. **Execution Aware**: Output is directly usable, no manual fixes

## Architecture Diagram

```
┌─────────────────┐
│  Natural        │
│  Language       │
│  Prompt         │
└────────┬────────┘
         │
         ▼
┌──────────────────────────────────┐
│ STAGE 1: INTENT EXTRACTION       │
│ • Parse user input               │
│ • Extract structured intent      │
│ • Identify features, roles, auth │
│ Output: UserIntent               │
└────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────┐
│ STAGE 2: SYSTEM DESIGN           │
│ • Convert intent to architecture │
│ • Define entities, relationships │
│ • Plan roles, permissions        │
│ Output: SystemDesign             │
└────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────┐
│ STAGE 3: SCHEMA GENERATION       │
│ • Generate UI schema             │
│ • Generate API schema            │
│ • Generate DB schema             │
│ • Generate auth config           │
│ Output: UI, API, DB, Auth        │
└────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────┐
│ STAGE 4: REFINEMENT              │
│ • Validate each layer            │
│ • Check cross-layer consistency  │
│ • Repair issues                  │
│ • Re-validate                    │
│ Output: GeneratedConfig          │
└────────┬─────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│ Output: Validated Config        │
│ • 100% valid JSON               │
│ • All layers consistent         │
│ • Ready for code generation     │
└─────────────────────────────────┘
```

## Stage Details

### Stage 1: Intent Extraction

**Purpose**: Convert free-form text into structured intent

**Input**: User prompt (string)

**Process**:
1. Send prompt to LLM with structured output format
2. Parse response JSON (with repair if needed)
3. Validate all required fields present
4. Inject missing fields with sensible defaults

**Output**: `UserIntent`
```python
{
  "raw_prompt": "Build a CRM...",
  "app_type": "CRM",
  "primary_features": ["login", "contacts", "dashboard"],
  "auth_required": True,
  "payment_integration": False,
  "analytics": False,
  "roles": ["admin", "user"],
  "constraints": [...],
  "assumptions": [...]
}
```

**Repair Strategies**:
- JSON syntax errors → Auto-repair
- Missing fields → Inject defaults
- Invalid types → Coerce to correct type
- Invalid enum values → Use default

### Stage 2: System Design

**Purpose**: Create high-level architecture from intent

**Input**: `UserIntent`

**Process**:
1. Design domain entities based on features
2. Create relationships between entities
3. Define user roles and permissions
4. Plan authentication strategy
5. Choose database type

**Output**: `SystemDesign`
```python
{
  "app_name": "My CRM",
  "description": "...",
  "entities": [
    {
      "name": "Contact",
      "fields": {
        "id": "uuid",
        "name": "string",
        "email": "email"
      }
    }
  ],
  "roles": [
    {"name": "admin", "permissions": ["read_all", "write_all"]},
    {"name": "user", "permissions": ["read_own"]}
  ],
  "authentication_type": "jwt",
  "database_type": "postgres"
}
```

**Repair Strategies**:
- Invalid entity references → Create missing entities
- Missing relationships → Infer from field types
- Invalid role names → Use standard roles

### Stage 3: Schema Generation

**Purpose**: Generate UI, API, and Database schemas

#### Sub-Stage 3a: UI Schema Generation

**Output**: `UISchema`
- Pages with unique IDs
- Components with types (button, input, form, etc)
- Binding to API parameters
- Access control rules

**Repair Strategies**:
- Invalid component types → Use nearest valid type
- Duplicate page IDs → Auto-rename with suffix
- Binding to non-existent fields → Remove binding
- Invalid access levels → Use default

#### Sub-Stage 3b: API Schema Generation

**Output**: `APISchema`
- REST endpoints (GET, POST, PUT, DELETE)
- Request/response parameters
- Validation rules
- Access control per endpoint

**Repair Strategies**:
- Duplicate endpoints → Remove duplicates
- Invalid methods → Use POST
- Missing parameter types → Use string
- Circular dependencies → Break cycles

#### Sub-Stage 3c: Database Schema Generation

**Output**: `DatabaseSchema`
- Tables with columns
- Primary keys, indexes
- Constraints (unique, not null)
- Relationships

**Repair Strategies**:
- Missing primary key → Add id column
- Duplicate table names → Auto-rename
- Missing required columns → Add with defaults
- Invalid column types → Map to valid types

### Stage 4: Refinement & Validation

**Purpose**: Ensure consistency and correctness across all layers

**Validations**:

1. **Internal Consistency**:
   - All page IDs unique
   - All endpoint signatures unique
   - All table names unique
   - All field types valid

2. **Cross-Layer Consistency**:
   - UI component bindings → API parameters
   - API response schemas → Database tables
   - Page access levels → Defined roles
   - Endpoint access levels → Defined roles

3. **Completeness**:
   - No missing required fields
   - All entities have primary keys
   - All endpoints have methods
   - All tables have column definitions

**Repair Process**:
1. Validate full config
2. Collect all issues
3. Apply targeted repairs (no re-generation)
4. Re-validate
5. If issues remain, report clearly

**Output**: `GeneratedConfig` (guaranteed valid)
extraction_prompt = f"""
Analyze this product requirement and extract structured intent.

User Prompt:
{prompt}

Extract and return ONLY valid JSON (no markdown):
{{
  "raw_prompt": "...",
  "app_type": "type of app",
  "primary_features": ["feature1", "feature2"],
  ...
}}

Be precise. Include all roles mentioned.
"""
```

**Key techniques**:
- Explicit output format specification
- JSON-only responses (no markdown)
- Clear field definitions
- Examples in specification
- Instruction clarity

## Error Handling Strategy

### Validation Issues Detected

**JSON Errors**:
```python
def repair_json(raw_text: str) -> Tuple[bool, str]:
    # Fix missing quotes, trailing commas, single quotes, etc
```

**Schema Errors**:
```python
class SchemaValidator:
    def validate_full_config(config):
        # Check all required fields
        # Validate types
        # Check uniqueness constraints
        # Verify cross-references
```

**Consistency Errors**:
```python
class ConsistencyFixer:
    def ensure_ui_api_bindings():
        # Remove bindings to non-existent API fields
    def ensure_api_db_alignment():
        # Fix API responses to map to real tables
    def ensure_auth_consistency():
        # Verify all roles are defined
```

### Repair Precedence

1. **Auto-repair** (JSON syntax, type coercion, inject defaults)
2. **Consistency fix** (remove invalid references)
3. **Stage re-generation** (specific stage, not full)
4. **Full retry** (last resort)

### Fallback Schemas

If generation fails catastrophically, create minimal valid schemas:

```python
def _create_minimal_ui_schema(design):
    # Login page + Dashboard
    # Ensures at least basic app structure

def _create_minimal_api_schema(design):
    # Auth endpoints + basic CRUD
    
def _create_minimal_db_schema(design):
    # Users table + core tables
```

## Performance Optimizations

### LLM Call Reduction
- 4 API calls per generation (not 10+)
- Efficient prompting (specific, not verbose)
- Batch-compatible architecture (for future)

### Caching Opportunities
- Intent extraction (same prompt → same intent)
- System design templates (CRM has patterns)
- Common schemas (auth always similar)

### Latency Breakdown
- Intent extraction: ~5-10s
- System design: ~8-12s
- Schema generation: ~15-25s (3 schemas in parallel)
- Refinement: ~2-5s
- **Total: ~35-50s**

## Extensibility Points

### Adding New Validation Rules

```python
class SchemaValidator:
    def validate_full_config(self, config):
        # Add new validation methods
        self._validate_custom_rule(config)

    def _validate_custom_rule(self, config):
        # Check your constraint
        if violation:
            self.issues.append(ValidationIssue(...))
```

### Adding New Repair Strategies

```python
class SchemaRepair:
    @staticmethod
    def fix_custom_error(data):
        # Implement repair logic
        return repaired_data
```

### Adding New Pipeline Stages

```python
class CustomStage:
    def process(self, previous_output):
        # Do something
        return new_output

class CodeGenerationPipeline:
    def generate(self, prompt):
        # Add stage to pipeline
        custom_output = self.custom_stage.process(...)
```

## Testing Strategy

### Unit Tests
- Test each stage independently
- Test validation logic
- Test repair mechanisms

### Integration Tests
- Test full pipeline
- Test output validity

### Evaluation Tests
- Real product prompts (10 cases)
- Edge cases (10 cases)
- Track metrics

### Metrics Tracked
- Success rate (valid configs generated)
- Latency (time to complete)
- Validation issues (found and fixed)
- Retry count (how many re-generations)
- Cost (API calls, tokens)

## Cost Analysis

**Per generation:**
- Intent extraction: ~300 tokens
- System design: ~500 tokens
- Schema generation: ~1000 tokens (UI + API + DB)
- Total: ~1800 tokens = ~$0.01 per generation

**At scale:**
- 1000 generations/day = $10/day
- 100K generations/month = $300/month

## Production Considerations

### Security
- No credentials in configs
- Auth rules enforced at generation
- JWT secrets not pre-generated
- CORS properly configured

### Scalability
- Stateless API (can scale horizontally)
- No database needed (configs are outputs)
- Async capable (can batch requests)
- Rate limiting recommended

### Monitoring
- Generation success rate
- Average latency
- Validation issues per generation
- Error categories
- Cost per generation

### Deployment Options
- Docker container (provided)
- Docker Compose (provided)
- Kubernetes (can be added)
- Serverless (can be adapted)

## Known Limitations

1. **Single database type** - configs assume single DB
2. **No advanced features** - no sharding, no federation
3. **Simple auth** - JWT/session only
4. **CRUD-focused** - complex business logic harder
5. **English-only** - LLM model dependent

## Design Decisions Rationale

### Why 4 stages?
- Separation of concerns
- Independent testing
- Efficient re-generation
- Natural decomposition

### Why Pydantic?
- Runtime validation
- Schema export
- IDE support
- Community maturity

### Why JSON repair instead of re-generation?
- Cost reduction
- Latency improvement
- Higher success rate
- Reliability

### Why targeted fixes instead of blind retry?
- More deterministic
- Better insights into failures
- Faster fixing
- Learning opportunity

### Why manual evaluation dataset?
- Real-world coverage
- Edge case testing
- Quantifiable metrics
- Continuous improvement basis
