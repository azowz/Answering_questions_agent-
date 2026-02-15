# Safety & Validation Checklist

## 1. Input Validation

- [x] **File Type Checks**: The API (`api.py`) restricts uploads to specific extensions (PDF, DOCX, TXT) before processing.
- [x] **Pydantic Schemas**: All agents use Pydantic models (`utils/schemas.py`) to enforce structured data types for Inputs and Outputs.
- [x] **Sanitization**: The `ResumeParser` handles different file encodings and corrupt files gracefully.

## 2. Tool Use Policy

- [x] **Allowed Tools**: The graph only has access to:
  - `parse_resume`: Read-only, local file access.
  - `retrieve_skill_definition`: Read-only, local JSON database.
- [x] **Deny List**: No internet access, no shell execution, no file system write access for agents (only the system writes outputs).

## 3. PII Handling

- [x] **No Retention**: Uploaded files and generated PDFs are stored in temporary directories associated with a session ID, which can be cleaned up (currently minimal retention for demo).
- [x] **Logging**: The `logger.py` is configured to log process steps but avoid dumping full personal resume content into logs.

## 4. Rate Limits / Timeouts

- [x] **Recursion Limit**: The `check_verification` edge in `graph.py` implements a hard limit of **3 retries** to prevent infinite loops if the agent fails to fix hallucinations.
- [x] **LLM Timeouts**: Standard OpenAI timeouts apply.

## 5. Prompt Injection Defense

- [x] **System Prompts**: Agents use strictly defined PromptTemplates that separate data (`{resume_content}`) from instructions.
- [x] **Structured Output**: Forcing JSON output via Pydantic parsers reduces the risk of the model ignoring instructions to output malicious text.
