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
usable = [item for item in entries if item.get("content", "").strip()]
if not usable:
    print("No usable notes; skipping.")
    raise SystemExit(0)
notes = "\n\n".join(
    f"[{item.get('category', 'other')}] {item.get('content', '').strip()}"
    for item in usable
)

api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise SystemExit("Missing OPENAI_API_KEY repository secret.")

def generate(prompt, max_tokens=3500):
    payload = json.dumps({
        "model": "gpt-4.1-mini",
        "input": prompt,
        "max_output_tokens": max_tokens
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
    text = "\n".join(parts).strip()
    if not text:
        raise SystemExit("OpenAI returned no text.")
    return text

furigana = "日本語の漢字にはHTML ruby/rtタグで読み仮名を付ける（例：<ruby>従来<rt>じゅうらい</rt></ruby>）。括弧で読みを書く形式は禁止。中国語訳には振り仮名を付けない。"
article_prompt = f"""あなたは中国語話者向けの日本語教師です。次の学習メモを使い、自然で読みやすい日本語の短い記事を作成してください。
対象はN3〜N2学習者。記事は300〜500字程度。メモの語彙・表現・文法を自然な文脈で取り入れ、無理に全部詰め込まないでください。メモにない個人的事実は作らないでください。
{furigana}
記事の後に「## 中文翻译」「## 语法提示」を付け、中国語訳・簡潔で正確な説明を記載してください。重点词汇一覧は別ファイルで作るため、この記事には作らないでください。
出力はMarkdown。最初の見出しは「# {day}｜短い自然な日本語タイトル」。前置きは不要です。
学習日：{day}
学習メモ：
{notes}
"""
vocab_prompt = f"""あなたは中国語話者向けの日本語語彙教師です。次の学習記録を漏れなく復習用の語彙・表現一覧にしてください。
最重要ルール：記録に含まれる日本語の単語・表現・固有名詞・対比例をすべて拾うこと。記事に使った語だけに限定しない。重複は整理してよいが、意味の異なる語や別の読みは省略しない。記録にある語彙項目を網羅する。
各項目は「日本語（漢字の直上にruby/rtでふりがな）— 中国語の意味・簡潔な日本語説明 — 必要なら短い例文」の形にする。読みのある漢字語、N2相当語もできる限りすべてルビを付ける。中国語訳にはルビ不要。表記がかな・カタカナのみなら無理にルビを付けない。
「混同しやすい表現の違い」欄を設け、記録内で比較された語（例：さっぱり／あっさり、何だか／何とか、企画／計画）を対比して説明する。読みの異なる語は読み分けも説明する。
カテゴリー別に整理し、必要なら「単語」「表达」「混同しやすい表現」「句子练习」に分ける。中国語で説明する。内容を水増しせず、記録にない意味を作らない。
Markdownで出力し、最初の見出しは「# {day}｜昨日单词与表达」。前置きは不要。
学習記録（以下の全件を確認）：
{notes}
"""
article = generate(article_prompt, 2600)
vocabulary = generate(vocab_prompt, 4200)

articles_dir = ROOT / "articles"
articles_dir.mkdir(exist_ok=True)
(articles_dir / f"{day}.md").write_text(article + "\n", encoding="utf-8")
article_index_path = articles_dir / "index.json"
try:
    article_archive = json.loads(article_index_path.read_text(encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    article_archive = []
article_archive = [item for item in article_archive if item.get("date") != day]
article_title = next((line[2:].strip() for line in article.splitlines() if line.startswith("# ")), f"{day}｜日语学习文章")
article_archive.append({"date": day, "title": article_title, "path": f"{day}.md"})
article_archive.sort(key=lambda item: item["date"], reverse=True)
article_index_path.write_text(json.dumps(article_archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

vocab_dir = ROOT / "vocabulary"
vocab_dir.mkdir(exist_ok=True)
(vocab_dir / f"{day}.md").write_text(vocabulary + "\n", encoding="utf-8")
vocab_index_path = vocab_dir / "index.json"
try:
    vocab_archive = json.loads(vocab_index_path.read_text(encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    vocab_archive = []
vocab_archive = [item for item in vocab_archive if item.get("date") != day]
vocab_title = next((line[2:].strip() for line in vocabulary.splitlines() if line.startswith("# ")), f"{day}｜昨日单词与表达")
vocab_archive.append({"date": day, "title": vocab_title, "path": f"{day}.md"})
vocab_archive.sort(key=lambda item: item["date"], reverse=True)
vocab_index_path.write_text(json.dumps(vocab_archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Generated daily article and complete vocabulary review for {day}")
