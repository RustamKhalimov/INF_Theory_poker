"""
poker_ui.py — Entropy Poker, минималистичный UI на tkinter.

Запуск:  python poker_ui.py
Зависимости: только стандартная библиотека Python (tkinter, math, random, itertools)
"""

import tkinter as tk
from tkinter import font as tkfont
import math, random
from itertools import combinations
from collections import Counter

# ─────────────────────────────────────────────────────────────
#  ПАЛИТРА  (тёмная тема, два акцента)
# ─────────────────────────────────────────────────────────────
BG       = "#0f1117"   # фон окна
PANEL    = "#181c25"   # панели
CARD_BG  = "#ffffff"
CARD_BR  = "#ddd8cc"
RED_CLR  = "#e05252"
BLK_CLR  = "#1a1a1a"
GOLD     = "#c9a84c"
GOLD2    = "#e8c97a"
MUTED    = "#6b7280"
TEXT     = "#e8eaf0"
TEXT2    = "#9ca3af"
GREEN_OK = "#4ade80"
RED_ERR  = "#f87171"
AMBER    = "#fbbf24"
BORDER   = "#2a2f3d"

SUIT_RED = {"♥", "♦"}

# ─────────────────────────────────────────────────────────────
#  КАРТОЧНАЯ ЛОГИКА
# ─────────────────────────────────────────────────────────────
SUITS  = ["♠", "♥", "♦", "♣"]
RANKS  = ["2","3","4","5","6","7","8","9","10","J","Q","K","A"]
RVAL   = {r: i for i, r in enumerate(RANKS)}

HAND_RU = ["Старшая карта","Одна пара","Две пары","Тройка",
           "Стрит","Флэш","Фулл-хаус","Каре","Стрит-флэш"]
HAND_EN = ["High Card","One Pair","Two Pair","Three of a Kind",
           "Straight","Flush","Full House","Four of a Kind","Straight Flush"]


def make_deck():
    d = [{"r": r, "s": s, "v": RVAL[r]} for s in SUITS for r in RANKS]
    random.shuffle(d)
    return d


def score5(cards):
    vals  = sorted([c["v"] for c in cards], reverse=True)
    suits = [c["s"] for c in cards]
    cnt   = Counter(vals)
    freqs = sorted(cnt.values(), reverse=True)
    flush = len(set(suits)) == 1
    uv    = sorted(set(vals))
    straight = len(uv) == 5 and uv[-1] - uv[0] == 4
    if set(uv) == {0, 1, 2, 3, 12}:
        straight, vals = True, [3, 2, 1, 0, -1]
    grp = sorted(cnt.items(), key=lambda x: (x[1], x[0]), reverse=True)
    tb  = tuple(v for v, _ in grp for _ in range(cnt[v]))
    if straight and flush: return (8, tb)
    if freqs[0] == 4:      return (7, tb)
    if freqs[:2]==[3,2]:   return (6, tb)
    if flush:              return (5, tuple(vals))
    if straight:           return (4, tuple(vals))
    if freqs[0] == 3:      return (3, tb)
    if freqs[:2]==[2,2]:   return (2, tb)
    if freqs[0] == 2:      return (1, tb)
    return (0, tb)


def best_score(hole, comm):
    all_cards = hole + comm
    if len(all_cards) < 5:
        return (0, tuple(sorted([c["v"] for c in all_cards], reverse=True)))
    best = None
    for five in combinations(all_cards, 5):
        s = score5(list(five))
        if best is None or s > best:
            best = s
    return best


# ─────────────────────────────────────────────────────────────
#  ЭНТРОПИЯ
# ─────────────────────────────────────────────────────────────
def unseen(known):
    ks = {(c["r"], c["s"]) for c in known}
    return [{"r": r, "s": s, "v": RVAL[r]}
            for s in SUITS for r in RANKS if (r, s) not in ks]


def possible_hands(known):
    return list(combinations(unseen(known), 2))


