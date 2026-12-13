"""Command line interface for OfficeLook AI.

Examples:
    python -m officelook.cli --example interview
    python -m officelook.cli --input examples/sample_input.json
    python -m officelook.cli --situation lab --temperature 5 \
        --top hoodie:black --bottom jeans:blue --shoes sneakers:white
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import SITUATIONS, recommend
from .grok import get_grok_advice, grok_available

EXAMPLES: dict[str, dict] = {
    "interview": {
        "situation": "interview", "temperature_c": 8, "budget": "balanced",
        "items": {
            "top": {"type": "shirt", "color": "white"},
            "bottom": {"type": "slacks", "color": "navy"},
            "shoes": {"type": "loafers", "color": "black"},
            "outer": {"type": "coat", "color": "charcoal"},
        },
    },
    "lab": {
        "situation": "lab", "temperature_c": 5, "budget": "value",
        "items": {
            "top": {"type": "hoodie", "color": "gray"},
            "bottom": {"type": "jeans", "color": "blue"},
            "shoes": {"type": "sneakers", "color": "white"},
            "outer": {"type": "padding", "color": "black"},
        },
    },
    "intern_first_day": {
        "situation": "intern_first_day", "temperature_c": 18, "budget": "balanced",
        "items": {
            "top": {"type": "knit", "color": "navy"},
            "bottom": {"type": "chino", "color": "beige"},
            "shoes": {"type": "loafers", "color": "brown"},
            "outer": {"type": "none", "color": "white"},
        },
    },
}


def _parse_item(text: str | None) -> dict:
    if not text:
        return {"type": "none", "color": "white"}
    parts = text.split(":")
    return {"type": parts[0], "color": parts[1] if len(parts) > 1 else "white"}


def format_result(result: dict) -> str:
    lines = [
        f"상황: {result['situation_label']} / 기온 {result['temperature_c']}도 / {result['budget_label']}",
        f"종합 점수: {result['score']}점 - {result['verdict']}",
        "세부 점수: "
        f"격식 {result['scores']['formality_fit']} / "
        f"색 조합 {result['scores']['color_harmony']} / "
        f"날씨 {result['scores']['weather_fit']} / "
        f"완성도 {result['scores']['completeness']}",
    ]
    if result["risky_items"]:
        lines.append("\n주의할 점:")
        lines += [f"- {text}" for text in result["risky_items"]]
    lines.append("\n개선 제안:")
    lines += [f"{i}. {text}" for i, text in enumerate(result["suggestions"], 1)]
    lines.append("\n쇼핑 체크리스트:")
    lines += [f"- {text}" for text in result["shopping_checklist"]]
    if result.get("grok_advice"):
        lines.append("\nGrok 조언:")
        lines.append(result["grok_advice"])
    elif result.get("mode") == "local-rule-engine":
        lines.append("\n(로컬 규칙 엔진 데모 모드입니다. Grok 연동은 README를 참고하세요.)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OfficeLook AI outfit recommendation")
    parser.add_argument("--example", choices=sorted(EXAMPLES), help="run a built-in example")
    parser.add_argument("--input", type=Path, help="JSON input file")
    parser.add_argument("--situation", choices=sorted(SITUATIONS), default="daily")
    parser.add_argument("--temperature", type=float, default=18)
    parser.add_argument("--budget", choices=["value", "balanced", "premium"], default="balanced")
    parser.add_argument("--top", help="type:color, e.g. shirt:white")
    parser.add_argument("--bottom", help="type:color, e.g. slacks:navy")
    parser.add_argument("--shoes", help="type:color, e.g. loafers:black")
    parser.add_argument("--outer", help="type:color, e.g. coat:charcoal")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--use-grok", action="store_true",
                        help="ask Grok for advice if XAI_API_KEY/GROK_API_KEY is set")
    args = parser.parse_args(argv)

    if args.example:
        payload = EXAMPLES[args.example]
    elif args.input:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    else:
        payload = {
            "situation": args.situation,
            "temperature_c": args.temperature,
            "budget": args.budget,
            "items": {
                "top": _parse_item(args.top),
                "bottom": _parse_item(args.bottom),
                "shoes": _parse_item(args.shoes),
                "outer": _parse_item(args.outer),
            },
        }

    result = recommend(payload)
    if args.use_grok:
        advice = get_grok_advice(payload, result)
        if advice:
            result["grok_advice"] = advice
            result["mode"] = "grok"
        elif not grok_available():
            print("Grok API 키가 없어 로컬 데모 모드로 실행합니다.", file=sys.stderr)

    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_result(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
