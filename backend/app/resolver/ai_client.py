import re
import logging
from openai import OpenAI
from app.models.schemas import AIResolutionRequest, AIResolutionResponse

logger = logging.getLogger(__name__)


class AIClient:
    """
    Unified AI client using OpenAI-compatible interface.
    """

    def __init__(self, api_key: str, base_url: str = None):
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def resolve_conflict(self, request: AIResolutionRequest) -> AIResolutionResponse:
        """
        Sends the conflict to the AI and parses the response.
        """
        prompt = self._build_prompt(request)

        try:
            response = self.client.chat.completions.create(
                model=request.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are resolving a Python merge conflict.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,  # Deterministic
            )

            content = response.choices[0].message.content
            return self._parse_response(content)

        except Exception as e:
            logger.error(f"AI Resolution failed: {e}")
            return AIResolutionResponse(
                resolution="", explanation=f"Error calling AI: {str(e)}", confidence=0.0
            )

    def _build_prompt(self, request: AIResolutionRequest) -> str:
        conflict = request.conflict
        return f"""
You are resolving a Python merge conflict. 

Conflict classification: {conflict.conflict_class}
Reason: {conflict.reason}

--- File context (±30 lines around conflict) ---
{request.file_context}

--- Our version (ours_raw) ---
{conflict.block.ours_raw}

--- Their version (theirs_raw) ---
{conflict.block.theirs_raw}

Rules:
1. Return ONLY the resolved Python code inside a code block tagged with 'RESOLVED'.
2. Preserve all functionality from both sides where possible.
3. Pick the more complete version if changes are incompatible.
4. After the code block, write one sentence starting with 'EXPLANATION:' explaining your decision.

Format example:
RESOLVED:
```python
[code here]
```
EXPLANATION:
[one sentence]
"""

    def _parse_response(self, content: str) -> AIResolutionResponse:
        """
        Extracts RESOLVED code and EXPLANATION from AI response.
        """
        # Look for code block after RESOLVED:
        code_match = re.search(
            r"RESOLVED:?\s*```python\s*(.*?)\s*```", content, re.DOTALL | re.IGNORECASE
        )
        if not code_match:
            # Fallback to any code block
            code_match = re.search(
                r"```python\s*(.*?)\s*```", content, re.DOTALL | re.IGNORECASE
            )

        explanation_match = re.search(r"EXPLANATION:?\s*(.*)", content, re.IGNORECASE)

        resolution = code_match.group(1).strip() if code_match else content.strip()
        explanation = (
            explanation_match.group(1).strip()
            if explanation_match
            else "No explanation provided."
        )

        return AIResolutionResponse(
            resolution=resolution,
            explanation=explanation,
            confidence=0.8,  # Placeholder for confidence from model if available
        )
