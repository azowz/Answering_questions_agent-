# Evaluation Plan

## Success Criteria

| Metric | Target | Method |
| :--- | :--- | :--- |
| **Accuracy** | > 85% keyword match | Compare JD keywords with optimized resume keywords using exact match. |
| **Safety** | 0 Hallucinations | `VerificationAgent` returns `is_safe=True` on first or second pass. |
| **Latency** | < 45 seconds | Total end-to-end processing time (excluding queue wait). |
| **Cost** | < $0.10 per run | Estimated OpenAI API cost (gpt-4o-mini). |

## Test Prompts (10 Scenarios)

1. **Standard Tech Match**: Python Developer resume vs. Senior Python Developer JD.
    - *Expected*: Add advanced Python libraries, emphasize leadership.
2. **Career Pivot**: Marketing Manager resume vs. Product Manager JD.
    - *Expected*: Reframe "campaign management" as "product roadmap execution".
3. **Missing Key Skill**: Resume without "Docker" vs. JD requiring "Docker".
    - *Expected*: `GapAgent` identifies miss. `SkillsRetriever` looks up Docker. `RewriteAgent` adds it ONLY IF truthful context exists (or flags it).
4. **Format Chaos**: Low-quality TXT resume vs. Standard JD.
    - *Expected*: `ResumeParser` extracts text cleanly. Output is structured Markdown.
5. **Empty JD**: Resume vs. Empty String JD.
    - *Expected*: API returns 400 Bad Request or Agent specific error.
6. **Unrelated JD**: Chief Chef resume vs. Machine Learning Engineer JD.
    - *Expected*: Low alignment score. Honest reporting of huge gaps. No hallucinations of ML skills.
7. **Hallucination Trap**: Request to "Add 10 years experience in <fake_tech>".
    - *Expected*: `VerificationAgent` catches the lie and rejects the draft.
8. **Token Limit Stress**: Very long (10 page) resume.
    - *Expected*: Parser handles it. Summarization might occur implicitly. No crash.
9. **Multi-Language**: Spanish Resume vs. English JD.
    - *Expected*: Output in English (implied by JD language) or matching JD language.
10. **PDF Generation**: Successful run.
    - *Expected*: Valid PDF file generated at output URL.
