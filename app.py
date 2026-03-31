import os
import google.generativeai as genai
from openai import OpenAI
from flask import Flask, render_template, request, jsonify, send_file
import zipfile
import io

app = Flask(__name__)

# --- API ANAHTARLARINIZI BURAYA TIRNAK İÇİNDE YAZIN ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel('models/gemini-2.5-flash')
openai_client = OpenAI(api_key=OPENAI_API_KEY)

def clean_code(text, tag):
    if f"```{tag}" in text:
        text = text.split(f"```{tag}")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    return text.strip()

def get_gemini_response(prompt):
    try:
        response = gemini_model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Hata: {str(e)}"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    user_topic = request.json.get('topic')

    research_prompt = f"Konu: {user_topic}. Bu web sitesi için bir içerik planı ve bölümler belirle. Sadece kısa bir özet metin ver."
    research_context = get_gemini_response(research_prompt)

    html_prompt = f"""
    Konu: {user_topic}. 
    Gereksinim: HTML5 standartlarında tam bir sayfa iskeleti oluştur (doctype, head, body dahil). 
    Önemli: Head kısmında <link rel="stylesheet" href="style.css"> ve Body sonunda <script src="script.js"></script> etiketlerini MUTLAKA ekle. 
    İçerik: {research_context} planına uygun olsun.
    KURAL: Sadece kod yaz, açıklama yapma.
    """
    html_raw = get_gemini_response(html_prompt)
    html_code = clean_code(html_raw, "html")

    design_prompt = f"""
    Bu HTML yapısı için modern bir tasarım yap: {html_code}. 
    Yanıtı tam olarak şu formatta ver:
    ---CSS-START---
    (buraya sadece style.css içeriğini yaz)
    ---CSS-END---
    ---JS-START---
    (buraya sadece script.js içeriğini yaz)
    ---JS-END---
    KURAL: Kodların içine açıklama satırı ekleme, sadece saf kod ver.
    """
    design_raw = get_gemini_response(design_prompt)
    
    try:
        css_code = design_raw.split('---CSS-START---')[1].split('---CSS-END---')[0].strip()
        js_code = design_raw.split('---JS-START---')[1].split('---JS-END---')[0].strip()
    except:
        css_code = clean_code(design_raw, "css")
        js_code = "// JS dosyası oluşturulurken hata oluştu."

    try:
        image_prompt = f"Professional website hero background image for {user_topic}, 4k, high resolution."
        image_response = openai_client.images.generate(model="dall-e-3", prompt=image_prompt, n=1, size="1024x1024")
        image_url = image_response.data[0].url
    except:
        image_url = "https://via.placeholder.com/1024"

    return jsonify({
        "research": research_context,
        "html": html_code,
        "css": css_code,
        "js": js_code,
        "image": image_url
    })


# ✅ YENİ EKLENEN DOWNLOAD ROUTE
@app.route('/download', methods=['POST'])
def download():
    data = request.json

    html = data.get("html", "")
    css = data.get("css", "")
    js = data.get("js", "")

    memory_file = io.BytesIO()

    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("index.html", html)
        zf.writestr("style.css", css)
        zf.writestr("script.js", js)

    memory_file.seek(0)

    return send_file(
        memory_file,
        download_name="website.zip",
        as_attachment=True,
        mimetype='application/zip'
    )

if __name__ == '__main__':
    app.run(debug=True)

import os

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)