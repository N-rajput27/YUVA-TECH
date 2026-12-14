"""Classroom smartboard page. A teacher opens it in the browser on the school computer
connected to the smartboard, types a topic, and shows the AI answer to the whole class.
Run with:  python smartboard.py   then open http://localhost:5000"""
from flask import Flask, jsonify, request

from saathi.brain import Saathi
from saathi.config import load_settings
from saathi.db import Database
from saathi.llm import make_llm

settings = load_settings()
brain = Saathi(Database(settings.db_path), make_llm(settings), settings)
app = Flask(__name__)

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Saathi Smartboard</title>
<style>
 body{font-family:system-ui,sans-serif;margin:0;background:#f6f8fc;color:#1f2a5c}
 header{background:#1f2a5c;color:#fff;padding:16px 28px;font-size:28px;font-weight:700}
 main{padding:24px 28px;max-width:1100px;margin:auto}
 .row{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:14px}
 select,input,button{font-size:24px;padding:12px;border-radius:10px;border:2px solid #c9d1e0}
 input{flex:1;min-width:260px} button{background:#e8742c;color:#fff;border:none;cursor:pointer;font-weight:700}
 #answer{background:#fff;border-radius:14px;padding:24px;font-size:34px;line-height:1.5;min-height:240px;white-space:pre-wrap}
 small{display:block;margin-top:12px;font-size:18px;color:#555}
</style></head><body>
<header>Saathi: AI learning tool for the classroom</header>
<main>
 <div class="row">
  <select id="lang"><option value="en">English</option><option value="hi">हिंदी</option></select>
  <select id="cls"><option value="">All classes</option>
   <option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option>
   <option>7</option><option>8</option><option>9</option><option>10</option><option>11</option><option>12</option></select>
 </div>
 <div class="row"><input id="q" placeholder="Type a topic or question..." onkeydown="if(event.key==='Enter')ask()">
  <button onclick="ask()">Ask</button></div>
 <div id="answer">Type a question and press Ask.</div>
 <small>Saathi is an AI and can make mistakes. Teacher, please check the answer before relying on it.</small>
</main>
<script>
async function ask(){
 const a=document.getElementById('answer'); a.textContent='Thinking...';
 const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({question:q.value,class_level:cls.value,language:lang.value})});
 a.textContent=(await r.json()).answer||'Please type a question.';
}
</script></body></html>"""


@app.get("/")
def index():
    return PAGE


@app.post("/ask")
def ask():
    data = request.get_json(silent=True) or {}
    answer = brain.classroom_answer(data.get("question", ""), data.get("class_level", ""), data.get("language", "en"))
    return jsonify(answer=answer)


if __name__ == "__main__":
    print(f"Smartboard page running (AI provider: {settings.llm_provider}). Open http://localhost:5000")
    app.run(host="127.0.0.1", port=5000)
