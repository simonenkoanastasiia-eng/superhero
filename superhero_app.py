import tkinter as tk
from tkinter import ttk
import requests
from PIL import Image, ImageTk
import io
import threading
import random
import os
from dotenv import load_dotenv

load_dotenv()
SUPERHERO_TOKEN = os.getenv("SUPERHERO_TOKEN")
BASE_URL = "https://superheroapi.com/api"

# ====================== ПАЛІТРА ======================
BG = "#020208"
SURFACE = "#070714"
CARD = "#0c0c1f"
CARD2 = "#121232"
BORDER = "#252553"
NEON_CYAN = "#00f5ff"
NEON_PURPLE = "#a100ff"
NEON_PINK = "#ff1493"
NEON_GREEN = "#39ff14"
YELLOW = "#fff000"
TEXT = "#e1e7ff"
MUTED = "#6b729c"
WHITE = "#ffffff"

FALLBACK_HEROES = [
    {"id":"70","name":"Batman","biography":{"full-name":"Bruce Wayne","publisher":"DC Comics","alignment":"good"},"powerstats":{"intelligence":"81","strength":"18","speed":"35","durability":"42","power":"56","combat":"100"},"image":{"url":"https://www.superheroapi.com/images/API/70/thumbnail.jpg"}},
    {"id":"149","name":"Captain America","biography":{"full-name":"Steve Rogers","publisher":"Marvel Comics","alignment":"good"},"powerstats":{"intelligence":"63","strength":"19","speed":"35","durability":"60","power":"50","combat":"95"},"image":{"url":"https://www.superheroapi.com/images/API/149/thumbnail.jpg"}},
    {"id":"346","name":"Iron Man","biography":{"full-name":"Tony Stark","publisher":"Marvel Comics","alignment":"good"},"powerstats":{"intelligence":"100","strength":"85","speed":"70","durability":"85","power":"100","combat":"64"},"image":{"url":"https://www.superheroapi.com/images/API/346/thumbnail.jpg"}},
    {"id":"579","name":"Spider-Man","biography":{"full-name":"Peter Parker","publisher":"Marvel Comics","alignment":"good"},"powerstats":{"intelligence":"90","strength":"55","speed":"67","durability":"74","power":"74","combat":"85"},"image":{"url":"https://www.superheroapi.com/images/API/579/thumbnail.jpg"}},
    {"id":"644","name":"Superman","biography":{"full-name":"Clark Kent","publisher":"DC Comics","alignment":"good"},"powerstats":{"intelligence":"94","strength":"100","speed":"100","durability":"100","power":"100","combat":"85"},"image":{"url":"https://www.superheroapi.com/images/API/644/thumbnail.jpg"}},
]

FALLBACK_IDS = {hero["id"] for hero in FALLBACK_HEROES}
_ALL_HEROES = []


