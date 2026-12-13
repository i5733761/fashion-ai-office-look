const COLORS = [
  ["white", "화이트"], ["black", "블랙"], ["gray", "그레이"], ["charcoal", "차콜"],
  ["navy", "네이비"], ["beige", "베이지"], ["cream", "크림"], ["brown", "브라운"],
  ["blue", "블루"], ["sky", "스카이블루"], ["green", "그린"], ["olive", "올리브"],
  ["red", "레드"], ["burgundy", "버건디"], ["orange", "오렌지"], ["yellow", "옐로"],
  ["pink", "핑크"], ["purple", "퍼플"],
];
const DEFAULT_COLORS = { "top-color": "white", "bottom-color": "navy",
  "shoes-color": "black", "outer-color": "charcoal" };

for (const select of document.querySelectorAll("select.color")) {
  for (const [value, label] of COLORS) {
    const option = document.createElement("option");
    option.value = value; option.textContent = label;
    select.appendChild(option);
  }
  select.value = DEFAULT_COLORS[select.id] || "white";
}

fetch("/api/health").then(r => r.json()).then(data => {
  if (data.grok_available) {
    document.getElementById("mode").textContent = "Grok 연동 가능 (서버에 API 키 있음)";
  }
}).catch(() => {});

function item(slot) {
  return {
    type: document.getElementById(`${slot}-type`).value,
    color: document.getElementById(`${slot}-color`).value,
  };
}

function fillList(id, items, emptyText) {
  const list = document.getElementById(id);
  list.innerHTML = "";
  const rows = items && items.length ? items : [emptyText];
  for (const text of rows) {
    const li = document.createElement("li");
    li.textContent = text;
    list.appendChild(li);
  }
}

document.getElementById("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    use_grok: document.getElementById("use-grok").checked,
    outfit: {
      situation: document.getElementById("situation").value,
      temperature_c: Number(document.getElementById("temperature").value),
      budget: document.getElementById("budget").value,
      items: { top: item("top"), bottom: item("bottom"),
               shoes: item("shoes"), outer: item("outer") },
    },
  };
  const response = await fetch("/api/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  const result = document.getElementById("result");
  result.hidden = false;
  if (!response.ok) {
    document.getElementById("score").textContent = "입력 오류";
    document.getElementById("verdict").textContent = data.error || "다시 확인해주세요.";
    return;
  }
  document.getElementById("score").textContent =
    `${data.situation_label} 코디 ${data.score}점`;
  document.getElementById("verdict").textContent = data.verdict;
  const labels = { formality_fit: "격식", color_harmony: "색 조합",
                   weather_fit: "날씨", completeness: "완성도" };
  const bars = document.getElementById("bars");
  bars.innerHTML = "";
  for (const [key, label] of Object.entries(labels)) {
    const row = document.createElement("div");
    row.className = "bar-row";
    row.innerHTML = `<span>${label}</span><div class="bar"><div style="width:${data.scores[key]}%"></div></div><span>${data.scores[key]}점</span>`;
    bars.appendChild(row);
  }
  fillList("risky", data.risky_items, "특별히 주의할 점은 없어요.");
  fillList("suggestions", data.suggestions, "");
  fillList("checklist", data.shopping_checklist, "");
  const grokBox = document.getElementById("grok-box");
  grokBox.hidden = !data.grok_advice;
  if (data.grok_advice) document.getElementById("grok").textContent = data.grok_advice;
  result.scrollIntoView({ behavior: "smooth" });
});
