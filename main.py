"""
main.py — Entropy Poker: Simplified Texas Hold'em with Shannon Entropy AI.
main.py — Энтропийный покер: упрощённый Texas Hold'em с ИИ на основе энтропии.

Game flow / Порядок игры:
  1. Deal 2 hole cards each / Раздача по 2 карты каждому
  2. Pre-Flop  → initial entropy / начальная энтропия
  3. Flop      → 3 community cards / 3 общих карты  → decisions / решения
  4. Turn      → 1 community card  / 1 общая карта   → decisions / решения
  5. River     → 1 community card  / 1 общая карта   → decisions / решения
  6. Showdown  → compare hands / сравниваем руки
"""

import sys

from deck      import Deck
from ai        import AIPlayer
from entropy   import compute_possible_hands, entropy_from_hands
from hand_eval import best_hand_score
from display   import (
    banner, show_cards, show_entropy_panel, show_ai_decision,
    show_entropy_trend, show_showdown,
    GREEN, YELLOW, RED, BOLD, RESET, CYAN, DIM
)


def player_decision() -> str:
    """Prompt player. Returns 'continue' or 'fold'."""
    while True:
        raw = input(
            f"\n  {BOLD}Your move / Ваш ход — "
            f"[c] Continue/Продолжить  |  [f] Fold/Пас : {RESET}"
        ).strip().lower()
        if raw in ('c', 'continue'):
            return 'continue'
        if raw in ('f', 'fold'):
            return 'fold'
        print("  ⚠  Enter 'c' or 'f' / Введите 'c' или 'f'.")


def play_stage(
    stage_en: str,
    stage_ru: str,
    new_community: list,
    community_cards: list,
    player_hole: list,
    ai: AIPlayer,
    entropy_history: list,
) -> bool:
    """
    Reveal cards, compute entropy, collect decisions.
    Returns False if someone folds (game ends).

    Открывает карты, считает энтропию, собирает решения.
    Возвращает False, если кто-то пасует (игра заканчивается).
    """
    community_cards.extend(new_community)

    banner(stage_en, stage_ru)
    show_cards("Community cards", "Общие карты",  community_cards, YELLOW)
    show_cards("Your hole cards", "Ваши карты",   player_hole,     GREEN)

    # Entropy / Энтропия ─────────────────────────────────────────────────
    known_to_player = player_hole + community_cards
    possible_hands  = compute_possible_hands(known_to_player)
    distribution, cat_h, raw_h = entropy_from_hands(possible_hands, community_cards)

    entropy_history.append({
        "stage":       stage_en,
        "raw_entropy": raw_h,
        "cat_entropy": cat_h,
        "n_hands":     len(possible_hands),
    })

    show_entropy_panel(stage_en, stage_ru, len(possible_hands),
                       distribution, cat_h, raw_h)

    print(f"\n  {'─'*58}")

    # AI decision / Решение ИИ ───────────────────────────────────────────
    ai_action, reasoning = ai.decide(
        community_cards, cat_h, len(possible_hands), stage_en
    )
    show_ai_decision(reasoning)

    if ai_action == 'fold':
        print(f"\n  {RED}{BOLD}  AI folded! You win! / ИИ спасовал! Вы победили!{RESET}\n")
        return False

    # Player decision / Решение игрока ───────────────────────────────────
    p_action = player_decision()
    if p_action == 'fold':
        print(f"\n  {RED}{BOLD}  You folded! AI wins! / Вы спасовали! Победил ИИ!{RESET}\n")
        return False

    print(f"  {GREEN}Both continue / Оба продолжают игру...{RESET}")
    return True


