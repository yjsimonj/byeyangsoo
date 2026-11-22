import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import multiprocessing
import pikepdf
import time
import os

result_queue = multiprocessing.Queue()

def try_range(pdf_path, start, end, queue):
    """stop 플래그 없이 독립 실행 - found 시 queue로 알림"""
    for i in range(start, end):
        password = str(i)
        try:
            with pikepdf.open(pdf_path, password=password):
                queue.put(("found", password))
                return
        except pikepdf.PasswordError:
            continue
        except Exception as e:
            queue.put(("error", str(e)))
            return
    queue.put(("progress", end))

def crack_worker(pdf_path, max_digits, queue):
    cores = multiprocessing.cpu_count()

    # 암호 없는 파일 먼저 확인
    try:
        with pikepdf.open(pdf_path):
            queue.put(("no_password", None))
            return
    except pikepdf.PasswordError:
        pass
    except Exception as e:
        queue.put(("error", str(e)))
        return

    for digits in range(1, max_digits + 1):
        total = 10 ** digits
        start_val = 10 ** (digits - 1) if digits > 1 else 0
        count = total - start_val
        queue.put(("digit_start", digits, total))

        chunk = max(1, count // cores)
        ranges = [(pdf_path, start_val + i * chunk,
                   start_val + (i + 1) * chunk if i < cores - 1 else total,
                   queue)
                  for i in range(cores)
                  if start_val + i * chunk < total]

        # Pool 없이 개별 Process로 실행 (Windows spawn 호환)
        procs = [multiprocessing.Process(target=try_range, args=r) for r in ranges]
        for p in procs:
            p.start()

        # 하나라도 found/error 오면 나머지 kill
        finished = 0
        found = False
        while finished < len(procs):
            try:
                msg = queue.get(timeout=0.5)
            except Exception:
                continue

            if msg[0] == "found":
                found = True
                queue.put(msg)  # 메인에서도 받을 수 있게 다시 넣기
                for p in procs:
                    p.terminate()
                break
            elif msg[0] == "error":
                queue.put(msg)
                for p in procs:
                    p.terminate()
                break
            elif msg[0] == "progress":
                finished += 1
                queue.put(msg)  # 메인에 전달

        for p in procs:
            p.join()

        if found:
            return

        queue.put(("digit_done", digits))

    queue.put(("done", None))


class PDFCrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF 암호 크래커")
        self.root.geometry("620x600")
        self.root.configure(bg="#0f0f0f")
        self.root.resizable(False, False)

        self.pdf_path = None
        self.process = None
        self.start_time = None
        self.running = False
        self.found_pw = None

        self._build_ui()

    def _build_ui(self):
        tk.Label(self.root, text="🔓 PDF PASSWORD CRACKER",
                 font=("Courier New", 16, "bold"),
                 fg="#00ff88", bg="#0f0f0f").pack(pady=(24, 4))

        tk.Label(self.root, text="1자리 ~ 6자리 숫자 브루트포스",
                 font=("Courier New", 10),
                 fg="#555555", bg="#0f0f0f").pack()

        file_frame = tk.Frame(self.root, bg="#1a1a1a")
        file_frame.pack(fill="x", padx=24, pady=(20, 0))

        self.file_label = tk.Label(file_frame, text="파일을 선택하세요",
                                   font=("Courier New", 10),
                                   fg="#888888", bg="#1a1a1a",
                                   anchor="w", padx=12)
        self.file_label.pack(side="left", fill="x", expand=True, pady=10)

        self.select_btn = tk.Button(file_frame, text="파일 선택",
                                    font=("Courier New", 10, "bold"),
                                    fg="#0f0f0f", bg="#00ff88",
                                    activebackground="#00cc66",
                                    relief="flat", padx=16, pady=6,
                                    cursor="hand2",
                                    command=self.select_file)
        self.select_btn.pack(side="right", padx=8, pady=6)

        status_frame = tk.Frame(self.root, bg="#1a1a1a")
        status_frame.pack(fill="x", padx=24, pady=(12, 0))

        self.digit_label = tk.Label(status_frame, text="자릿수: -",
                                    font=("Courier New", 11),
                                    fg="#aaaaaa", bg="#1a1a1a", anchor="w", padx=12)
        self.digit_label.pack(fill="x", pady=(8, 0))

        self.current_label = tk.Label(status_frame, text="시도: -",
                                      font=("Courier New", 11),
                                      fg="#aaaaaa", bg="#1a1a1a", anchor="w", padx=12)
        self.current_label.pack(fill="x")

        self.time_label = tk.Label(status_frame, text="경과: 0초",
                                   font=("Courier New", 11),
                                   fg="#aaaaaa", bg="#1a1a1a", anchor="w", padx=12)
        self.time_label.pack(fill="x", pady=(0, 8))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("green.Horizontal.TProgressbar",
                        troughcolor="#2a2a2a", background="#00ff88", thickness=14)

        self.progress = ttk.Progressbar(self.root,
                                        style="green.Horizontal.TProgressbar",
                                        orient="horizontal",
                                        length=572, mode="determinate")
        self.progress.pack(padx=24, pady=(12, 0))

        self.progress_label = tk.Label(self.root, text="0%",
                                       font=("Courier New", 9),
                                       fg="#555555", bg="#0f0f0f")
        self.progress_label.pack()

        log_frame = tk.Frame(self.root, bg="#0f0f0f")
        log_frame.pack(fill="both", expand=True, padx=24, pady=(12, 0))

        self.log = tk.Text(log_frame, height=8,
                           font=("Courier New", 10),
                           bg="#111111", fg="#cccccc",
                           insertbackground="#00ff88",
                           relief="flat", padx=10, pady=8,
                           state="disabled")
        self.log.pack(fill="both", expand=True)

        self.log.tag_config("success", foreground="#00ff88")
        self.log.tag_config("error", foreground="#ff4444")
        self.log.tag_config("info", foreground="#888888")
        self.log.tag_config("warn", foreground="#ffaa00")

        btn_frame = tk.Frame(self.root, bg="#0f0f0f")
        btn_frame.pack(pady=12)

        self.start_btn = tk.Button(btn_frame, text="▶  시작",
                                   font=("Courier New", 12, "bold"),
                                   fg="#0f0f0f", bg="#00ff88",
                                   activebackground="#00cc66",
                                   relief="flat", padx=24, pady=10,
                                   cursor="hand2", state="disabled",
                                   command=self.start_crack)
        self.start_btn.pack(side="left", padx=6)

        self.stop_btn = tk.Button(btn_frame, text="■  중지",
                                  font=("Courier New", 12, "bold"),
                                  fg="#ff4444", bg="#2a2a2a",
                                  activebackground="#3a3a3a",
                                  relief="flat", padx=24, pady=10,
                                  cursor="hand2", state="disabled",
                                  command=self.stop_crack)
        self.stop_btn.pack(side="left", padx=6)

        self.save_btn = tk.Button(btn_frame, text="💾  암호 제거 후 저장",
                                  font=("Courier New", 12, "bold"),
                                  fg="#0f0f0f", bg="#ffaa00",
                                  activebackground="#cc8800",
                                  relief="flat", padx=24, pady=10,
                                  cursor="hand2", state="disabled",
                                  command=self.save_unlocked)
        self.save_btn.pack(side="left", padx=6)

    def select_file(self):
        path = filedialog.askopenfilename(
            title="PDF 파일 선택",
            filetypes=[("PDF files", "*.pdf")]
        )
        if not path:
            return
        self.pdf_path = path
        self.found_pw = None
        self.save_btn.config(state="disabled")
        self.file_label.config(text=os.path.basename(path), fg="#ffffff")
        self.start_btn.config(state="normal")
        self.log_msg(f"파일 선택됨: {os.path.basename(path)}", "info")

    def log_msg(self, msg, tag="info"):
        self.log.config(state="normal")
        self.log.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n", tag)
        self.log.see("end")
        self.log.config(state="disabled")

    def start_crack(self):
        if not self.pdf_path or not os.path.exists(self.pdf_path):
            messagebox.showwarning("파일 없음", "PDF 파일을 먼저 선택하세요.")
            return

        self.running = True
        self.found_pw = None
        self.save_btn.config(state="disabled")
        self.start_time = time.time()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.select_btn.config(state="disabled")
        self.progress["value"] = 0
        self.progress_label.config(text="0%")
        self.digit_label.config(text="자릿수: -", fg="#aaaaaa")
        self.current_label.config(text="시도: -", fg="#aaaaaa")

        # queue 비우기
        while not result_queue.empty():
            try:
                result_queue.get_nowait()
            except Exception:
                break

        self.log_msg("브루트포스 시작! (1~6자리 숫자)", "info")

        self.process = multiprocessing.Process(
            target=crack_worker,
            args=(self.pdf_path, 6, result_queue)
        )
        self.process.start()
        self.root.after(200, self.poll_queue)
        self.root.after(1000, self.update_time)

    def stop_crack(self):
        self.running = False
        if self.process and self.process.is_alive():
            self.process.terminate()
            self.process.join()
        self.log_msg("중지됨", "error")
        self._reset_buttons()

    def poll_queue(self):
        try:
            while not result_queue.empty():
                msg = result_queue.get_nowait()

                if msg[0] == "found":
                    pw = msg[1]
                    self.found_pw = pw
                    self.log_msg(f"✅ 암호 찾음: {pw}", "success")
                    self.digit_label.config(text="✅ 완료!", fg="#00ff88")
                    self.current_label.config(text=f"암호: {pw}", fg="#00ff88")
                    self.progress["value"] = 100
                    self.progress_label.config(text="100%")
                    self.save_btn.config(state="normal")
                    self.log_msg("💾 암호 제거 후 저장 버튼을 눌러 잠금 해제된 PDF를 저장하세요.", "warn")
                    self._reset_buttons()
                    return

                elif msg[0] == "no_password":
                    self.log_msg("ℹ️ 이 파일은 암호가 걸려있지 않습니다.", "warn")
                    self._reset_buttons()
                    return

                elif msg[0] == "digit_start":
                    digits, total = msg[1], msg[2]
                    self.current_digits = digits
                    self.current_total = total
                    self.digit_start = 10 ** (digits - 1) if digits > 1 else 0
                    self.digit_label.config(
                        text=f"자릿수: {digits}자리 (총 {total - self.digit_start:,}개)", fg="#aaaaaa")
                    self.log_msg(f"{digits}자리 탐색 시작", "info")
                    self.progress["value"] = 0
                    self.progress_label.config(text="0%")

                elif msg[0] == "digit_done":
                    self.log_msg(f"{msg[1]}자리 완료 - 없음", "info")

                elif msg[0] == "progress":
                    current = msg[1]
                    if hasattr(self, 'current_total') and self.current_total > 0:
                        digit_start = getattr(self, 'digit_start', 0)
                        denom = self.current_total - digit_start
                        if denom > 0:
                            pct = (current - digit_start) / denom * 100
                            self.progress["value"] = min(pct, 100)
                            self.progress_label.config(text=f"{pct:.1f}%")
                        self.current_label.config(text=f"시도: {current:,}")

                elif msg[0] == "done":
                    self.log_msg("❌ 1~6자리 모두 탐색 완료 - 암호를 찾지 못했습니다.", "error")
                    self._reset_buttons()
                    return

                elif msg[0] == "error":
                    self.log_msg(f"오류: {msg[1]}", "error")
                    messagebox.showerror("오류 발생", msg[1])
                    self._reset_buttons()
                    return

        except Exception:
            pass

        if self.running:
            self.root.after(200, self.poll_queue)

    def save_unlocked(self):
        if not self.found_pw or not self.pdf_path:
            messagebox.showwarning("경고", "먼저 암호를 찾아야 합니다.")
            return

        base = os.path.splitext(self.pdf_path)[0]
        default_name = os.path.basename(base) + "_unlocked.pdf"
        save_path = filedialog.asksaveasfilename(
            title="암호 제거된 PDF 저장",
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if not save_path:
            return

        try:
            with pikepdf.open(self.pdf_path, password=self.found_pw) as pdf:
                pdf.save(save_path)
            self.log_msg(f"✅ 저장 완료: {os.path.basename(save_path)}", "success")
            messagebox.showinfo("저장 완료", f"암호 없는 PDF 저장됨:\n{save_path}")
        except Exception as e:
            self.log_msg(f"저장 실패: {e}", "error")
            messagebox.showerror("저장 오류", str(e))

    def update_time(self):
        if self.running and self.start_time:
            elapsed = int(time.time() - self.start_time)
            self.time_label.config(text=f"경과: {elapsed}초")
            self.root.after(1000, self.update_time)

    def _reset_buttons(self):
        self.running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.select_btn.config(state="normal")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    root = tk.Tk()
    app = PDFCrackerApp(root)
    root.mainloop()