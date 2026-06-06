from flask import Flask, request, send_file, render_template_string
import pikepdf
import io
import os

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PDF 암호 제거</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    background: #0f0f0f;
    color: #cccccc;
    font-family: 'Courier New', monospace;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
  }

  .card {
    background: #1a1a1a;
    border-radius: 16px;
    padding: 40px 36px;
    width: 100%;
    max-width: 460px;
    box-shadow: 0 0 40px rgba(0,255,136,0.07);
  }

  h1 {
    font-size: 1.5rem;
    color: #00ff88;
    margin-bottom: 6px;
    letter-spacing: -0.5px;
  }

  .sub {
    font-size: 0.78rem;
    color: #555;
    margin-bottom: 32px;
  }

  label {
    display: block;
    font-size: 0.8rem;
    color: #888;
    margin-bottom: 8px;
    margin-top: 20px;
  }

  .file-area {
    border: 2px dashed #2a2a2a;
    border-radius: 10px;
    padding: 28px;
    text-align: center;
    cursor: pointer;
    transition: border-color 0.2s;
    position: relative;
  }
  .file-area:hover { border-color: #00ff88; }
  .file-area input[type=file] {
    position: absolute;
    inset: 0;
    opacity: 0;
    cursor: pointer;
    width: 100%;
    height: 100%;
  }
  .file-icon { font-size: 2rem; margin-bottom: 8px; }
  .file-name { color: #00ff88; font-size: 0.85rem; margin-top: 6px; }

  .pw-wrap {
    display: flex;
    align-items: center;
    background: #111;
    border-radius: 8px;
    overflow: hidden;
  }
  .pw-wrap input[type=password],
  .pw-wrap input[type=text] {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: #fff;
    font-family: 'Courier New', monospace;
    font-size: 1rem;
    padding: 12px 14px;
  }
  .eye {
    background: none;
    border: none;
    color: #555;
    font-size: 1.1rem;
    padding: 0 14px;
    cursor: pointer;
  }
  .eye:hover { color: #aaa; }

  .btn {
    display: block;
    width: 100%;
    margin-top: 28px;
    padding: 14px;
    background: #00ff88;
    color: #0f0f0f;
    font-family: 'Courier New', monospace;
    font-size: 1rem;
    font-weight: bold;
    border: none;
    border-radius: 10px;
    cursor: pointer;
    transition: background 0.2s;
  }
  .btn:hover { background: #00cc66; }
  .btn:disabled { background: #2a2a2a; color: #555; cursor: not-allowed; }

  .msg {
    margin-top: 16px;
    padding: 12px 14px;
    border-radius: 8px;
    font-size: 0.85rem;
    display: none;
  }
  .msg.error { background: #2a1111; color: #ff4444; display: block; }
  .msg.success { background: #112a1a; color: #00ff88; display: block; }
</style>
</head>
<body>
<div class="card">
  <h1>🔓 PDF 암호 제거</h1>
  <p class="sub">암호를 입력하면 잠금 해제된 PDF를 다운로드합니다</p>

  <form method="POST" enctype="multipart/form-data" id="form">
    <label>PDF 파일</label>
    <div class="file-area" id="dropArea">
      <input type="file" name="pdf" accept=".pdf" id="fileInput" required>
      <div class="file-icon">📄</div>
      <div style="color:#555; font-size:0.85rem;">클릭하여 파일 선택</div>
      <div class="file-name" id="fileName"></div>
    </div>

    <label>암호</label>
    <div class="pw-wrap">
      <input type="password" name="password" id="pwInput" placeholder="PDF 암호 입력" autocomplete="off">
      <button type="button" class="eye" onclick="togglePw()">👁</button>
    </div>

    <button type="submit" class="btn" id="submitBtn">🔓 암호 제거 후 다운로드</button>
  </form>

  {% if error %}
  <div class="msg error">❌ {{ error }}</div>
  {% endif %}
</div>

<script>
  const fileInput = document.getElementById('fileInput');
  const fileName = document.getElementById('fileName');

  fileInput.addEventListener('change', () => {
    fileName.textContent = fileInput.files[0]?.name || '';
  });

  let shown = false;
  function togglePw() {
    const inp = document.getElementById('pwInput');
    shown = !shown;
    inp.type = shown ? 'text' : 'password';
  }

  document.getElementById('form').addEventListener('submit', () => {
    const btn = document.getElementById('submitBtn');
    btn.disabled = true;
    btn.textContent = '처리 중...';
  });
</script>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    if request.method == "POST":
        file = request.files.get("pdf")
        password = request.form.get("password", "")

        if not file or file.filename == "":
            error = "파일을 선택하세요."
        else:
            try:
                pdf_bytes = file.read()
                with pikepdf.open(io.BytesIO(pdf_bytes), password=password) as pdf:
                    out = io.BytesIO()
                    pdf.save(out)
                    out.seek(0)

                base = os.path.splitext(file.filename)[0]
                download_name = base + "_unlocked.pdf"
                return send_file(out,
                                 mimetype="application/pdf",
                                 as_attachment=True,
                                 download_name=download_name)

            except pikepdf.PasswordError:
                error = "암호가 틀렸습니다."
            except Exception as e:
                error = f"오류: {str(e)}"

    return render_template_string(HTML, error=error)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
