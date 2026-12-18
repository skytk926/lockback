import json
import os
import urllib.request
import urllib.error
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
day = (datetime.now(ZoneInfo("Asia/Tokyo")).date() - timedelta(days=1)).isoformat()
source = ROOT / "inbox" / f"{day}.json"
if not source.exists():
    print(f"No study notes for {day}; skipping.")
    raise SystemExit(0)

entries = json.loads(source.read_text(encoding="utf-8"))
notes = "\n\n".join(
    "- " + item.get("content", "").strip()
    for item in entries if item.get("content", "").strip()
)
if not notes:
    print("No usable notes; skipping.")
    raise SystemExit(0)

api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise SystemExit("Missing OPENAI_API_KEY repository secret.")

prompt = f"""あなたは中国語話者向けの日本語教師です。次の学習メモを使い、自然で読みやすい日本語の短い記事を作成してください。
対象はN3〜N2学習者。記事は300〜500字程度。メモの語彙・表現・文法を自然な文脈で取り入れ、無理に全部詰め込まないでください。メモにない個人的事実は作らないでください。
日本語の文章と重点词汇では、漢字の直上に振り仮名を表示するため、必ずHTMLのrubyタグ（例：<ruby>従来<rt>じゅうらい</rt></ruby>）を使ってください。難しい漢字だけでなく、学習者が読み間違えやすい漢字にも読みを付けてください。括弧で読み仮名を書く形式は使わないでください。中国語訳には振り仮名を付けないでください。
記事の後に「## 中文翻译」「## 重点词汇」「## 语法提示」を付け、中国語訳・簡潔で正確な説明を記載してください。
出力はMarkdown。最初の見出しは「# {day}｜短い自然な日本語タイトル」。前置きは不要です。
学習日：{day}
学習メモ：
{notes}
"""
payload = json.dumps({
    "model": "gpt-4.1-mini",
    "input": prompt,
    "max_output_tokens": 2200
}, ensure_ascii=False).encode("utf-8")
request = urllib.request.Request(
    "https://api.openai.com/v1/responses",
    data=payload,
    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    method="POST"
)
try:
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))
except urllib.error.HTTPError as exc:
    raise SystemExit(f"OpenAI API error {exc.code}: {exc.read().decode(errors='replace')}")

parts = []
for output in result.get("output", []):
    for content in output.get("content", []):
        if content.get("type") == "output_text":
            parts.append(content.get("text", ""))
article = "\n".join(parts).strip()
if not article:
    raise SystemExit("OpenAI returned no article text.")

folder = ROOT / "articles"
folder.mkdir(exist_ok=True)
(folder / f"{day}.md").write_text(article + "\n", encoding="utf-8")
index_path = folder / "index.json"
try:
    archive = json.loads(index_path.read_text(encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    archive = []
archive = [item for item in archive if item.get("date") != day]
title = next((line[2:].strip() for line in article.splitlines() if line.startswith("# ")), f"{day}｜日语学习文章")
archive.append({"date": day, "title": title, "path": f"{day}.md"})
archive.sort(key=lambda item: item["date"], reverse=True)
index_path.write_text(json.dumps(archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Generated article for {day}")