def preflop_analysis(player_hole: list, entropy_history: list):
    """Show initial maximum entropy before any community cards."""
    banner("Pre-Flop", "Префлоп")
    show_cards("Your hole cards", "Ваши карты", player_hole, GREEN)
    print(f"  {YELLOW}{BOLD}AI hole cards / Карты ИИ :{RESET}  "
          f"{YELLOW}??  ??{RESET}  {DIM}(hidden / скрыты){RESET}")

    possible_hands = compute_possible_hands(player_hole)
    distribution, cat_h, raw_h = entropy_from_hands(possible_hands, [])

    entropy_history.append({
        "stage":       "Pre-Flop",
        "raw_entropy": raw_h,
        "cat_entropy": cat_h,
        "n_hands":     len(possible_hands),
    })

    show_entropy_panel("Pre-Flop", "Префлоп", len(possible_hands),
                       distribution, cat_h, raw_h)

    print(f"\n  {CYAN}EN: Entropy is near maximum — we know almost nothing about the AI's hand.{RESET}")
    print(f"  {CYAN}RU: Энтропия максимальна — мы почти ничего не знаем о руке ИИ.{RESET}")
    print(f"  {CYAN}    Watch how it decreases as cards are revealed!")
    print(f"       Наблюдайте, как она снижается по мере раскрытия карт!{RESET}")
    input(f"\n  {BOLD}Press Enter / Нажмите Enter → Flop / Флоп ▶{RESET}")


def main():
    banner(
        "ENTROPY POKER — Simplified Texas Hold'em",
        "ЭНТРОПИЙНЫЙ ПОКЕР — Упрощённый Texas Hold'em"
    )
    print(f"""
  {BOLD}EN — How to play:{RESET}
  • 1 human vs 1 AI.  At each stage choose [c]ontinue or [f]old.
  • The AI's decisions are driven by Shannon entropy H(X).
  • High entropy → AI is uncertain → may BLUFF (acts randomly).
  • Low entropy  → AI plays RATIONALLY based on its hand strength.
  • Survive to the River → Showdown determines the winner!

  {BOLD}RU — Как играть:{RESET}
  • 1 человек против ИИ.  На каждом этапе: [c] продолжить / [f] пас.
  • Решения ИИ основаны на энтропии Шеннона H(X).
  • Высокая энтропия → ИИ неуверен → может БЛЕФОВАТЬ (случайные действия).
  • Низкая энтропия  → ИИ играет РАЦИОНАЛЬНО на основе силы своей руки.
  • Дойдите до ривера → вскрытие определит победителя!

  {DIM}Shannon Entropy / Энтропия Шеннона:  H(X) = -Σ p(x)·log₂(p(x)){RESET}
""")
    input(f"  {BOLD}Press Enter to start / Нажмите Enter для начала ▶{RESET}")

    # Setup / Подготовка ─────────────────────────────────────────────────
    deck        = Deck()
    player_hole = deck.deal(2)
    ai_hole     = deck.deal(2)
    ai          = AIPlayer(ai_hole)
    community   = []
    history     = []

    # Pre-Flop / Префлоп ─────────────────────────────────────────────────
    preflop_analysis(player_hole, history)

    # Flop / Флоп (3 cards / карты) ─────────────────────────────────────
    if not play_stage("Flop", "Флоп", deck.deal(3),
                      community, player_hole, ai, history):
        show_entropy_trend(history)
        return

    input(f"\n  {BOLD}Press Enter / Нажмите Enter → Turn / Тёрн ▶{RESET}")

    # Turn / Тёрн (1 card / карта) ───────────────────────────────────────
    if not play_stage("Turn", "Тёрн", deck.deal(1),
                      community, player_hole, ai, history):
        show_entropy_trend(history)
        return

    input(f"\n  {BOLD}Press Enter / Нажмите Enter → River / Ривер ▶{RESET}")

    # River / Ривер (1 card / карта) ─────────────────────────────────────
    if not play_stage("River", "Ривер", deck.deal(1),
                      community, player_hole, ai, history):
        show_entropy_trend(history)
        return

    # Summary / Итог по энтропии ─────────────────────────────────────────
    show_entropy_trend(history)

    # Showdown / Вскрытие ────────────────────────────────────────────────
    input(f"  {BOLD}Press Enter to reveal / Нажмите Enter для вскрытия ▶{RESET}")

    player_score = best_hand_score(player_hole, community)
    ai_score     = best_hand_score(ai_hole,     community)
    show_showdown(player_hole, ai_hole, community, player_score, ai_score)

    print(f"\n  {DIM}Thanks for playing! / Спасибо за игру!{RESET}\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Goodbye! / До свидания!\n")
        sys.exit(0)
