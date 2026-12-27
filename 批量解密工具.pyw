# -*- coding: utf-8 -*-
"""
KGM/KGMA 批量解密工具（Windows 图形界面）
依赖：Python 3 自带的 tkinter；解密核心来自同目录 decrypt_kgm.py
仅处理标准酷狗 KGM/KGMA V2 格式。不会修改源文件。
"""
import os
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from decrypt_kgm import decrypt_kgm

AUDIO_EXTS = {"flac", "mp3", "wav", "ogg", "m4a"}

class App:
    def __init__(self, root):
        self.root = root
        root.title("KGM / KGMA 批量解密工具")
        root.geometry("760x540")
        root.minsize(680, 480)
        self.q = queue.Queue()
        self.running = False

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.recursive_var = tk.BooleanVar(value=False)
        self.overwrite_var = tk.BooleanVar(value=False)

        main = ttk.Frame(root, padding=16)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="KGM / KGMA 批量解密工具",
                  font=("Microsoft YaHei UI", 17, "bold")).pack(anchor="w")
        ttk.Label(main, text="选择文件夹，自动解密其中的 .kgm / .kgma 文件。",
                  foreground="#555").pack(anchor="w", pady=(2, 14))

        self._path_row(main, "输入文件夹：", self.input_var, self.pick_input)
        self._path_row(main, "输出文件夹：", self.output_var, self.pick_output)

        opts = ttk.Frame(main)
        opts.pack(fill="x", pady=8)
        ttk.Checkbutton(opts, text="包含所有子文件夹", variable=self.recursive_var).pack(side="left")
        ttk.Checkbutton(opts, text="覆盖同名输出文件", variable=self.overwrite_var).pack(side="left", padx=(18, 0))

        self.start_btn = ttk.Button(main, text="开始批量解密", command=self.start)
        self.start_btn.pack(anchor="w", pady=(8, 10))

        self.progress = ttk.Progressbar(main, mode="determinate")
        self.progress.pack(fill="x")
        self.status = ttk.Label(main, text="等待选择文件夹。")
        self.status.pack(anchor="w", pady=(5, 8))

        ttk.Label(main, text="处理日志：").pack(anchor="w")
        log_frame = ttk.Frame(main)
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(log_frame, height=15, wrap="word", state="disabled",
                           font=("Consolas", 9))
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        self.log.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        ttk.Label(main, text="提示：仅适用于兼容的酷狗 KGM/KGMA 加密格式；游戏资源即使扩展名相同，也不一定兼容。",
                  foreground="#8a5a00", wraplength=700).pack(anchor="w", pady=(10, 0))
        self.root.after(100, self.poll_queue)

    def _path_row(self, parent, label, variable, command):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=label, width=13).pack(side="left")
        ttk.Entry(row, textvariable=variable).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(row, text="浏览…", command=command).pack(side="left")

    def pick_input(self):
        p = filedialog.askdirectory(title="选择包含 KGM/KGMA 文件的文件夹")
        if p:
            self.input_var.set(p)
            if not self.output_var.get():
                self.output_var.set(str(Path(p) / "解密输出"))

    def pick_output(self):
        p = filedialog.askdirectory(title="选择解密文件保存位置")
        if p:
            self.output_var.set(p)

    def write_log(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        if self.running:
            return
        src = Path(self.input_var.get().strip())
        dst = Path(self.output_var.get().strip())
        if not src.is_dir():
            messagebox.showerror("输入有误", "请先选择有效的输入文件夹。")
            return
        if not self.output_var.get().strip():
            messagebox.showerror("输入有误", "请先选择输出文件夹。")
            return
        if dst == src or src in dst.parents:
            # Output inside input is safe because only KGM/KGMA files are enumerated,
            # but avoid accidentally scanning generated folders recursively.
            if self.recursive_var.get() and dst == src:
                messagebox.showerror("路径提醒", "递归处理时，请把输出文件夹放在输入文件夹之外。")
                return

        pattern = "**/*" if self.recursive_var.get() else "*"
        files = [p for p in src.glob(pattern) if p.is_file() and p.suffix.lower() in (".kgm", ".kgma")]
        if not files:
            messagebox.showinfo("没有找到文件", "所选文件夹中没有 .kgm 或 .kgma 文件。")
            return

        self.running = True
        self.start_btn.configure(state="disabled")
        self.progress["maximum"] = len(files)
        self.progress["value"] = 0
        self.write_log(f"发现 {len(files)} 个待处理文件。")
        threading.Thread(target=self.worker, args=(files, dst), daemon=True).start()

    def worker(self, files, dst):
        ok = fail = skipped = 0
        for index, src_file in enumerate(files, 1):
            try:
                # Preserve relative subfolder layout when recursive mode is enabled.
                root_src = Path(self.input_var.get().strip())
                try:
                    rel = src_file.relative_to(root_src)
                except ValueError:
                    rel = Path(src_file.name)
                out_dir = dst / rel.parent
                out_dir.mkdir(parents=True, exist_ok=True)
                stem = src_file.stem
                temp_out = out_dir / (stem + ".decrypted_tmp")
                if temp_out.exists():
                    temp_out.unlink()
                fmt = decrypt_kgm(str(src_file), str(temp_out))
                if fmt not in AUDIO_EXTS:
                    temp_out.unlink(missing_ok=True)
                    raise ValueError("解密结果未识别为常见音频格式（可能不是兼容的酷狗 KGM/KGMA）")
                out_file = out_dir / f"{stem}.{fmt}"
                if out_file.exists() and not self.overwrite_var.get():
                    temp_out.unlink(missing_ok=True)
                    skipped += 1
                    self.q.put(("log", f"[跳过] {src_file.name}：输出已存在"))
                else:
                    if out_file.exists():
                        out_file.unlink()
                    temp_out.replace(out_file)
                    ok += 1
                    self.q.put(("log", f"[成功] {src_file.name}  →  {out_file.name}"))
            except Exception as e:
                fail += 1
                self.q.put(("log", f"[失败] {src_file.name}：{e}"))
            self.q.put(("progress", index, len(files)))
        self.q.put(("done", ok, fail, skipped))

    def poll_queue(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "log":
                    self.write_log(item[1])
                elif item[0] == "progress":
                    self.progress["value"] = item[1]
                    self.status.configure(text=f"正在处理：{item[1]} / {item[2]}")
                elif item[0] == "done":
                    ok, fail, skipped = item[1:]
                    self.running = False
                    self.start_btn.configure(state="normal")
                    self.status.configure(text=f"处理完成：成功 {ok}，失败 {fail}，跳过 {skipped}")
                    self.write_log(f"—— 完成：成功 {ok}，失败 {fail}，跳过 {skipped} ——")
                    messagebox.showinfo("批量解密完成",
                                        f"成功：{ok}\n失败：{fail}\n跳过：{skipped}\n\n输出目录：{self.output_var.get()}")
        except queue.Empty:
            pass
        self.root.after(100, self.poll_queue)

if __name__ == "__main__":
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    App(root)
    root.mainloop()
