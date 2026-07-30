"""
Baseline Agent Implementation
-----------------------------
Simulates an unoptimized enterprise agent pipeline that consumes ~100,000 input tokens per query.
Failure modes of this baseline:
1. Massive system prompt with redundant boilerplate, examples, and formatting rules.
2. Full un-indexed, raw context document dumps inserted directly into the prompt payload.
3. Unbounded conversation history (storing every past user and assistant turn verbatim).
4. Raw uncompressed JSON tool responses with deep metadata and null fields.
"""

from typing import List, Dict, Any
import tiktoken


class BaselineAgent:
    def __init__(self, model_name: str = "gpt-4o"):
        self.model_name = model_name
        try:
            self.tokenizer = tiktoken.encoding_for_model(model_name)
        except KeyError:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")

    def build_system_prompt(self) -> str:
        """Returns an unoptimized, highly repetitive system prompt."""
        base_instruction = (
            "You are an enterprise AI intelligence assistant designed to help corporate financial, "
            "compliance, technical, and operational analysts answer complex analytical questions. "
            "You must follow strict guidelines, maintain a polite and professional tone at all times, "
            "never make up facts, cite sources accurately, and structure your responses with Markdown formatting. "
        )
        # Simulate ~10,000 tokens of verbose system prompt guidelines
        boilerplate = (
            "Rule 1: Always verify facts against the provided documents before answering.\n"
            "Rule 2: Do not make assumptions outside the provided context.\n"
            "Rule 3: Formulate clear bullet points and detailed explanations.\n"
            "Guideline 3.1: Section titles must be H2 tags with descriptive names.\n"
            "Guideline 3.2: Include a summary table whenever financial numbers are present.\n"
            "Guideline 3.3: Highlight key metrics using bold text.\n"
        ) * 450
        return base_instruction + "\n" + boilerplate

    def build_raw_document_context(self, docs: List[str]) -> str:
        """Dumps full, uncompressed documents directly into prompt context."""
        context_str = "--- BEGIN DOCUMENTS ---\n"
        for i, doc in enumerate(docs):
            context_str += f"\nDocument #{i+1}:\n{doc}\n"
        context_str += "--- END DOCUMENTS ---\n"
        return context_str

    def build_conversation_history(self, history: List[Dict[str, str]]) -> str:
        """Includes entire unbounded conversation history verbatim."""
        hist_str = "--- CONVERSATION HISTORY ---\n"
        for turn in history:
            hist_str += f"{turn['role'].upper()}: {turn['content']}\n"
        return hist_str

    def build_tool_outputs(self, tool_responses: List[Dict[str, Any]]) -> str:
        """Includes raw JSON tool responses without stripping metadata or nulls."""
        import json
        return f"--- TOOL RESULTS ---\n{json.dumps(tool_responses, indent=2)}\n"

    def assemble_payload(
        self,
        query: str,
        documents: List[str],
        history: List[Dict[str, str]],
        tool_responses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Assembles the complete ~100k token baseline request payload."""
        system_prompt = self.build_system_prompt()
        doc_context = self.build_raw_document_context(documents)
        conv_history = self.build_conversation_history(history)
        tool_context = self.build_tool_outputs(tool_responses)

        full_prompt = (
            f"{system_prompt}\n\n"
            f"{doc_context}\n\n"
            f"{conv_history}\n\n"
            f"{tool_context}\n\n"
            f"USER QUERY: {query}"
        )

        token_count = len(self.tokenizer.encode(full_prompt))

        return {
            "full_prompt": full_prompt,
            "token_count": token_count,
            "components": {
                "system_prompt_tokens": len(self.tokenizer.encode(system_prompt)),
                "document_context_tokens": len(self.tokenizer.encode(doc_context)),
                "conversation_history_tokens": len(self.tokenizer.encode(conv_history)),
                "tool_outputs_tokens": len(self.tokenizer.encode(tool_context)),
                "user_query_tokens": len(self.tokenizer.encode(f"USER QUERY: {query}")),
            }
        }
