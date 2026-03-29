"""
display.py — Console display with bilingual EN/RU output (Hard AI version).
display.py — Вывод на экран с двуязычным EN/RU выводом (версия сложного ИИ).
"""

from hand_eval import HAND_NAMES

HAND_NAMES_RU = {
    0: "Старшая карта",
    1: "Одна пара",
    2: "Две пары",
    3: "Тройка",
    4: "Стрит",
    5: "Флэш",
    6: "Фулл-хаус",
    7: "Каре",
    8: "Стрит-флэш",
}

RED     = "\033[91m"
GREEN   = "\033[92m"
YELLOW  = "\033[93m"
CYAN    = "\033[96m"
BOLD    = "\033[1m"
RESET   = "\033[0m"
DIM     = "\033[2m"
MAGENTA = "\033[95m"
ORANGE  = "\033[33m"


def _bar(value: float, max_val: float, width: int = 26) -> str:
    if max_val <= 0:
        filled = 0
    else:
        filled = int(round((value / max_val) * width))
    filled = max(0, min(width, filled))
    return "[" + "█" * filled + "░" * (width - filled) + "]"


def banner(title_en: str, title_ru: str = ""):
    print(f"\n{BOLD}{CYAN}{'═'*62}{RESET}")
    if title_ru:
        print(f"{BOLD}{CYAN}  {title_en}  /  {title_ru}{RESET}")
    else:
        print(f"{BOLD}{CYAN}  {title_en}{RESET}")
    print(f"{BOLD}{CYAN}{'═'*62}{RESET}")


def show_cards(label_en: str, label_ru: str, cards: list, color: str = YELLOW):
    card_str = "  ".join(str(c) for c in cards)
    print(f"  {color}{BOLD}{label_en} / {label_ru:<16}{RESET}  {card_str}")


def show_entropy_panel(
    stage_en: str,
    stage_ru: str,
    possible_count: int,
    distribution: dict,
    cat_entropy: float,
    raw_entropy: float,
    raw_max: float = 10.26,
):
    cat_max = 3.17

    print(f"\n  {BOLD}── Uncertainty Analysis / Анализ неопределённости: {stage_en} ──{RESET}")

    print(f"\n  {BOLD}Possible AI hands / Возможных рук у ИИ:{RESET}  {CYAN}{possible_count}{RESET}")
    print(f"  {DIM}  EN: All 2-card combos from cards unseen by the player.")
    print(f"  RU: Все комбинации из 2 карт, которых игрок не видел.{RESET}")

    print(f"\n  {BOLD}Raw Entropy / Сырая энтропия:{RESET}")
    print(f"    H = log₂({possible_count}) = {CYAN}{raw_entropy:.4f} bits/бит{RESET}  "
          f"{_bar(raw_entropy, raw_max)}")
    print(f"  {DIM}  EN: Decreases each round as possibilities are eliminated.")
    print(f"  RU: Уменьшается с каждым раундом — возможностей становится меньше.{RESET}")

    print(f"\n  {BOLD}Category Entropy / Категориальная энтропия:{RESET}")
    print(f"    H(X) = -Σ p(x)·log₂(p(x)) = {CYAN}{cat_entropy:.4f} bits/бит{RESET}  "
          f"{_bar(cat_entropy, cat_max)}")
    print(f"  {DIM}  EN: Spread over hand-strength types — drives AI bluff probability.")
    print(f"  RU: Разброс по типам рук — управляет вероятностью блефа ИИ.{RESET}")

    if cat_entropy >= 2.0:
        level = f"{RED}HIGH/ВЫСОКАЯ — AI unpredictable! / ИИ непредсказуем!{RESET}"
    elif cat_entropy >= 0.8:
        level = f"{YELLOW}MEDIUM/СРЕДНЯЯ — semi-bluff possible / полублеф возможен{RESET}"
    else:
        level = f"{GREEN}LOW/НИЗКАЯ — AI fully rational / ИИ полностью рационален{RESET}"
    print(f"\n  Uncertainty / Неопределённость: {level}")

    print(f"\n  {DIM}Hand-strength distribution / Распределение силы руки:{RESET}")
    for cat in sorted(distribution.keys()):
        p = distribution[cat]
        bar = _bar(p, max_val=1.0, width=18)
        name_en = HAND_NAMES.get(cat, "?")
        name_ru = HAND_NAMES_RU.get(cat, "?")
        print(f"    {name_en:<16} / {name_ru:<16}  {bar}  {p*100:5.1f}%")