def neon_button(parent, text, command, color=NEON_CYAN, width=None):
    frame = tk.Frame(parent, bg=BG)
    btn_width = width or (len(text) * 9 + 40)
    btn_height = 38
    canvas = tk.Canvas(frame, width=btn_width, height=btn_height, bg=BG, highlightthickness=0, cursor="hand2")
    canvas.pack()

    def draw(hover=False):
        canvas.delete("all")
        glow_col = CARD2 if not hover else BORDER
        for i in range(4, 0, -1):
            canvas.create_rectangle(i, i, btn_width - i, btn_height - i, outline=glow_col, width=1)
        border_col = color if hover else MUTED
        fill_col = CARD2 if hover else BG
        canvas.create_rectangle(1, 1, btn_width - 1, btn_height - 1, outline=border_col, width=2 if hover else 1, fill=fill_col)
        txt_color = color if hover else MUTED
        canvas.create_text(btn_width // 2, btn_height // 2, text=text, fill=txt_color, font=("Courier", 9, "bold"))
    draw()
    canvas.bind("<Enter>", lambda e: draw(True))
    canvas.bind("<Leave>", lambda e: draw(False))
    canvas.bind("<Button-1>", lambda e: command())
    return frame


def stat_bar(parent, label, value, color=NEON_CYAN):
    try:
        val = int(value) if value not in (None, "null", "") else 0
    except:
        val = 0
    row = tk.Frame(parent, bg=CARD2)
    row.pack(fill="x", pady=2)
    tk.Label(row, text=f"{label:<13}", bg=CARD2, fg=MUTED, font=("Courier", 9), width=13, anchor="w").pack(side="left", padx=(8, 4))
    bar_bg = tk.Frame(row, bg=BORDER, height=8, width=160)
    bar_bg.pack(side="left", pady=6)
    bar_bg.pack_propagate(False)
    filled = max(2, int(val * 1.6))
    tk.Frame(bar_bg, bg=color, height=8, width=filled).place(x=0, y=0)
    tk.Label(row, text=f"{val:>3}", bg=CARD2, fg=color, font=("Courier", 9, "bold")).pack(side="left", padx=6)
    return row


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SUPER HEROES")
        self.geometry("1100x780")
        self.minsize(960, 680)
        self.configure(bg=BG)
        self.current_heroes = []
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        # Header
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x")
        tk.Frame(top, bg=NEON_CYAN, height=2).pack(fill="x")
        header = tk.Frame(top, bg=BG)
        header.pack(fill="x", padx=30, pady=18)
        title_f = tk.Frame(header, bg=BG)
        title_f.pack(side="left")
        tk.Label(title_f, text="SUPER", bg=BG, fg=NEON_CYAN, font=("Courier", 28, "bold")).pack(side="left")
        tk.Label(title_f, text=" HEROES", bg=BG, fg=NEON_PINK, font=("Courier", 28, "bold")).pack(side="left")
        
        self.status_var = tk.StringVar(value="ПІДКЛЮЧЕННЯ...")
        tk.Label(header, textvariable=self.status_var, bg=BG, fg=MUTED, font=("Courier", 9)).pack(side="right")
        tk.Frame(top, bg=NEON_PURPLE, height=1).pack(fill="x")

        # Пошук
        sf = tk.Frame(self, bg=SURFACE, pady=14)
        sf.pack(fill="x")
        tk.Frame(sf, bg=NEON_PINK, height=1).pack(fill="x", side="bottom")
        inner = tk.Frame(sf, bg=SURFACE)
        inner.pack(padx=30)

        tk.Label(inner, text="ІМ'Я ГЕРОЯ", bg=SURFACE, fg=NEON_CYAN, font=("Courier", 8, "bold")).grid(row=0, column=0, sticky="w", pady=(0,3))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *x: self.filter_list())
        tk.Entry(inner, textvariable=self.search_var, bg=CARD, fg=NEON_CYAN, insertbackground=NEON_CYAN,
                 relief="flat", font=("Courier", 11), width=36, highlightthickness=1,
                 highlightcolor=NEON_CYAN, highlightbackground=BORDER).grid(row=1, column=0, ipady=8, padx=(0,20))

        tk.Label(inner, text="КАТЕГОРІЯ", bg=SURFACE, fg=NEON_PURPLE, font=("Courier", 8, "bold")).grid(row=0, column=1, sticky="w", pady=(0,3))
        self.cat_var = tk.StringVar(value="Усі")

        # Стильований темний Combobox
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TCombobox", 
                        fieldbackground=CARD, 
                        background=CARD2,
                        foreground=TEXT,
                        arrowcolor=NEON_CYAN,
                        lightcolor=BORDER,
                        darkcolor=BORDER,
                        bordercolor=BORDER)
        style.map("TCombobox", fieldbackground=[('readonly', CARD)])

        combo = ttk.Combobox(inner, textvariable=self.cat_var, 
                            values=["Усі", "Good", "Bad", "Marvel Comics", "DC Comics"], 
                            state="readonly", font=("Courier", 10), style="TCombobox", width=20)
        combo.grid(row=1, column=1, ipady=8, padx=(0,20))
        combo.bind("<<ComboboxSelected>>", lambda e: self.filter_list())

        btn_f = tk.Frame(inner, bg=SURFACE)
        btn_f.grid(row=1, column=2)
        neon_button(btn_f, "[ ПОШУК ]", self.filter_list, NEON_CYAN, 120).pack(side="left", padx=4)
        neon_button(btn_f, "[ РАНДОМ ]", self.random_hero, NEON_PINK, 120).pack(side="left", padx=4)

        # Основна область
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=20, pady=16)

        # Ліва панель (список)
        list_panel = tk.Frame(main, bg=CARD, width=300, highlightthickness=1, highlightbackground=BORDER)
        list_panel.pack(side="left", fill="y", padx=(0,16))
        list_panel.pack_propagate(False)
        lp_header = tk.Frame(list_panel, bg=CARD)
        lp_header.pack(fill="x", padx=12, pady=10)
        tk.Label(lp_header, text="БАЗА ДАНИХ ГЕРОЇВ", bg=CARD, fg=NEON_PINK, font=("Courier", 10, "bold")).pack(side="left")
        self.count_var = tk.StringVar(value="0")
        tk.Label(lp_header, textvariable=self.count_var, bg=CARD, fg=MUTED, font=("Courier", 9)).pack(side="right")
        tk.Frame(list_panel, bg=NEON_PINK, height=1).pack(fill="x")

        lb_frame = tk.Frame(list_panel, bg=CARD)
        lb_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self.listbox = tk.Listbox(lb_frame, bg=CARD, fg=TEXT, selectbackground=NEON_PURPLE, 
                                  selectforeground=WHITE, font=("Courier", 10), relief="flat", borderwidth=0)
        scroll = tk.Scrollbar(lb_frame, orient="vertical", command=self.listbox.yview, width=8)
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self.on_select)

        # Права панель (деталі)
        self.detail_frame = tk.Frame(main, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        self.detail_frame.pack(side="right", fill="both", expand=True)
        self.show_placeholder()

    def show_placeholder(self):
        for w in self.detail_frame.winfo_children():
            w.destroy()
        ph = tk.Frame(self.detail_frame, bg=CARD)
        ph.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(ph, text="ОБЕРІТЬ ГЕРОЯ", bg=CARD, fg=NEON_CYAN, font=("Courier", 14, "bold")).pack(pady=6)

    def _load_data(self):
        threading.Thread(target=self.fetch_and_load, daemon=True).start()

    def fetch_and_load(self):
        heroes = self.fetch_from_api()
        global _ALL_HEROES
        _ALL_HEROES = sorted(heroes, key=lambda x: x.get("name", ""))
        self.after(0, lambda: self.update_list(_ALL_HEROES))

    def fetch_from_api(self):
        try:
            heroes = []
            seen = set()
            for letter in "abcdefghijklmnopqrstuvwxyz":
                r = requests.get(f"{BASE_URL}/{SUPERHERO_TOKEN}/search/{letter}", timeout=8)
                if r.status_code == 200:
                    data = r.json()
                    if data.get("response") == "success":
                        for h in data.get("results", []):
                            if h.get("id") not in seen:
                                seen.add(h.get("id"))
                                heroes.append(h)
            if len(heroes) > 20:
                self.after(0, lambda: self.status_var.set(f"API LIVE · {len(heroes)} героїв"))
                return heroes
        except:
            pass
        self.after(0, lambda: self.status_var.set("ОФЛАЙН · ЛОКАЛЬНІ ДАНІ"))
        return FALLBACK_HEROES

    def update_list(self, heroes):
        self.listbox.delete(0, tk.END)
        self.current_heroes = heroes
        self.count_var.set(str(len(heroes)))
        for hero in heroes:
            name = hero.get("name", "Невідомий")
            align = hero.get("biography", {}).get("alignment", "")
            prefix = "▸ " if align == "good" else "▾ " if align == "bad" else "· "
            self.listbox.insert(tk.END, f"{prefix}{name}")
            if hero.get("id") in FALLBACK_IDS:
                self.listbox.itemconfig(tk.END, fg=YELLOW)

    def filter_list(self):
        query = self.search_var.get().strip().lower()
        cat = self.cat_var.get()
        result = _ALL_HEROES[:]
        if query:
            result = [h for h in result if query in h.get("name", "").lower()]
        if cat != "Усі":
            if cat in ["Good", "Bad"]:
                alignment_map = {"Good": "good", "Bad": "bad"}
                result = [h for h in result if h.get("biography", {}).get("alignment", "").lower() == alignment_map[cat]]
            else:
                result = [h for h in result if cat.lower() in h.get("biography", {}).get("publisher", "").lower()]
        self.update_list(result)

    def on_select(self, event):
        sel = self.listbox.curselection()
        if sel:
            self.show_detail(self.current_heroes[sel[0]])

    def random_hero(self):
        if _ALL_HEROES:
            HeroDetailWindow(self, random.choice(_ALL_HEROES))

    def show_detail(self, hero):
        for w in self.detail_frame.winfo_children():
            w.destroy()
        canvas = tk.Canvas(self.detail_frame, bg=CARD, highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        name = hero.get("name", "Невідомий")
        bio = hero.get("biography", {})
        alignment = bio.get("alignment", "—")
        stats = hero.get("powerstats", {})

        # Зображення
        img_frame = tk.Frame(canvas, bg=CARD2, width=190, height=260, highlightthickness=1, highlightbackground=BORDER)
        canvas.create_window(30, 30, anchor="nw", window=img_frame)
        img_lbl = tk.Label(img_frame, bg=CARD2)
        img_lbl.place(x=0, y=0, width=190, height=260)

        def load_img():
            try:
                url = hero.get("image", {}).get("url")
                if url:
                    r = requests.get(url, timeout=10)
                    img = Image.open(io.BytesIO(r.content)).resize((190, 260), Image.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    self.after(0, lambda: img_lbl.config(image=photo))
                    img_lbl.image = photo
            except:
                pass
        threading.Thread(target=load_img, daemon=True).start()

        # Інформація
        info_x = 240
        tk.Label(canvas, text=name, bg=CARD, fg=NEON_CYAN, font=("Courier", 22, "bold")).place(x=info_x, y=30)
        tk.Label(canvas, text=bio.get("full-name", "—"), bg=CARD, fg=MUTED, font=("Courier", 10)).place(x=info_x, y=65)

        ukr_alignment = "ДОБРИЙ" if alignment == "good" else "ЗЛИЙ" if alignment == "bad" else "НЕЙТРАЛЬНИЙ"
        align_color = NEON_GREEN if alignment == "good" else NEON_PINK if alignment == "bad" else MUTED
        badge = tk.Frame(canvas, bg=align_color)
        canvas.create_window(30, 300, anchor="nw", window=badge)
        tk.Label(badge, text=ukr_alignment, bg=align_color, fg=BG, font=("Courier", 9, "bold")).pack(padx=6, pady=2)

        # Статистика
        stats_frame = tk.Frame(canvas, bg=CARD2)
        canvas.create_window(info_x, 120, anchor="nw", window=stats_frame)
        stat_colors = {"intelligence": NEON_CYAN, "strength": NEON_PINK, "speed": NEON_GREEN, 
                      "durability": YELLOW, "power": NEON_PURPLE, "combat": "#ff6b35"}
        for key, color in stat_colors.items():
            stat_bar(stats_frame, key.upper(), stats.get(key, 0), color)

        # Кнопка детальніше
        btn_f = tk.Frame(canvas, bg=CARD)
        canvas.create_window(30, 370, anchor="nw", window=btn_f)
        neon_button(btn_f, "[ ДЕТАЛЬНІШЕ ]", lambda: HeroDetailWindow(self, hero), NEON_PURPLE, 210).pack()


class HeroDetailWindow(tk.Toplevel):
    def __init__(self, master, hero):
        super().__init__(master)
        self.title(hero.get("name", "Герой"))
        self.geometry("780x720")
        self.configure(bg=BG)
        self.hero = hero
        self._build()

    def _build(self):
        tk.Frame(self, bg=NEON_CYAN, height=2).pack(fill="x")
        hdr = tk.Frame(self, bg=SURFACE, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text=self.hero.get("name", ""), bg=SURFACE, fg=NEON_CYAN, font=("Courier", 26, "bold")).pack()

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        left = tk.Frame(body, bg=BG, width=240)
        left.pack(side="left", fill="y", padx=(0,30))
        left.pack_propagate(False)

        # Зображення
        img_f = tk.Frame(left, bg=CARD2, width=200, height=280, highlightthickness=1, highlightbackground=BORDER)
        img_f.pack()
        self.img_lbl = tk.Label(img_f, bg=CARD2)
        self.img_lbl.place(x=0, y=0, width=200, height=280)
        self._load_image()

        tk.Label(left, text="ХАРАКТЕРИСТИКИ", bg=BG, fg=NEON_PINK, font=("Courier", 9, "bold")).pack(anchor="w", pady=(20,4))
        stats_f = tk.Frame(left, bg=CARD2)
        stats_f.pack(fill="x")
        stats = self.hero.get("powerstats", {})
        stat_colors = {"intelligence": NEON_CYAN, "strength": NEON_PINK, "speed": NEON_GREEN, 
                      "durability": YELLOW, "power": NEON_PURPLE, "combat": "#ff6b35"}
        for key, color in stat_colors.items():
            stat_bar(stats_f, key.upper(), stats.get(key), color)

        # Біографія
        right = tk.Frame(body, bg=BG)
        right.pack(side="right", fill="both", expand=True)

        tk.Label(right, text="БІОГРАФІЯ", bg=BG, fg=NEON_CYAN, font=("Courier", 10, "bold")).pack(anchor="w", pady=(0,6))
        
        info_text = tk.Text(right, bg=CARD2, fg=TEXT, font=("Courier", 10), wrap="word", padx=16, pady=16, relief="flat", height=20)
        scroll = tk.Scrollbar(right, orient="vertical", command=info_text.yview)
        info_text.configure(yscrollcommand=scroll.set)
        info_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        bio = self.hero.get("biography", {})
        info = f"Повне ім'я: {bio.get('full-name', '—')}\n"
        info += f"Видавець: {bio.get('publisher', '—')}\n"
        info += f"Вирівнювання: {bio.get('alignment', '—').upper()}\n\n"
        info += f"Місце народження: {bio.get('place-birth', '—')}\n"
        info += f"Перша поява: {bio.get('first-appearance', '—')}\n"
        info += f"Раса: {bio.get('race', '—')}\n"
        info += f"Стать: {bio.get('gender', '—')}\n"

        info_text.insert("end", info)
        info_text.config(state="disabled")

        # Кнопки
        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(pady=12)
        neon_button(btn_row, "[ ЗАКРИТИ ]", self.destroy, NEON_PINK, 160).pack(side="left", padx=8)

    def _load_image(self):
        def fetch():
            try:
                url = self.hero.get("image", {}).get("url")
                if url:
                    r = requests.get(url, timeout=10)
                    img = Image.open(io.BytesIO(r.content)).resize((200, 280), Image.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    self.after(0, lambda: self.img_lbl.config(image=photo))
                    self.img_lbl.image = photo
            except:
                pass
        threading.Thread(target=fetch, daemon=True).start()


if __name__ == "__main__":
    if not SUPERHERO_TOKEN:
        print("SUPERHERO_TOKEN не знайдено у файлі .env!")
        exit()
    app = App()
    app.mainloop()