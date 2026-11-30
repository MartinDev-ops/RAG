import json
from pathlib import Path

from src.config import ROOT_DIR, get_settings
from src.service import RAGService

QUESTIONS = [
    "How is the final grade calculated?",
    "When are tutor support hours?",
    "Which platform is named as the main LMS in the handbook?",
    "What resources are shared on Google Classroom?",
    "What does the handbook say about the bootcamp duration?",
    "What courses does ZAIO offer?",
    "What does ZAIO's Software Developer Occupational Certificate cover?",
    "What do students build in the Fullstack AI Engineer bootcamp?",
    "Who won the FIFA World Cup in 2010?",
    "What is the capital of Japan?",
]


def main() -> None:
    settings = get_settings()
    service = RAGService.from_settings(settings)
    results = []
    for question in QUESTIONS:
        result = service.ask(question)
        row = {
            "question": question,
            "source": result["source"],
            "answer": result["answer"],
        }
        results.append(row)
        print(json.dumps(row, ensure_ascii=False))
    report_path = ROOT_DIR / "test-results.json"
    report_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("Saved evaluation results to {}".format(report_path))


if __name__ == "__main__":
    main()
