import pikepdf

try:
    pdf = pikepdf.open("손희창T 1-4회 .pdf", password="")
except pikepdf.PasswordError:
    pass

# 암호 없이 메타데이터만 읽기
with open("손희창T 1-4회 .pdf", "rb") as f:
    header = f.read(1024).decode("latin-1")
    print(header[:20])  # PDF 버전 확인