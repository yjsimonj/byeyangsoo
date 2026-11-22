import tkinter as tk
from tkinter import filedialog, messagebox
import pikepdf
import os

class PDFUnlockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF 암호 제거")
        self.root.geometry("500x320")
        self.root.configure(bg="#0f0f0f")
        self.root.resizable(False, False)

        self.pdf_path = None
        self._build_ui()

    def _build_ui(self):
        tk.Label(self.root, text="🔓 PDF 암호 제거",
                 font=("Courier New", 18, "bold"),
                 fg="#00ff88", bg="#0f0f0f").pack(pady=(28, 4))

        tk.Label(self.root, text="암호를 입력하면 잠금 해제된 PDF로 저장합니다",
                 font=("Courier New", 9),
                 fg="#555555", bg="#0f0f0f").pack()

        # 파일 선택
        file_frame = tk.Frame(self.root, bg="#1a1a1a")
        file_frame.pack(fill="x", padx=28, pady=(24, 0))

        self.file_label = tk.Label(file_frame, text="파일을 선택하세요",
                                   font=("Courier New", 10),
                                   fg="#888888", bg="#1a1a1a",
                                   anchor="w", padx=12)
        self.file_label.pack(side="left", fill="x", expand=True, pady=10)

        tk.Button(file_frame, text="파일 선택",
                  font=("Courier New", 10, "bold"),
                  fg="#0f0f0f", bg="#00ff88",
                  activebackground="#00cc66",
                  relief="flat", padx=14, pady=6,
                  cursor="hand2",
                  command=self.select_file).pack(side="right", padx=8, pady=6)

        # 암호 입력
        pw_frame = tk.Frame(self.root, bg="#0f0f0f")
        pw_frame.pack(fill="x", padx=28, pady=(16, 0))

        tk.Label(pw_frame, text="암호",
                 font=("Courier New", 11),
                 fg="#aaaaaa", bg="#0f0f0f").pack(side="left", padx=(0, 12))

        self.pw_entry = tk.Entry(pw_frame,
                                 font=("Courier New", 13),
                                 fg="#ffffff", bg="#1a1a1a",
                                 insertbackground="#00ff88",
                                 relief="flat", show="●",
                                 width=24)
        self.pw_entry.pack(side="left", ipady=8, padx=(0, 8))

        # 암호 보기 토글
        self.show_pw = False
        self.eye_btn = tk.Button(pw_frame, text="👁",
                                 font=("Courier New", 12),
                                 fg="#aaaaaa", bg="#1a1a1a",
                                 activebackground="#2a2a2a",
                                 relief="flat", padx=6,
                                 cursor="hand2",
                                 command=self.toggle_pw)
        self.eye_btn.pack(side="left")

        # 상태 메시지
        self.status_label = tk.Label(self.root, text="",
                                     font=("Courier New", 10),
                                     fg="#888888", bg="#0f0f0f")
        self.status_label.pack(pady=(16, 0))

        # 저장 버튼
        tk.Button(self.root, text="🔓  암호 제거 후 저장",
                  font=("Courier New", 13, "bold"),
                  fg="#0f0f0f", bg="#00ff88",
                  activebackground="#00cc66",
                  relief="flat", padx=32, pady=12,
                  cursor="hand2",
                  command=self.unlock).pack(pady=(12, 0))

    def select_file(self):
        path = filedialog.askopenfilename(
            title="PDF 파일 선택",
            filetypes=[("PDF files", "*.pdf")]
        )
        if not path:
            return
        self.pdf_path = path
        name = os.path.basename(path)
        self.file_label.config(text=name, fg="#ffffff")
        self.status_label.config(text="", fg="#888888")

    def toggle_pw(self):
        self.show_pw = not self.show_pw
        self.pw_entry.config(show="" if self.show_pw else "●")

    def unlock(self):
        if not self.pdf_path:
            messagebox.showwarning("파일 없음", "PDF 파일을 먼저 선택하세요.")
            return

        password = self.pw_entry.get()

        # 암호 확인
        try:
            pdf = pikepdf.open(self.pdf_path, password=password)
        except pikepdf.PasswordError:
            self.status_label.config(text="❌ 암호가 틀렸습니다.", fg="#ff4444")
            return
        except Exception as e:
            self.status_label.config(text=f"❌ 오류: {e}", fg="#ff4444")
            return

        # 저장 경로 선택
        base = os.path.splitext(self.pdf_path)[0]
        default_name = os.path.basename(base) + "_unlocked.pdf"
        save_path = filedialog.asksaveasfilename(
            title="저장 위치 선택",
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if not save_path:
            pdf.close()
            return

        try:
            pdf.save(save_path)
            pdf.close()
            self.status_label.config(
                text=f"✅ 저장 완료: {os.path.basename(save_path)}", fg="#00ff88")
            messagebox.showinfo("완료", f"암호 없는 PDF 저장됨:\n{save_path}")
        except Exception as e:
            self.status_label.config(text=f"❌ 저장 실패: {e}", fg="#ff4444")
            messagebox.showerror("저장 오류", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = PDFUnlockApp(root)
    root.mainloop()