import OpenAI from 'openai';
import { ClassifiedConflict, AIResolutionResponse } from './models/types';

export class AIClient {
    private client: OpenAI;

    constructor(apiKey: string, baseURL?: string) {
        this.client = new OpenAI({
            apiKey: apiKey,
            baseURL: baseURL || undefined,
            dangerouslyAllowBrowser: true // Necessary for VS Code webview environment if used there
        });
    }

    async resolveConflict(conflict: ClassifiedConflict, fileContext: string, model: string): Promise<AIResolutionResponse> {
        const prompt = this.buildPrompt(conflict, fileContext);
        
        try {
            const response = await this.client.chat.completions.create({
                model: model,
                messages: [
                    { role: "system", content: "You are resolving a Python merge conflict." },
                    { role: "user", content: prompt }
                ],
                temperature: 0.0
            });
            
            const content = response.choices[0].message.content || "";
            return this.parseResponse(content);
            
        } catch (error: any) {
            return {
                resolution: "",
                explanation: `Error calling AI: ${error.message}`,
                confidence: 0.0
            };
        }
    }

    private buildPrompt(conflict: ClassifiedConflict, fileContext: string): string {
        return `
You are resolving a Python merge conflict. 

Conflict classification: ${conflict.conflict_class}
Reason: ${conflict.reason}

--- File context (±30 lines around conflict) ---
${fileContext}

--- Our version (ours_raw) ---
${conflict.block.ours_raw}

--- Their version (theirs_raw) ---
${conflict.block.theirs_raw}

Rules:
1. Return ONLY the resolved Python code inside a code block tagged with 'RESOLVED'.
2. Preserve all functionality from both sides where possible.
3. Pick the more complete version if changes are incompatible.
4. After the code block, write one sentence starting with 'EXPLANATION:' explaining your decision.

Format example:
RESOLVED:
\`\`\`python
[code here]
\`\`\`
EXPLANATION:
[one sentence]
`;
    }

    private parseResponse(content: string): AIResolutionResponse {
        const codeRegex = /RESOLVED:?\s*```python\s*([\s\S]*?)```/i;
        const fallbackRegex = /```python\s*([\s\S]*?)```/i;
        const explanationRegex = /EXPLANATION:?\s*(.*)/i;

        let resolution = "";
        const codeMatch = content.match(codeRegex) || content.match(fallbackRegex);
        if (codeMatch) {
            resolution = codeMatch[1].trim();
        } else {
            resolution = content.trim();
        }

        let explanation = "No explanation provided.";
        const explanationMatch = content.match(explanationRegex);
        if (explanationMatch) {
            explanation = explanationMatch[1].trim();
        }

        return {
            resolution,
            explanation,
            confidence: 0.8
        };
    }
}
