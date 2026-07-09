#!/usr/bin/env python3
import subprocess, sys, os, re, threading, time, urllib.request
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

if sys.platform == "win32":
    import ctypes
    ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)

FFMPEG = r"C:\ffmpeg-8.1.1-essentials_build\bin\ffmpeg.exe"
YT_DLP = [sys.executable, "-m", "yt_dlp"]
CFLAG  = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

BG, SURFACE, BORDER = "#f8f9fa", "#ffffff", "#dee2e6"
BLUE, BLUE_H        = "#0d6efd", "#0b5ed7"
TEXT, MUTED         = "#212529", "#6c757d"
GREEN, RED, ORANGE  = "#198754", "#dc3545", "#fd7e14"
FONT    = ("Segoe UI", 10)
FONT_SM = ("Segoe UI", 9)
FONT_LG = ("Segoe UI", 11, "bold")

def sanitize(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()

def get_video_id(url):
    m = re.search(r"/hls/(\d+)\.m3u8", url)
    return m.group(1) if m else None


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("netdownloader")
        self.geometry("600x560")
        self.resizable(False, False)
        self.configure(bg=BG)
        self._running = False
        self._build_ui()
        self.eval('tk::PlaceWindow . center')

    def _card(self, pady_top=8):
        f = tk.Frame(self, bg=SURFACE, padx=14, pady=8,
                     highlightthickness=1, highlightbackground=BORDER)
        f.pack(fill="x", padx=16, pady=(pady_top, 0))
        return f

    def _build_ui(self):
        # ── URL ──
        url_card = self._card(pady_top=14)
        tk.Label(url_card, text="URL", font=FONT_SM, bg=SURFACE,
                 fg=MUTED, width=6, anchor="w").pack(side="left")
        self.url_entry = tk.Entry(url_card, font=FONT, bg=BG, fg=TEXT,
                                  insertbackground=TEXT, relief="flat", bd=0,
                                  highlightthickness=1, highlightbackground=BORDER)
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(4, 0))

        # ── Episode name ──
        name_card = self._card()
        tk.Label(name_card, text="Name", font=FONT_SM, bg=SURFACE,
                 fg=MUTED, width=6, anchor="w").pack(side="left")
        self.name_entry = tk.Entry(name_card, font=FONT, bg=BG, fg=TEXT,
                                   insertbackground=TEXT, relief="flat", bd=0,
                                   highlightthickness=1, highlightbackground=BORDER)
        self.name_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(4, 0))

        # ── Audio / subtitle toggles ──
        opt_card = self._card()
        tk.Label(opt_card, text="Audio", font=FONT_SM, bg=SURFACE,
                 fg=MUTED, width=6, anchor="w").pack(side="left")
        self.fr_var   = tk.BooleanVar(value=True)
        self.en_var   = tk.BooleanVar(value=True)
        self.subs_var = tk.BooleanVar(value=True)
        for text, var in [("French", self.fr_var), ("English", self.en_var), ("Subtitles", self.subs_var)]:
            tk.Checkbutton(opt_card, text=text, variable=var, font=FONT_SM,
                           bg=SURFACE, fg=TEXT, selectcolor=BG,
                           activebackground=SURFACE, cursor="hand2").pack(side="left", padx=(4, 8))

        # ── Save to ──
        save_card = self._card()
        tk.Label(save_card, text="Save to", font=FONT_SM, bg=SURFACE,
                 fg=MUTED, width=6, anchor="w").pack(side="left")
        self.folder_entry = tk.Entry(save_card, font=FONT, bg=BG, fg=TEXT,
                                     insertbackground=TEXT, relief="flat", bd=0,
                                     highlightthickness=1, highlightbackground=BORDER)
        self.folder_entry.insert(0, os.path.expanduser("~\\Videos"))
        self.folder_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(4, 6))
        tk.Button(save_card, text="Browse", font=FONT_SM, bg=BORDER, fg=TEXT,
                  activebackground="#ced4da", relief="flat", bd=0, padx=8,
                  cursor="hand2", command=self._browse).pack(side="left")

        # ── Progress (per-track rows, compact like streamrip) ──
        prog_card = self._card()
        self.bars = {}
        for key, label in [("VIDEO", "Video"), ("FR", "Audio FR"), ("EN", "Audio EN"), ("overall", "Overall")]:
            r = tk.Frame(prog_card, bg=SURFACE)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=label, font=FONT_SM, bg=SURFACE, fg=MUTED,
                     width=8, anchor="w").pack(side="left")
            bar = ttk.Progressbar(r, mode="indeterminate")
            bar.pack(side="left", fill="x", expand=True, padx=(4, 8))
            lbl = tk.Label(r, text="—", font=("Consolas", 8), bg=SURFACE, fg=MUTED,
                           width=14, anchor="e")
            lbl.pack(side="left")
            self.bars[key] = (bar, lbl)

        self.status_var = tk.StringVar(value="Ready.")
        tk.Label(prog_card, textvariable=self.status_var, font=("Consolas", 8),
                 bg=SURFACE, fg=MUTED, anchor="w").pack(fill="x", pady=(6, 0))

        # ── Downloaded episodes ──
        ep_card = self._card()
        tk.Label(ep_card, text="Downloaded:", font=FONT_SM,
                 bg=SURFACE, fg=MUTED).pack(side="left")
        self.ep_var = tk.StringVar(value="Browse a folder to see episodes.")
        tk.Label(ep_card, textvariable=self.ep_var, font=FONT_SM,
                 bg=SURFACE, fg=TEXT, wraplength=420,
                 justify="left").pack(side="left", padx=6)

        # ── Buttons ──
        btns = tk.Frame(self, bg=BG)
        btns.pack(pady=10)
        self.dl_btn = self._btn(btns, "⬇  Download", BLUE,     BLUE_H,    self._start, big=True)
        self._btn(btns,               "Clear",        "#6c757d","#5c636a", self._clear)
        self._btn(btns,               "Exit",         RED,      "#b02a37", self.destroy)

    def _btn(self, parent, text, bg, hover, cmd, big=False):
        b = tk.Button(parent, text=text, font=FONT_LG if big else FONT,
                      bg=bg, fg="white", activebackground=hover, activeforeground="white",
                      relief="flat", bd=0, padx=16, pady=7, cursor="hand2", command=cmd)
        b.bind("<Enter>", lambda e, b=b, c=hover: b.config(bg=c))
        b.bind("<Leave>", lambda e, b=b, c=bg:    b.config(bg=c))
        b.pack(side="left", padx=5)
        return b

    def _browse(self):
        d = filedialog.askdirectory()
        if d:
            self.folder_entry.delete(0, tk.END)
            self.folder_entry.insert(0, d)
            self._refresh_episodes(d)

    def _refresh_episodes(self, folder):
        try:
            files = sorted(
                [f[:-4] for f in os.listdir(folder) if f.lower().endswith(".mp4")],
                key=lambda f: os.path.getmtime(os.path.join(folder, f + ".mp4")),
                reverse=True
            )
            self.ep_var.set("  ·  ".join(files[:5]) if files else "No episodes found.")
        except:
            self.ep_var.set("Could not read folder.")

    def _set_bar(self, key, state, text="", color=None):
        bar, lbl = self.bars[key]
        color = color or MUTED
        if state == "run":
            bar.configure(mode="indeterminate"); bar.start(12)
        elif state == "done":
            bar.stop(); bar.configure(mode="determinate"); bar["value"] = 100
        elif state == "error":
            bar.stop(); bar["value"] = 0
        elif state == "reset":
            bar.stop(); bar["value"] = 0; text = "—"; color = MUTED
        lbl.config(text=text, fg=color)

    def _clear(self):
        self.url_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        for key in self.bars:
            self.after(0, lambda k=key: self._set_bar(k, "reset"))
        self.status_var.set("Ready.")

    def _start(self):
        if self._running:
            return
        url    = self.url_entry.get().strip()
        name   = sanitize(self.name_entry.get().strip())
        folder = self.folder_entry.get().strip()
        if not url or not name:
            messagebox.showwarning("Missing info", "Fill in the URL and episode name.")
            return
        if not get_video_id(url):
            messagebox.showerror("Invalid URL", "No video ID found in URL.")
            return
        for key in self.bars:
            self._set_bar(key, "reset")
        self._running = True
        self.dl_btn.config(state="disabled", text="⏳  Downloading…")
        self._set_bar("overall", "run", "Running…", BLUE)
        self.status_var.set("Starting…")
        want_fr, want_en, want_subs = self.fr_var.get(), self.en_var.get(), self.subs_var.get()
        threading.Thread(target=self._download,
                         args=(url, name, folder, want_fr, want_en, want_subs),
                         daemon=True).start()

    def _download(self, url, name, folder, want_fr, want_en, want_subs):
        os.makedirs(folder, exist_ok=True)
        vid_id  = get_video_id(url)
        v_tmp   = os.path.join(folder, f"{name}_v.mp4")
        fr_tmp  = os.path.join(folder, f"{name}_fr.mp4")
        en_tmp  = os.path.join(folder, f"{name}_en.mp4")
        final   = os.path.join(folder, f"{name}.mp4")
        results = {}
        t0      = time.time()

        def dl(bar_key, fmt, out):
            self.after(0, lambda: self._set_bar(bar_key, "run", "Downloading…", BLUE))
            self.after(0, lambda: self.status_var.set(f"Downloading {bar_key}…"))
            t = time.time()
            cmd = YT_DLP + [url, "-f", fmt, "-o", out, "--ffmpeg-location", FFMPEG,
                            "--concurrent-fragments", "16", "--retries", "10",
                            "--fragment-retries", "10", "--no-part"]
            r = subprocess.run(cmd, capture_output=True, text=True, creationflags=CFLAG)
            if r.returncode != 0:
                results[bar_key] = False
                self.after(0, lambda: self._set_bar(bar_key, "error", "Failed", RED))
            else:
                mb  = os.path.getsize(out) / 1024 / 1024
                msg = f"{mb:.0f}MB {time.time()-t:.0f}s"
                results[bar_key] = True
                self.after(0, lambda m=msg: self._set_bar(bar_key, "done", m, GREEN))

        threads = [threading.Thread(target=dl, args=("VIDEO", "600", v_tmp), daemon=True)]
        if want_fr: threads.append(threading.Thread(target=dl, args=("FR", "aac-French",  fr_tmp), daemon=True))
        if want_en: threads.append(threading.Thread(target=dl, args=("EN", "aac-English", en_tmp), daemon=True))
        for t in threads: t.start()
        for t in threads: t.join()

        if not results.get("VIDEO"):
            self.after(0, lambda: self.status_var.set("Video failed. Aborting."))
            self._done(False); return

        self.after(0, lambda: self.status_var.set("Merging…"))
        self.after(0, lambda: self.bars["overall"][1].config(text="Merging…", fg=ORANGE))

        inputs = ["-i", v_tmp];  maps = ["-map", "0:v:0"];  meta = [];  idx = 1
        if want_fr and results.get("FR"):
            inputs += ["-i", fr_tmp];  maps += ["-map", f"{idx}:a:0"]
            meta   += ["-metadata:s:a:0", "language=fre", "-metadata:s:a:0", "title=French",
                       "-disposition:a:0", "default"];  idx += 1
        if want_en and results.get("EN"):
            inputs += ["-i", en_tmp];  maps += ["-map", f"{idx}:a:0"]
            ai = 1 if (want_fr and results.get("FR")) else 0
            meta   += [f"-metadata:s:a:{ai}", "language=eng", f"-metadata:s:a:{ai}", "title=English",
                       f"-disposition:a:{ai}", "0"]

        cmd = [FFMPEG, "-y", "-loglevel", "error"] + inputs + maps + meta + ["-c", "copy", final]
        r   = subprocess.run(cmd, capture_output=True, text=True, creationflags=CFLAG)
        for f in [v_tmp, fr_tmp, en_tmp]:
            if os.path.exists(f): os.remove(f)
        if r.returncode != 0:
            self.after(0, lambda: self.status_var.set(f"Merge failed: {r.stderr[:100]}"))
            self._done(False); return

        mb   = os.path.getsize(final) / 1024 / 1024
        subs = ""
        if want_subs:
            found = []
            for code, lang in [("fr", "FR"), ("en", "EN")]:
                for srt_url in [f"https://subscdn.top/files/{vid_id}/{vid_id}-{code}.srt",
                                f"https://subscdn.top/files/{vid_id}/{vid_id}-{code}.[CC].srt"]:
                    try:
                        urllib.request.urlretrieve(srt_url, os.path.join(folder, f"{name}.{code}.srt"))
                        found.append(lang); break
                    except: continue
            subs = f"  Subs: {', '.join(found) or 'none'}"

        msg = f"✓ {name}.mp4 — {mb:.1f}MB | {time.time()-t0:.0f}s{subs}"
        self.after(0, lambda: self.status_var.set(msg))
        self.after(0, lambda: self._refresh_episodes(folder))
        self._done(True)

    def _done(self, ok):
        self._running = False
        self.after(0, lambda: self._set_bar("overall", "done" if ok else "error",
                                            "Complete ✓" if ok else "Failed ✗",
                                            GREEN if ok else RED))
        self.after(0, lambda: self.dl_btn.config(state="normal", text="⬇  Download"))


if __name__ == "__main__":
    app = App()
    style = ttk.Style(app)
    try: style.theme_use("clam")
    except: pass
    style.configure("Horizontal.TProgressbar",
                    troughcolor=BORDER, background=BLUE,
                    darkcolor=BLUE, lightcolor=BLUE,
                    bordercolor=BORDER, relief="flat")
    app.mainloop()