def show_ai_decision(reasoning: dict):
    """
    Display the full multi-factor AI reasoning in EN + RU.
    Отображает полное многофакторное обоснование решения ИИ.
    """
    score   = reasoning['score_index']
    hand_en = reasoning['hand_name']
    hand_ru = HAND_NAMES_RU.get(score, hand_en)
    danger  = reasoning['board_danger']
    equity  = reasoning['equity']
    adj_thr = reasoning['adj_threshold']
    base_thr= reasoning['base_threshold']

    print(f"\n  {BOLD}── AI Decision (Hard Mode) / Решение ИИ (Сложный режим) ──{RESET}")

    # Step 1: Hand + Equity
    print(f"\n  {BOLD}[1] Equity Calculation / Расчёт эквити (Монте-Карло){RESET}")
    print(f"    AI's hand / Рука ИИ        : {CYAN}{hand_en} / {hand_ru}{RESET}")
    equity_color = GREEN if equity >= adj_thr else RED
    print(f"    Equity / Эквити            : {equity_color}{equity*100:.1f}%{RESET}  "
          f"{_bar(equity, 1.0, width=20)}")
    print(f"  {DIM}  EN: % of possible player hands the AI beats (Monte-Carlo sample).")
    print(f"  RU: % возможных рук игрока, которые ИИ побеждает (выборка Монте-Карло).{RESET}")

    # Step 2: Board danger
    danger_color = RED if danger >= 0.35 else (YELLOW if danger >= 0.15 else GREEN)
    print(f"\n  {BOLD}[2] Board Texture / Текстура борда{RESET}")
    print(f"    Danger score / Опасность   : {danger_color}{danger:.2f}{RESET}  "
          f"{_bar(danger, 0.5, width=20)}")
    if danger >= 0.35:
        print(f"  {DIM}  EN: Dangerous board! Flush/straight draws present → threshold raised.")
        print(f"  RU: Опасный борд! Флэш/стрит-дро → порог эквити повышен.{RESET}")
    elif danger >= 0.15:
        print(f"  {DIM}  EN: Moderate draw board → threshold slightly raised.")
        print(f"  RU: Умеренный борд с дро → порог немного повышен.{RESET}")
    else:
        print(f"  {DIM}  EN: Safe board, no major draws detected.")
        print(f"  RU: Безопасный борд, значимых дро не обнаружено.{RESET}")

    # Step 3: Threshold
    print(f"\n  {BOLD}[3] Threshold / Порог{RESET}")
    print(f"    Base (stage) / Базовый     : {base_thr:.2f}")
    print(f"    Adjusted     / Скорректир. : {CYAN}{adj_thr:.2f}{RESET}"
          f"  {DIM}(base + danger × 0.3 / база + опасность × 0.3){RESET}")
    print(f"    Equity ≥ threshold?        : "
          f"{'YES / ДА → continue' if equity >= adj_thr else 'NO / НЕТ → fold'}")

    # Step 4: Rational action
    print(f"\n  {BOLD}[4] Rational Action / Рациональное действие{RESET}")
    print(f"    → {reasoning['rational_action'].upper()}")

    # Step 5: Bluff logic
    bp = reasoning['bluff_probability']
    print(f"\n  {BOLD}[5] Bluff Logic / Логика блефа{RESET}")
    print(f"    Bluff probability / Вероятность : {CYAN}{bp*100:.1f}%{RESET}  "
          f"{_bar(bp, 1.0, width=20)}")
    print(f"    In bluff zone (equity 30–55%)   : "
          f"{'YES / ДА' if reasoning['in_bluff_zone'] else 'NO / НЕТ'}")
    print(f"    Entropy ≥ 0.8 (bluff enabled)   : "
          f"{'YES / ДА' if reasoning['can_bluff'] else 'NO / НЕТ'}")

    if reasoning['is_bluffing']:
        print(f"    Bluff activated / Блеф активирован : {RED}{BOLD}YES / ДА{RESET}")
        print(f"  {DIM}  EN: Semi-bluff: equity borderline + high entropy → action flipped!")
        print(f"  RU: Полублеф: пограничное эквити + высокая энтропия → действие инвертировано!{RESET}")
    else:
        print(f"    Bluff activated / Блеф активирован : {GREEN}NO / НЕТ{RESET}")
        if not reasoning['can_bluff']:
            print(f"  {DIM}  EN: Bluff suppressed — equity outside zone or entropy too low.")
            print(f"  RU: Блеф подавлен — эквити вне зоны или энтропия слишком низкая.{RESET}")

    # Final decision
    action = reasoning['action']
    color  = GREEN if action == "continue" else RED
    print(f"\n  ▶ {BOLD}Final / Итог : {color}{action.upper()}{RESET}")


