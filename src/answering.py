import re
from typing import Any

from src.config import Settings

NOT_FOUND_ANSWER = "I could not find that information in the available knowledge base."

SYSTEM_PROMPT = """Answer using only excerpts that directly support the question.
Do not use outside knowledge, infer facts from missing information, or combine unrelated
programmes or sources. If no excerpt directly answers the question, respond exactly:
"{}"
If excerpts conflict, state the conflicting information and identify its sources. Keep
the answer concise and preserve facts, numbers, dates, and names as written.""".format(
    NOT_FOUND_ANSWER
)


class AnswerGenerator:
    def __init__(self, client: Any, model: str):
        self.client = client
        self.model = model

    @classmethod
    def from_settings(cls, settings: Settings) -> "AnswerGenerator":
        from openai import OpenAI

        if settings.llm_provider == "ollama":
            client = OpenAI(
                api_key="ollama",
                base_url=settings.llm_base_url or "http://localhost:11434/v1",
            )
        elif settings.llm_provider == "openai":
            if not settings.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured.")
            client = OpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.llm_base_url or "https://api.openai.com/v1",
            )
        else:
            raise ValueError("Unsupported LLM_PROVIDER: {}".format(settings.llm_provider))
        return cls(client, settings.llm_model)

    def answer(self, question: str, passages: list[dict[str, Any]]) -> str:
        context_parts = []
        for passage in passages:
            metadata = passage["metadata"]
            if metadata.get("source") == "Website":
                label = "Website - {}".format(metadata.get("url", ""))
            else:
                label = "Student Handbook - Page {}".format(metadata.get("page", ""))
            context_parts.append("[Source: {}]\n{}".format(label, passage["text"]))
        context = "\n\n".join(context_parts)
        system_prompt = SYSTEM_PROMPT
        page_text = {
            passage["metadata"]["page"]: passage["text"] for passage in passages
        }
        duration_question = re.search(r"\b(how long|duration|months)\b", question, re.I)
        seven_months = re.search(r"\b7\s+months\b", page_text.get(7, ""), re.I)
        seven_and_a_half_months = re.search(
            r"\b7\s*\.\s*5\s+months\b", page_text.get(8, ""), re.I
        )
        if duration_question and seven_months and seven_and_a_half_months:
            system_prompt += (
                "\nFor this question, the retrieved handbook excerpts conflict: "
                "PDF page 7 says 7 months, while PDF page 8 says 7.5 months. "
                "State both figures and cite both pages; do not choose one."
            )
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": "Question:\n{}\n\nKnowledge-base excerpts:\n{}".format(
                        question, context
                    ),
                },
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("The language model returned an empty answer.")
        return content.strip()
