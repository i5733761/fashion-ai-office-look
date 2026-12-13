"""Rule-based outfit scoring engine for OfficeLook AI.

The engine works fully offline with no API key. It scores an outfit for a
given situation (lab, interview, first internship day, meeting, daily),
checks colour harmony and weather fit, flags risky or missing items, and
produces concrete improvement suggestions plus a shopping checklist.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SITUATIONS: dict[str, dict[str, Any]] = {
    "lab": {"label": "연구실 출근", "target_formality": 2.5},
    "daily": {"label": "데일리", "target_formality": 3.0},
    "meeting": {"label": "회의", "target_formality": 4.0},
    "intern_first_day": {"label": "인턴 첫 출근", "target_formality": 4.0},
    "interview": {"label": "면접", "target_formality": 4.5},
}

# Base formality (1 = very casual, 5 = very formal) for known item types.
ITEM_FORMALITY: dict[str, float] = {
    "hoodie": 1.5, "tshirt": 1.5, "sweatshirt": 2.0, "knit": 3.0,
    "shirt": 4.0, "blouse": 4.0, "blazer": 4.5, "suit_jacket": 5.0,
    "jeans": 2.0, "shorts": 1.0, "chino": 3.0, "slacks": 4.0,
    "suit_pants": 5.0, "skirt": 3.5,
    "sneakers": 2.0, "sandals": 1.0, "loafers": 4.0, "oxfords": 5.0,
    "boots": 3.0, "heels": 4.0,
    "padding": 2.0, "coat": 4.5, "trench": 4.0, "cardigan": 3.0,
    "denim_jacket": 2.0, "none": 0.0,
}

ITEM_LABELS: dict[str, str] = {
    "hoodie": "후드", "tshirt": "티셔츠", "sweatshirt": "맨투맨",
    "knit": "니트", "shirt": "셔츠", "blouse": "블라우스",
    "blazer": "블레이저", "suit_jacket": "수트 재킷",
    "jeans": "청바지", "shorts": "반바지", "chino": "치노 팬츠",
    "slacks": "슬랙스", "suit_pants": "수트 팬츠", "skirt": "스커트",
    "sneakers": "운동화", "sandals": "샌들", "loafers": "로퍼",
    "oxfords": "옥스퍼드 슈즈", "boots": "부츠", "heels": "힐",
    "padding": "패딩", "coat": "코트", "trench": "트렌치코트",
    "cardigan": "가디건", "denim_jacket": "데님 재킷", "none": "없음",
}

SLOT_LABELS = {"top": "상의", "bottom": "하의", "shoes": "신발", "outer": "아우터"}

NEUTRAL_COLORS = {"white", "black", "gray", "grey", "charcoal", "navy", "beige", "cream", "brown"}
COLOR_LABELS = {
    "white": "화이트", "black": "블랙", "gray": "그레이", "grey": "그레이",
    "charcoal": "차콜", "navy": "네이비", "beige": "베이지", "cream": "크림",
    "brown": "브라운", "blue": "블루", "sky": "스카이블루", "green": "그린",
    "olive": "올리브", "red": "레드", "burgundy": "버건디", "orange": "오렌지",
    "yellow": "옐로", "pink": "핑크", "purple": "퍼플",
}
CLASH_PAIRS = [({"red", "green"}), ({"orange", "purple"}), ({"pink", "orange"}), ({"red", "pink"})]

BUDGET_LABELS = {"value": "가성비 우선", "balanced": "균형", "premium": "퀄리티 우선"}


@dataclass
class Item:
    slot: str
    type: str = "none"
    color: str = "white"
    formality: float | None = None

    @property
    def present(self) -> bool:
        return self.type not in ("", "none", None)

    @property
    def effective_formality(self) -> float:
        if self.formality is not None:
            return max(1.0, min(5.0, float(self.formality)))
        return ITEM_FORMALITY.get(self.type, 3.0)

    @property
    def label(self) -> str:
        return ITEM_LABELS.get(self.type, self.type)


@dataclass
class OutfitInput:
    situation: str = "daily"
    temperature_c: float = 18.0
    budget: str = "balanced"
    items: dict[str, Item] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OutfitInput":
        raw_items = data.get("items") or {}
        items: dict[str, Item] = {}
        for slot in SLOT_LABELS:
            raw = raw_items.get(slot) or {}
            if isinstance(raw, str):
                raw = {"type": raw}
            items[slot] = Item(
                slot=slot,
                type=str(raw.get("type", "none")).lower(),
                color=str(raw.get("color", "white")).lower(),
                formality=raw.get("formality"),
            )
        situation = str(data.get("situation", "daily")).lower()
        if situation not in SITUATIONS:
            raise ValueError(f"unknown situation: {situation!r} (choose from {sorted(SITUATIONS)})")
        budget = str(data.get("budget", "balanced")).lower()
        if budget not in BUDGET_LABELS:
            raise ValueError(f"unknown budget: {budget!r} (choose from {sorted(BUDGET_LABELS)})")
        return cls(
            situation=situation,
            temperature_c=float(data.get("temperature_c", 18)),
            budget=budget,
            items=items,
        )


def _clamp(score: float) -> int:
    return int(round(max(0.0, min(100.0, score))))


def recommend(data: dict[str, Any] | OutfitInput) -> dict[str, Any]:
    """Score an outfit and return a JSON-serialisable recommendation."""
    outfit = data if isinstance(data, OutfitInput) else OutfitInput.from_dict(data)
    situation = SITUATIONS[outfit.situation]
    target = float(situation["target_formality"])
    present = {slot: item for slot, item in outfit.items.items() if item.present}
    risky: list[str] = []
    suggestions: list[str] = []
    checklist: list[str] = []

    # --- completeness -----------------------------------------------------
    completeness = 100.0
    for slot in ("top", "bottom", "shoes"):
        if slot not in present:
            completeness -= 34
            risky.append(f"{SLOT_LABELS[slot]}이(가) 비어 있어요. 코디를 완성하려면 먼저 채워야 해요.")
            checklist.append(f"{SLOT_LABELS[slot]} 1개 고르기 ({situation['label']} 상황에 맞는 격식 수준으로)")
    outer = outfit.items.get("outer")
    has_outer = bool(outer and outer.present)
    if outfit.temperature_c < 10 and not has_outer:
        completeness -= 15
        risky.append("기온이 낮은데 아우터가 없어요. 출근길에 추울 수 있어요.")
        checklist.append("보온 아우터 1개 (코트 또는 패딩 중 상황에 맞는 쪽)")
    if outfit.temperature_c > 24 and has_outer and outer.type in ("coat", "padding"):
        risky.append("기온이 높은데 두꺼운 아우터예요. 더워 보일 수 있어요.")
        suggestions.append("아우터를 가디건처럼 가벼운 걸로 바꾸거나, 들고 다니는 용도로만 쓰세요.")

    # --- formality fit ------------------------------------------------------
    if present:
        avg_formality = sum(i.effective_formality for i in present.values()) / len(present)
    else:
        avg_formality = 0.0
    formality_score = 100.0 - abs(avg_formality - target) * 28
    for slot, item in present.items():
        gap = item.effective_formality - target
        if gap <= -2.0:
            risky.append(
                f"{SLOT_LABELS[slot]}({item.label})가 {situation['label']} 상황보다 많이 캐주얼해요."
            )
            suggestions.append(
                f"{SLOT_LABELS[slot]}를 한 단계 격식 있는 아이템으로 바꿔보세요. "
                f"예: {item.label} 대신 셔츠·슬랙스·로퍼 계열."
            )
            checklist.append(f"{SLOT_LABELS[slot]} 업그레이드 후보 1개 ({BUDGET_LABELS[outfit.budget]} 기준)")
        elif gap >= 2.0 and outfit.situation in ("lab", "daily"):
            risky.append(f"{SLOT_LABELS[slot]}({item.label})가 상황보다 과하게 격식 있어 보일 수 있어요.")
            suggestions.append(f"{SLOT_LABELS[slot]}는 조금 편한 쪽으로 낮추면 연구실·데일리 분위기와 더 잘 맞아요.")

    # --- colour harmony -----------------------------------------------------
    colors = [i.color for i in present.values()]
    non_neutral = [c for c in colors if c not in NEUTRAL_COLORS]
    color_score = 100.0
    if len(set(non_neutral)) >= 3:
        color_score -= 25
        risky.append("포인트 컬러가 세 가지 이상이라 시선이 분산돼요.")
        suggestions.append("포인트 컬러는 한 가지로 줄이고, 나머지는 화이트·네이비·차콜 같은 기본색으로 정리하세요.")
    elif len(set(non_neutral)) == 2:
        color_score -= 10
        suggestions.append("포인트 컬러 두 가지 중 하나를 기본색으로 바꾸면 더 단정해 보여요.")
    color_set = set(colors)
    for pair in CLASH_PAIRS:
        if pair.issubset(color_set):
            color_score -= 20
            labels = "와 ".join(COLOR_LABELS.get(c, c) for c in sorted(pair))
            risky.append(f"{labels} 조합은 서로 튀어 보일 수 있어요.")
            suggestions.append(f"{labels} 중 하나를 네이비나 차콜로 교체해보세요.")
    if colors and len(set(colors)) == 1 and colors[0] == "black":
        color_score -= 8
        suggestions.append("올블랙이면 소재 차이를 주거나, 화이트 셔츠처럼 밝은 포인트를 하나 넣으세요.")

    # --- weather fit --------------------------------------------------------
    weather_score = 100.0
    temp = outfit.temperature_c
    types = {i.type for i in present.values()}
    if temp < 5 and "sandals" in types:
        weather_score -= 35
        risky.append("추운 날 샌들은 계절감이 맞지 않아요.")
    if temp < 8 and "shorts" in types:
        weather_score -= 30
        risky.append("추운 날 반바지는 출근룩으로 어색해요.")
        suggestions.append("하의는 긴 팬츠로 바꾸고, 보온 이너를 챙기세요.")
    if temp > 26 and types & {"coat", "padding", "knit"}:
        weather_score -= 25
        risky.append("더운 날 두꺼운 소재는 답답해 보여요.")
        suggestions.append("상의는 얇은 셔츠나 반팔 니트처럼 통기성 있는 소재로 바꾸세요.")
    if temp < 10 and not has_outer:
        weather_score -= 20
    if 10 <= temp <= 20 and has_outer and outer.type == "padding":
        weather_score -= 12
        suggestions.append("이 기온에서는 패딩보다 코트나 가디건이 계절감에 더 맞아요.")

    # --- overall ------------------------------------------------------------
    overall = (
        _clamp(formality_score) * 0.45
        + _clamp(color_score) * 0.20
        + _clamp(weather_score) * 0.15
        + _clamp(completeness) * 0.20
    )

    # Always return at least three concrete suggestions.
    fallbacks = [
        "거울 앞에서 정면·측면 사진을 찍어 어깨선과 기장이 단정한지 확인하세요.",
        "신발과 벨트·가방 색을 맞추면 같은 옷도 더 정돈돼 보여요.",
        "전날 밤에 옷을 걸어두고 주름만 펴도 첫인상이 달라져요.",
        f"다음에는 {situation['label']} 상황용 기본 조합을 사진으로 남겨두고 그대로 재사용하세요.",
    ]
    for text in fallbacks:
        if len(suggestions) >= 3:
            break
        if text not in suggestions:
            suggestions.append(text)

    if not checklist:
        checklist.append("지금 조합이 괜찮아요. 같은 격식 수준의 상의 1개만 더 있으면 돌려 입기 쉬워요.")
        if outfit.budget == "value":
            checklist.append("구매 전에는 세탁 후에도 형태가 유지되는 소재인지 먼저 확인하세요.")
        elif outfit.budget == "premium":
            checklist.append("자주 입을 기본 아이템은 소재와 마감부터 보고 고르세요.")
        else:
            checklist.append("자주 입는 아이템부터 좋은 소재로, 가끔 입는 건 가성비로 나누세요.")

    if overall >= 85:
        verdict = "바로 입고 나가도 좋은 조합이에요."
    elif overall >= 70:
        verdict = "기본은 갖췄어요. 아래 제안만 반영하면 더 단정해져요."
    elif overall >= 50:
        verdict = "상황과 조금 어긋나는 부분이 있어요. 위험 요소를 먼저 고쳐보세요."
    else:
        verdict = "상황에 맞게 다시 조합하는 편이 좋아요."

    return {
        "situation": outfit.situation,
        "situation_label": situation["label"],
        "temperature_c": outfit.temperature_c,
        "budget": outfit.budget,
        "budget_label": BUDGET_LABELS[outfit.budget],
        "score": _clamp(overall),
        "verdict": verdict,
        "scores": {
            "formality_fit": _clamp(formality_score),
            "color_harmony": _clamp(color_score),
            "weather_fit": _clamp(weather_score),
            "completeness": _clamp(completeness),
        },
        "average_formality": round(avg_formality, 2),
        "target_formality": target,
        "risky_items": risky,
        "suggestions": suggestions[:5],
        "shopping_checklist": checklist,
        "mode": "local-rule-engine",
    }