def show_entropy_trend(history: list):
    banner("Information Gain Over Time", "Накопление информации по этапам")

    print(f"  {DIM}EN: Each revealed card removes possibilities → entropy drops.")
    print(f"  RU: Каждая открытая карта уменьшает возможности → энтропия падает.{RESET}\n")

    if not history:
        return

    raw_max = max(h['raw_entropy'] for h in history) or 1.0

    print(f"  {BOLD}{'Stage/Этап':<14} {'Raw H':<10} {'Cat H':<10} Progress{RESET}")
    print(f"  {'─'*60}")
    for h in history:
        bar = _bar(h['raw_entropy'], raw_max, width=20)
        print(f"  {h['stage']:<14} "
              f"{h['raw_entropy']:>6.3f} bit  "
              f"{h['cat_entropy']:>6.3f} bit  "
              f"{bar}")

    raw_drop = history[0]['raw_entropy'] - history[-1]['raw_entropy']
    pct = raw_drop / history[0]['raw_entropy'] * 100

    print(f"\n  {GREEN}Entropy drop: {raw_drop:.3f} bits ({pct:.1f}%) — Pre-Flop → River{RESET}")
    print(f"  {GREEN}Снижение энтропии: {raw_drop:.3f} бит ({pct:.1f}%) — Префлоп → Ривер{RESET}")
    print(f"\n  {DIM}EN: More cards revealed = less uncertainty about AI's hand type.")
    print(f"  RU: Больше карт раскрыто = меньше неопределённости по типу руки ИИ.{RESET}\n")


def show_showdown(
    player_hole: list,
    ai_hole: list,
    community: list,
    player_score: tuple,
    ai_score: tuple,
):
    banner("Showdown — Cards Revealed!", "Вскрытие — Карты открыты!")
    show_cards("Your hole cards", "Ваши карты",  player_hole, GREEN)
    show_cards("AI hole cards",   "Карты ИИ",    ai_hole,     RED)
    show_cards("Community cards", "Общие карты", community,   YELLOW)

    from hand_eval import hand_rank_name
    p_en = hand_rank_name(player_score)
    a_en = hand_rank_name(ai_score)
    p_ru = HAND_NAMES_RU.get(player_score[0], p_en)
    a_ru = HAND_NAMES_RU.get(ai_score[0], a_en)

    print(f"\n  {GREEN}Your best hand / Ваша лучшая комбинация : {BOLD}{p_en} / {p_ru}{RESET}")
    print(f"  {RED}AI best hand   / Лучшая комбинация ИИ  : {BOLD}{a_en} / {a_ru}{RESET}")

    if player_score > ai_score:
        print(f"\n  {GREEN}{BOLD}  🏆  YOU WIN! / ВЫ ПОБЕДИЛИ!{RESET}")
    elif ai_score > player_score:
        print(f"\n  {RED}{BOLD}  💀  AI WINS! / ПОБЕДИЛ ИИ!{RESET}")
    else:
        print(f"\n  {YELLOW}{BOLD}  🤝  IT'S A TIE! / НИЧЬЯ!{RESET}")
