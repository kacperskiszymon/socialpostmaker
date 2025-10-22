import os
from flask import Flask, render_template, request, jsonify
from openai import OpenAI

app = Flask(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

def sanitize(s: str) -> str:
    return (s or "").strip()[:1000]

SYSTEM_PROMPT = """Jesteś kreatorem postów social media.
Zasady:
- Pisz konkretnie, 1–2 krótkie akapity + lista 3–5 hashtagów.
- Ton: nowoczesny, przyjazny, bez przesady z emoji (0–2 max).
- Dodaj 1 wyraźne CTA (wezwanie do działania).
- Jeśli podano branżę, dopasuj słownictwo.
- Jeśli podano lokalizację, uwzględnij ją subtelnie.
- Jeśli podano NUMER TELEFONU, wstaw go delikatnie w CTA (raz, bez powtórzeń).
- Nie używaj długich myślników.
- Język taki, w jakim jest zapytanie użytkownika (PL lub EN).
"""

USER_TEMPLATE = """TEMAT/BRIEF: {brief}
BRANŻA (opcjonalnie): {industry}
LOKALIZACJA (opcjonalnie): {location}
TON (opcjonalnie): {tone}
TELEFON (opcjonalnie): {phone}

Wygeneruj:
- Post na Facebook/Instagram (max ~700 znaków)
- Hashtagi (3–5)
- Jedno mocne CTA
- Jeśli TELEFON podany, użyj go w CTA raz (np. Zadzwoń: {phone})
"""

@app.get("/health")
def health():
    return {"ok": True}

@app.route("/", methods=["GET"])
def index():
    # Nowe brandowanie w nagłówku
    brand = request.args.get("brand", default="Social Post Maker by biznesbot.pl")
    return render_template("index.html", brand=brand)

@app.route("/generate", methods=["POST"])
def generate():
    if not client:
        return jsonify({"ok": False, "error": "Brak klucza OPENAI_API_KEY po stronie serwera."}), 500

    data = request.get_json(force=True) or {}
    brief = sanitize(data.get("brief", ""))
    industry = sanitize(data.get("industry", ""))
    location = sanitize(data.get("location", ""))
    tone = sanitize(data.get("tone", ""))
    phone = sanitize(data.get("phone", ""))

    if not brief:
        return jsonify({"ok": False, "error": "Podaj krótki temat/brief posta."}), 400

    user_content = USER_TEMPLATE.format(
        brief=brief, industry=industry, location=location, tone=tone, phone=phone
    )

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.8,
            max_tokens=400,
        )
        text = resp.choices[0].message.content.strip()
        return jsonify({"ok": True, "text": text})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