def distribution(hands, comm):
    if not hands: return {}
    cnt = Counter()
    for h in hands:
        cnt[best_score(list(h), comm)[0]] += 1
    return {k: v / len(hands) for k, v in cnt.items()}


def shannon(dist):
    return -sum(p * math.log2(p) for p in dist.values() if p > 0)


def raw_h(n):
    return math.log2(n) if n > 1 else 0.0


# ─────────────────────────────────────────────────────────────
#  ИИ
# ─────────────────────────────────────────────────────────────
THRESH = {"Pre-Flop": 0.40, "Flop": 0.45, "Turn": 0.50, "River": 0.55}


def board_danger(comm):
    if len(comm) < 3: return 0.0
    d = 0.0
    sc = Counter(c["s"] for c in comm)
    rc = Counter(c["r"] for c in comm)
    ms = max(sc.values())
    if ms >= 3: d += 0.25
    if ms >= 4: d += 0.20
    uv = sorted({c["v"] for c in comm})
    mx, cur = 1, 1
    for i in range(1, len(uv)):
        cur = cur + 1 if uv[i] == uv[i-1] + 1 else 1
        mx = max(mx, cur)
    if mx >= 3: d += 0.15
    if max(rc.values()) >= 2: d += 0.10
    return min(d, 0.50)


def calc_equity(ai_hole, comm, n=150):
    known = ai_hole + comm
    pool  = unseen(known)
    hands = list(combinations(pool, 2))
    sample = random.sample(hands, min(n, len(hands))) if hands else []
    if not sample: return 0.5
    ai_s  = best_score(ai_hole, comm)
    wins  = sum(1 for h in sample if ai_s >= best_score(list(h), comm))
    return wins / len(sample)


def ai_decide(ai_hole, comm, cat_h, stage):
    eq   = calc_equity(ai_hole, comm)
    dng  = board_danger(comm)
    base = THRESH.get(stage, 0.50)
    adj  = min(base + dng * 0.3, 0.75)
    rat  = "continue" if eq >= adj else "fold"
    bp   = min(cat_h / 3.17, 1.0)
    zone = 0.30 <= eq <= 0.55
    can  = zone and cat_h >= 0.8
    bluf = can and random.random() < bp
    act  = ("fold" if rat == "continue" else "continue") if bluf else rat
    score_idx = best_score(ai_hole, comm)[0]
    return {
        "action": act, "equity": eq, "danger": dng,
        "base": base, "adj": adj, "rational": rat,
        "bluff_p": bp, "in_zone": zone, "bluffing": bluf,
        "hand": HAND_RU[score_idx], "score": score_idx,
    }


