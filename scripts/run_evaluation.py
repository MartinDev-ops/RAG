import json
from pathlib import Path

from src.config import ROOT_DIR, get_settings
from src.service import RAGService

QUESTIONS = [
    "What is the attendance requirement?",
    "How is the final grade calculated?",
    "What percentage is the final project worth?",
    "When are tutor support hours?",
    "How can I ask a coding question outside a support session?",
    "What learning management system is used?",
    "What should I do to get access to my calendar?",
    "What is the bootcamp fee?",
    "What should the final portfolio demonstrate?",
    "How long is the bootcamp?",
    "What courses does ZAIO offer?",
    "Does ZAIO provide training in artificial intelligence?",
    "What is the ZAIO AI Engineer bootcamp?",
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