# ─────────────────────────────────────────────────────────────
#  ГЛАВНЫЙ UI
# ─────────────────────────────────────────────────────────────
class PokerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Entropy Poker")
        self.configure(bg=BG)
        self.resizable(False, False)

        # состояние
        self.deck = []
        self.player_hole = []
        self.ai_hole     = []
        self.community   = []
        self.stage       = "idle"
        self.ai_info     = {}
        self.h_history   = []

        self._build_fonts()
        self._build_layout()
        self._set_idle()

    # ── шрифты ──────────────────────────────────────────────
    def _build_fonts(self):
        self.fn  = tkfont.Font(family="Helvetica Neue", size=11)
        self.fn_b= tkfont.Font(family="Helvetica Neue", size=11, weight="bold")
        self.fn_s= tkfont.Font(family="Helvetica Neue", size=9)
        self.fn_l= tkfont.Font(family="Helvetica Neue", size=15, weight="bold")
        self.fn_t= tkfont.Font(family="Helvetica Neue", size=22, weight="bold")
        self.fn_c= tkfont.Font(family="Helvetica Neue", size=17, weight="bold")
        self.fn_cs=tkfont.Font(family="Helvetica Neue", size=10)

    # ── компоновка ──────────────────────────────────────────
    def _build_layout(self):
        W = 760
        # ── ЛЕВАЯ КОЛОНКА: стол ─────────────────────────────
        left = tk.Frame(self, bg=BG, width=400)
        left.pack(side="left", fill="both", padx=(20, 8), pady=20)
        left.pack_propagate(False)

        # заголовок
        hdr = tk.Frame(left, bg=BG)
        hdr.pack(fill="x", pady=(0, 14))
        tk.Label(hdr, text="ENTROPY POKER", bg=BG, fg=GOLD,
                 font=self.fn_l).pack(side="left")
        tk.Label(hdr, text="Shannon AI", bg=BG, fg=MUTED,
                 font=self.fn_s).pack(side="left", padx=(8,0), pady=(6,0))

        # ── ИИ-зона ─────────────────────────────────────────
        self._ai_zone = self._zone(left, "ИИ  /  AI")
        self._ai_cards_frame = tk.Frame(self._ai_zone, bg=PANEL)
        self._ai_cards_frame.pack(pady=(0,6))
        self._ai_hand_lbl = tk.Label(self._ai_zone, text="", bg=PANEL,
                                     fg=GOLD2, font=self.fn_s)
        self._ai_hand_lbl.pack()

        sep1 = tk.Frame(left, bg=BORDER, height=1)
        sep1.pack(fill="x", pady=10)

        # ── Общие карты ──────────────────────────────────────
        comm_hdr = tk.Label(left, text="ОБЩИЕ КАРТЫ  /  COMMUNITY",
                            bg=BG, fg=MUTED, font=self.fn_s)
        comm_hdr.pack()
        self._comm_frame = tk.Frame(left, bg=BG)
        self._comm_frame.pack(pady=6)
        self._comm_cards = []
        for _ in range(5):
            lbl = self._placeholder_card(self._comm_frame)
            lbl.pack(side="left", padx=3)
            self._comm_cards.append(lbl)

        # ── энтропия под общими картами ─────────────────────
        ent_box = tk.Frame(left, bg=PANEL, padx=12, pady=8)
        ent_box.pack(fill="x", pady=(4,0))
        self._ent_lbl   = self._kv_label(ent_box, "Категор. H(X)", "—")
        self._raw_lbl   = self._kv_label(ent_box, "Сырая   log₂n", "—")
        self._hands_lbl = self._kv_label(ent_box, "Возможных рук", "—")
        # полоса энтропии
        bar_row = tk.Frame(ent_box, bg=PANEL)
        bar_row.pack(fill="x", pady=(4,0))
        tk.Label(bar_row, text="H", bg=PANEL, fg=MUTED,
                 font=self.fn_s, width=12, anchor="w").pack(side="left")
        self._bar_canvas = tk.Canvas(bar_row, bg=BORDER, height=5,
                                     width=200, highlightthickness=0)
        self._bar_canvas.pack(side="left")
        self._bar_fill = self._bar_canvas.create_rectangle(
            0,0,0,5, fill=GOLD, outline="")

        sep2 = tk.Frame(left, bg=BORDER, height=1)
        sep2.pack(fill="x", pady=10)

        # ── игрок-зона ───────────────────────────────────────
        self._pl_zone = self._zone(left, "ВЫ  /  YOU")
        self._pl_cards_frame = tk.Frame(self._pl_zone, bg=PANEL)
        self._pl_cards_frame.pack(pady=(0,4))
        self._pl_hand_lbl = tk.Label(self._pl_zone, text="", bg=PANEL,
                                     fg=GOLD2, font=self.fn_s)
        self._pl_hand_lbl.pack()

        # кнопки
        btn_row = tk.Frame(left, bg=BG)
        btn_row.pack(pady=14)
        self._btn_cont = tk.Button(
            btn_row, text="  Продолжить  ▶  ", command=self._on_continue,
            bg="#c9a84c", fg="#000000", font=self.fn_b,
            relief="raised", bd=3,
            padx=18, pady=10, cursor="hand2",
            activebackground="#e8c97a", activeforeground="#000000")
        self._btn_cont.pack(side="left", padx=6)
        self._btn_fold = tk.Button(
            btn_row, text="  Пас  ✕  ", command=self._on_fold,
            bg="#c0392b", fg="#ffffff", font=self.fn_b,
            relief="raised", bd=3,
            padx=18, pady=10, cursor="hand2",
            activebackground="#e74c3c", activeforeground="#ffffff")
        self._btn_fold.pack(side="left", padx=6)

        # статус-строка
        self._status = tk.Label(left, text="", bg=BG, fg=TEXT2,
                                font=self.fn_s, wraplength=380, justify="left")
        self._status.pack(fill="x")

        # ── ПРАВАЯ КОЛОНКА: анализ ───────────────────────────
        right = tk.Frame(self, bg=BG, width=316)
        right.pack(side="left", fill="both", padx=(8,20), pady=20)
        right.pack_propagate(False)

        tk.Label(right, text="АНАЛИЗ ИИ", bg=BG, fg=MUTED,
                 font=self.fn_s).pack(anchor="w")

        # блок решения ИИ
        self._ai_box = self._panel(right, "Решение ИИ")
        self._ai_rows = {}
        for key, lbl in [
            ("equity",   "Эквити (Монте-Карло)"),
            ("danger",   "Опасность борда"),
            ("adj",      "Порог (с корр.)"),
            ("rational", "Рациональное"),
            ("bluff_p",  "Вероятность блефа"),
            ("bluffing", "Блеф активирован?"),
            ("action",   "Итог"),
        ]:
            self._ai_rows[key] = self._kv_label(self._ai_box, lbl, "—")

        sep3 = tk.Frame(right, bg=BORDER, height=1)
        sep3.pack(fill="x", pady=10)

        # блок распределения рук
        self._dist_box = self._panel(right, "Распределение рук")
        self._dist_rows = {}
        for i, name in enumerate(HAND_RU[:5]):   # топ-5 категорий
            row = tk.Frame(self._dist_box, bg=PANEL)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=name, bg=PANEL, fg=TEXT2,
                     font=self.fn_s, width=16, anchor="w").pack(side="left")
            c = tk.Canvas(row, bg=BORDER, height=4, width=100,
                          highlightthickness=0)
            c.pack(side="left", padx=(4,4))
            f = c.create_rectangle(0,0,0,4, fill=GOLD, outline="")
            pct = tk.Label(row, text="—", bg=PANEL, fg=MUTED,
                           font=self.fn_s, width=4, anchor="e")
            pct.pack(side="left")
            self._dist_rows[i] = (c, f, pct)

        sep4 = tk.Frame(right, bg=BORDER, height=1)
        sep4.pack(fill="x", pady=10)

        # история энтропии
        self._hist_box = self._panel(right, "История H(X)")
        self._hist_canvas = tk.Canvas(self._hist_box, bg=PANEL,
                                      height=60, highlightthickness=0)
        self._hist_canvas.pack(fill="x")
        self._hist_labels = tk.Frame(self._hist_box, bg=PANEL)
        self._hist_labels.pack(fill="x")

    # ── вспомогательные виджеты ─────────────────────────────
    def _zone(self, parent, title):
        outer = tk.Frame(parent, bg=BG)
        outer.pack(fill="x", pady=4)
        tk.Label(outer, text=title, bg=BG, fg=MUTED,
                 font=self.fn_s).pack(anchor="w")
        inner = tk.Frame(outer, bg=PANEL, padx=10, pady=8)
        inner.pack(fill="x")
        return inner

    def _panel(self, parent, title):
        tk.Label(parent, text=title.upper(), bg=BG, fg=MUTED,
                 font=self.fn_s).pack(anchor="w", pady=(4,2))
        f = tk.Frame(parent, bg=PANEL, padx=10, pady=8)
        f.pack(fill="x")
        return f

    def _kv_label(self, parent, key, val):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=1)
        tk.Label(row, text=key, bg=PANEL, fg=TEXT2,
                 font=self.fn_s, width=22, anchor="w").pack(side="left")
        v = tk.Label(row, text=val, bg=PANEL, fg=TEXT,
                     font=self.fn_s, anchor="e")
        v.pack(side="right")
        return v

    def _placeholder_card(self, parent):
        return tk.Label(parent, width=4, height=3,
                        bg=BORDER, relief="flat",
                        font=self.fn_s, text="")

    def _make_card(self, parent, card):
        """Нарисовать карту как Label."""
        is_red = card["s"] in SUIT_RED
        color  = RED_CLR if is_red else BLK_CLR
        rank   = card["r"]
        suit   = card["s"]
        f = tk.Frame(parent, bg=CARD_BG,
                     highlightbackground=CARD_BR,
                     highlightthickness=1,
                     padx=4, pady=4)
        tk.Label(f, text=rank, bg=CARD_BG, fg=color,
                 font=self.fn_c).pack()
        tk.Label(f, text=suit, bg=CARD_BG, fg=color,
                 font=self.fn_cs).pack()
        return f

    def _make_back(self, parent):
        f = tk.Frame(parent, bg="#1e3a8a",
                     highlightbackground="#3b82f6",
                     highlightthickness=1,
                     padx=6, pady=6)
        tk.Label(f, text="♦", bg="#1e3a8a", fg="#4a6fa8",
                 font=self.fn_c).pack()
        return f

    # ── рендер карт ─────────────────────────────────────────
    def _render_cards(self, frame, cards, show_back=False):
        for w in frame.winfo_children():
            w.destroy()
        for c in cards:
            w = self._make_back(frame) if show_back else self._make_card(frame, c)
            w.pack(side="left", padx=3)

    def _render_community(self):
        for i, lbl in enumerate(self._comm_cards):
            lbl.pack_forget()
        for w in self._comm_frame.winfo_children():
            w.destroy()
        for i in range(5):
            if i < len(self.community):
                w = self._make_card(self._comm_frame, self.community[i])
            else:
                w = self._placeholder_card(self._comm_frame)
            w.pack(side="left", padx=3)

    # ── обновление энтропии ─────────────────────────────────
    def _update_entropy(self):
        known   = self.player_hole + self.community
        hands   = possible_hands(known)
        dist    = distribution(hands, self.community)
        cat_h   = shannon(dist)
        raw_hv  = raw_h(len(hands))
        self.current_dist = dist
        self.current_cat_h = cat_h

        self._ent_lbl.config(
            text=f"{cat_h:.3f} бит",
            fg=RED_ERR if cat_h>=2.0 else (AMBER if cat_h>=0.8 else GREEN_OK))
        self._raw_lbl.config(text=f"{raw_hv:.3f} бит", fg=TEXT2)
        self._hands_lbl.config(text=str(len(hands)), fg=TEXT)

        # полоса
        pct = cat_h / 3.17
        self._bar_canvas.coords(self._bar_fill, 0, 0, int(200*pct), 5)
        col = RED_ERR if pct>0.63 else (AMBER if pct>0.25 else GREEN_OK)
        self._bar_canvas.itemconfig(self._bar_fill, fill=col)

        # распределение
        for i in range(5):
            c, f, pct_lbl = self._dist_rows[i]
            p = dist.get(i, 0.0)
            c.coords(f, 0, 0, int(100*p), 4)
            pct_lbl.config(text=f"{int(p*100)}%")

        return cat_h, len(hands)

    def _update_ai_panel(self, info):
        if not info:
            for v in self._ai_rows.values():
                v.config(text="—", fg=TEXT)
            return
        def pct(x): return f"{int(x*100)}%"
        clr = lambda x, thr: GREEN_OK if x else RED_ERR

        self._ai_rows["equity"].config(
            text=pct(info["equity"]),
            fg=GREEN_OK if info["equity"]>=info["adj"] else RED_ERR)
        self._ai_rows["danger"].config(
            text=pct(info["danger"]),
            fg=RED_ERR if info["danger"]>=0.35 else (AMBER if info["danger"]>=0.15 else GREEN_OK))
        self._ai_rows["adj"].config(text=pct(info["adj"]), fg=TEXT2)
        self._ai_rows["rational"].config(
            text="Продолжить" if info["rational"]=="continue" else "Пас",
            fg=GREEN_OK if info["rational"]=="continue" else RED_ERR)
        self._ai_rows["bluff_p"].config(
            text=pct(info["bluff_p"]),
            fg=AMBER if info["bluff_p"]>0.5 else TEXT2)
        self._ai_rows["bluffing"].config(
            text="ДА  [блеф]" if info["bluffing"] else "Нет",
            fg=AMBER if info["bluffing"] else TEXT2)
        act = info["action"]
        self._ai_rows["action"].config(
            text=("ПРОДОЛЖАЕТ" if act=="continue" else "ПАСУЕТ") +
                 (" (блеф)" if info["bluffing"] else ""),
            fg=GREEN_OK if act=="continue" else RED_ERR)

    def _update_history(self, stage_short, cat_h):
        self.h_history.append((stage_short, cat_h))
        c = self._hist_canvas
        c.delete("all")
        for w in self._hist_labels.winfo_children():
            w.destroy()
        n = len(self.h_history)
        if n == 0: return
        max_h = max(h for _, h in self.h_history) or 1.0
        cw = c.winfo_width() or 280
        bar_w = max(8, cw // (n * 2))
        gap   = bar_w // 2
        for i, (lbl, h) in enumerate(self.h_history):
            x0 = i * (bar_w + gap) + 4
            x1 = x0 + bar_w
            frac = h / max_h
            y0 = int(56 * (1 - frac)) + 2
            col = RED_ERR if h>=2.0 else (AMBER if h>=0.8 else GREEN_OK)
            c.create_rectangle(x0, y0, x1, 58, fill=col, outline="")
            c.create_text(x0 + bar_w//2, 59, text=f"{h:.2f}",
                          fill=TEXT2, font=("Helvetica Neue", 7), anchor="n")
            tk.Label(self._hist_labels, text=lbl, bg=PANEL, fg=MUTED,
                     font=self.fn_s,
                     width=bar_w+gap).pack(side="left")

    # ── состояния игры ───────────────────────────────────────
    def _set_idle(self):
        self.stage = "idle"
        self._render_cards(self._ai_cards_frame, [], show_back=False)
        self._render_cards(self._pl_cards_frame, [], show_back=False)
        self._render_community()
        self._ai_hand_lbl.config(text="")
        self._pl_hand_lbl.config(text="")
        self._update_ai_panel(None)
        self._status.config(text="", fg=TEXT2)
        self.h_history = []
        self._hist_canvas.delete("all")
        for w in self._hist_labels.winfo_children(): w.destroy()
        self._btn_cont.config(text="Новая игра  ▶", bg=GOLD, state="normal",
                               command=self._new_game)
        self._btn_fold.config(state="disabled", bg="#555555", fg="#999999")

    def _new_game(self):
        self.deck        = make_deck()
        self.player_hole = [self.deck.pop() for _ in range(2)]
        self.ai_hole     = [self.deck.pop() for _ in range(2)]
        self.community   = []
        self.h_history   = []
        self.ai_info     = {}
        self._ai_hand_lbl.config(text="")
        self._pl_hand_lbl.config(text="")
        for w in self._hist_labels.winfo_children(): w.destroy()
        self._hist_canvas.delete("all")

        self._render_cards(self._ai_cards_frame, [None, None], show_back=True)
        self._render_cards(self._pl_cards_frame, self.player_hole)
        self._render_community()

        cat_h, n_hands = self._update_entropy()
        self._update_history("Префлоп", cat_h)
        self._update_ai_panel(None)
        self._set_stage_buttons("Флоп  ▶")
        self.stage = "preflop"
        self._status.config(
            text=f"Карты розданы. H(X)={cat_h:.3f} бит — максимальная неопределённость.",
            fg=TEXT2)

    def _do_flop(self):
        for _ in range(3):
            self.community.append(self.deck.pop())
        self._after_community("Флоп", "Тёрн  ▶", "flop")

    def _do_turn(self):
        self.community.append(self.deck.pop())
        self._after_community("Тёрн", "Ривер  ▶", "turn")

    def _do_river(self):
        self.community.append(self.deck.pop())
        self._after_community("Ривер", "Вскрытие  ▶", "river")

    def _after_community(self, stage_name, next_btn, stage_key):
        self._render_community()
        cat_h, n_hands = self._update_entropy()
        self._update_history(stage_name, cat_h)

        stage_map = {"flop":"Flop","turn":"Turn","river":"River"}
        info = ai_decide(self.ai_hole, self.community, cat_h,
                         stage_map[stage_key])
        self.ai_info = info
        self._update_ai_panel(info)

        # обновить руку игрока
        ps = best_score(self.player_hole, self.community)
        self._pl_hand_lbl.config(text=HAND_RU[ps[0]])

        act = info["action"]
        if act == "fold":
            self._status.config(
                text=f"ИИ спасовал на {stage_name}! Вы победили!",
                fg=GREEN_OK)
            self._btn_cont.config(text="Новая игра  ▶", bg="#c9a84c",
                                   command=self._new_game, state="normal")
            self._btn_fold.config(state="disabled", bg="#555555", fg="#999999")
            self.stage = "done"
            self.after(200, lambda sn=stage_name: self._show_result_popup(
                "Победа!",
                f"ИИ спасовал на этапе \"{sn}\"\n\nВаша рука оказалась сильнее.",
                "#27ae60", "Сыграть ещё"))
            return

        bluff_note = "  (блефует!)" if info["bluffing"] else ""
        self._status.config(
            text=f"ИИ продолжает{bluff_note}. H(X)={cat_h:.3f} бит | "
                 f"Эквити ИИ={int(info['equity']*100)}%",
            fg=AMBER if info["bluffing"] else TEXT2)

        self.stage = stage_key
        if stage_key == "river":
            self._set_stage_buttons("Вскрытие  ▶")
            self._btn_cont.config(command=self._do_showdown)
        else:
            self._set_stage_buttons(next_btn)


    def _show_result_popup(self, title, message, color, btn_text="Новая игра"):
        """Красивое всплывающее окно с результатом."""
        popup = tk.Toplevel(self)
        popup.title("")
        popup.configure(bg="#12151e")
        popup.resizable(False, False)
        popup.grab_set()   # блокируем основное окно

        # Центрируем относительно главного окна
        self.update_idletasks()
        px = self.winfo_x() + self.winfo_width()  // 2 - 200
        py = self.winfo_y() + self.winfo_height() // 2 - 130
        popup.geometry(f"400x260+{px}+{py}")

        # Цветная полоса сверху
        tk.Frame(popup, bg=color, height=6).pack(fill="x")

        body = tk.Frame(popup, bg="#12151e", padx=30, pady=24)
        body.pack(fill="both", expand=True)

        # Иконка-буква в цветном круге (через Canvas)
        icon_canvas = tk.Canvas(body, bg="#12151e", width=60, height=60,
                                highlightthickness=0)
        icon_canvas.pack(pady=(0, 14))
        icon_canvas.create_oval(5, 5, 55, 55, fill=color, outline="")
        icon_letter = title[0]   # "П" / "И" / "Н"
        icon_canvas.create_text(30, 30, text=icon_letter,
                                fill="#ffffff", font=("Helvetica Neue", 24, "bold"))

        tk.Label(body, text=title, bg="#12151e", fg="#ffffff",
                 font=tkfont.Font(family="Helvetica Neue", size=18, weight="bold")
                 ).pack()

        tk.Label(body, text=message, bg="#12151e", fg="#aaaaaa",
                 font=tkfont.Font(family="Helvetica Neue", size=11),
                 wraplength=320, justify="center").pack(pady=(6, 20))

        def close_and_new():
            popup.destroy()
            self._new_game()

        def close_only():
            popup.destroy()

        btn_frame = tk.Frame(body, bg="#12151e")
        btn_frame.pack()

        tk.Button(
            btn_frame, text=btn_text,
            bg=color, fg="#000000" if color == "#c9a84c" else "#ffffff",
            font=tkfont.Font(family="Helvetica Neue", size=11, weight="bold"),
            relief="raised", bd=2, padx=20, pady=8, cursor="hand2",
            activebackground=color,
            command=close_and_new
        ).pack(side="left", padx=6)

        tk.Button(
            btn_frame, text="Закрыть",
            bg="#2a2f3d", fg="#aaaaaa",
            font=tkfont.Font(family="Helvetica Neue", size=11),
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=close_only
        ).pack(side="left", padx=6)

    def _do_showdown(self):
        self._render_cards(self._ai_cards_frame, self.ai_hole, show_back=False)
        ai_s  = best_score(self.ai_hole, self.community)
        pl_s  = best_score(self.player_hole, self.community)
        ai_h  = HAND_RU[ai_s[0]]
        pl_h  = HAND_RU[pl_s[0]]
        self._ai_hand_lbl.config(text=ai_h)
        self._pl_hand_lbl.config(text=pl_h)

        if pl_s > ai_s:
            msg, col      = f"Вы победили! ({pl_h} > {ai_h})", GREEN_OK
            popup_title   = "Победа!"
            popup_msg     = f"Ваша комбинация: {pl_h}\nКомбинация ИИ:  {ai_h}\n\nВы обыграли ИИ!"
            popup_color   = "#27ae60"
        elif ai_s > pl_s:
            msg, col      = f"Победил ИИ! ({ai_h} > {pl_h})", RED_ERR
            popup_title   = "Поражение"
            popup_msg     = f"Ваша комбинация: {pl_h}\nКомбинация ИИ:  {ai_h}\n\nИИ оказался сильнее."
            popup_color   = "#c0392b"
        else:
            msg, col      = f"Ничья! ({pl_h})", AMBER
            popup_title   = "Ничья"
            popup_msg     = f"Обе комбинации: {pl_h}\n\nРавная игра — никто не победил."
            popup_color   = "#c9a84c"

        self._status.config(text=msg, fg=col)
        self._btn_cont.config(text="Новая игра  ▶", bg="#c9a84c",
                               command=self._new_game, state="normal")
        self._btn_fold.config(state="disabled", bg="#555555", fg="#999999")
        self.stage = "done"
        self.after(300, lambda t=popup_title, m=popup_msg, c=popup_color:
                   self._show_result_popup(t, m, c, "Сыграть ещё"))

    # ── кнопки ──────────────────────────────────────────────
    def _set_stage_buttons(self, cont_text):
        stage_fn = {
            "Флоп  ▶":      self._do_flop,
            "Тёрн  ▶":      self._do_turn,
            "Ривер  ▶":     self._do_river,
            "Вскрытие  ▶":  self._do_showdown,
        }
        fn = stage_fn.get(cont_text, self._do_flop)
        self._btn_cont.config(text=cont_text, bg="#c9a84c", fg="#000000", state="normal", command=fn)
        self._btn_fold.config(state="normal", bg="#c0392b", fg="#ffffff", command=self._on_fold)

    def _on_continue(self):
        pass  # перезаписывается через config

    def _on_fold(self):
        if self.stage in ("preflop","flop","turn","river"):
            self._status.config(text="Вы спасовали. ИИ победил.", fg=RED_ERR)
            self._btn_cont.config(text="Новая игра  ▶", bg="#c9a84c",
                                   command=self._new_game, state="normal")
            self._btn_fold.config(state="disabled", bg="#555555", fg="#999999")
            self.stage = "done"
            self.after(200, lambda: self._show_result_popup(
                "Поражение",
                "Вы спасовали.\n\nИИ забирает раунд.",
                "#c0392b", "Сыграть ещё"))


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = PokerApp()
    # Задать минимальный размер и центрировать окно
    app.update_idletasks()
    W, H = 800, 800
    sx = (app.winfo_screenwidth()  - W) // 2
    sy = (app.winfo_screenheight() - H) // 2
    app.geometry(f"{W}x{H}+{sx}+{sy}")
    app.mainloop()
