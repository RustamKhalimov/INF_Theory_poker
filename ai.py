"""
ai.py — Advanced entropy-driven AI decision engine (Hard difficulty).
ai.py — Продвинутый движок ИИ на основе энтропии (высокая сложность).

Upgrade summary / Что улучшено:
  1. EQUITY CALCULATION / РАСЧЁТ ЭКВИТИ
     AI counts how many of the possible player hands it beats.
     equity = wins / total_possible_player_hands  → 0.0..1.0
     ИИ считает, сколько возможных рук игрока он побеждает.

  2. BOARD TEXTURE ANALYSIS / АНАЛИЗ ТЕКСТУРЫ БОРДА
     Detects dangerous boards: flush-draw-heavy, straight-draw-heavy.
     Raises the required equity threshold when board is dangerous.
     Обнаруживает опасные борды: флэш-дро, стрит-дро.
     Повышает порог эквити на опасных бордах.

  3. SMART BLUFFING / УМНЫЙ БЛЕФ
     Bluff only when: entropy is high AND equity is borderline (0.35–0.55).
     This mimics semi-bluff strategy: not stone cold bluff, not value bet.
     Блефует только при: высокой энтропии И пограничном эквити.
     Имитирует стратегию полублефа.

  4. ENTROPY-GATED AGGRESSION / АГРЕССИЯ ПРИ НИЗКОЙ ЭНТРОПИИ
     Low entropy + high equity → AI is very confident → always continues.
     Low entropy + low equity  → AI is sure it's losing → always folds.
     Низкая энтропия + высокое эквити → ИИ уверен → всегда продолжает.
     Низкая энтропия + низкое эквити  → ИИ уверен, что проигрывает → пас.

  5. STAGE-AWARE THRESHOLDS / ПОРОГИ ПО ЭТАПАМ
     Pre-Flop: equity ≥ 0.40 (wider range, less info)
     Flop:     equity ≥ 0.45
     Turn:     equity ≥ 0.50
     River:    equity ≥ 0.55 (tighter range, full info)
     По мере раскрытия карт ИИ требует более высокого эквити.
"""

import random
from itertools import combinations
from collections import Counter

from hand_eval import best_hand_score, hand_rank_name
from deck import RANKS, SUITS


# ── Constants / Константы ────────────────────────────────────────────────────

MAX_CAT_ENTROPY = 3.17   # log2(9) — max categorical entropy

# Minimum equity to "rationally continue" at each stage
# Минимальное эквити для рационального продолжения по этапам
STAGE_EQUITY_THRESHOLD = {
    "Pre-Flop": 0.40,
    "Flop":     0.45,
    "Turn":     0.50,
    "River":    0.55,
}

# Entropy below this → AI switches to fully rational mode (no bluffing)
# Энтропия ниже этого → ИИ переходит в полностью рациональный режим
LOW_ENTROPY_CUTOFF = 0.8

# Equity band where bluffing is "plausible" (semi-bluff zone)
# Зона эквити, где блеф оправдан (зона полублефа)
BLUFF_EQUITY_MIN = 0.30
BLUFF_EQUITY_MAX = 0.55


# ── Board texture / Анализ текстуры борда ────────────────────────────────────

def _board_danger(community_cards: list) -> float:
    """
    Returns a danger score 0.0–1.0 for the current board.
    Higher = more draws present = AI needs higher equity to continue.

    Возвращает оценку опасности борда 0.0–1.0.
    Выше = больше дро на борде = ИИ требует больше эквити для продолжения.

    Factors / Факторы:
      - Flush draw: 3+ cards of same suit  (+0.25)
      - Flush draw: 4+ cards of same suit  (+0.20 extra)
      - Straight draw: 3+ consecutive ranks (+0.15)
      - Paired board: a rank appears 2+ times (+0.10)
    """
    if len(community_cards) < 3:
        return 0.0

    danger = 0.0
    suits  = [c.suit for c in community_cards]
    values = sorted([c.value for c in community_cards])

    # Flush draw / Флэш-дро
    suit_counts = Counter(suits)
    max_suit    = max(suit_counts.values())
    if max_suit >= 3:
        danger += 0.25
    if max_suit >= 4:
        danger += 0.20

    # Straight draw / Стрит-дро
    unique_vals = sorted(set(values))
    max_consec  = 1
    cur_consec  = 1
    for i in range(1, len(unique_vals)):
        if unique_vals[i] == unique_vals[i-1] + 1:
            cur_consec += 1
            max_consec  = max(max_consec, cur_consec)
        else:
            cur_consec = 1
    if max_consec >= 3:
        danger += 0.15

    # Paired board / Спаренный борд
    rank_counts = Counter(c.rank for c in community_cards)
    if max(rank_counts.values()) >= 2:
        danger += 0.10

    return min(danger, 0.50)   # cap at 0.5 to avoid over-penalising


# ── Equity calculation / Расчёт эквити ──────────────────────────────────────

def _all_unseen(known_cards: list) -> list:
    """Cards not visible to the AI (community excluded too)."""
    from deck import Card
    known_set = set((c.rank, c.suit) for c in known_cards)
    return [Card(r, s) for s in SUITS for r in RANKS
            if (r, s) not in known_set]


def calculate_equity(
    ai_hole: list,
    community_cards: list,
    sample_size: int = 200,
) -> float:
    """
    Monte-Carlo equity: sample random player hands from unseen cards,
    compare each against AI's actual hand + community, count wins.

    Returns equity ∈ [0.0, 1.0]:  fraction of matchups AI wins or ties.

    Монте-Карло эквити: случайно семплируем руки игрока из невидимых карт,
    сравниваем с реальной рукой ИИ + общие карты, считаем победы.

    Возвращает эквити ∈ [0.0, 1.0]: доля расчётов, в которых ИИ побеждает.
    """
    # All cards unseen by the AI = full deck minus AI's own hole cards
    # and community cards (AI knows its own cards + community)
    known_to_ai = ai_hole + community_cards
    unseen      = _all_unseen(known_to_ai)

    if len(unseen) < 2:
        return 0.5   # degenerate case

    possible_player_hands = list(combinations(unseen, 2))

    # Sample to keep it fast / Семплируем для скорости
    if len(possible_player_hands) > sample_size:
        sample = random.sample(possible_player_hands, sample_size)
    else:
        sample = possible_player_hands

    ai_score = best_hand_score(ai_hole, community_cards)

    wins = 0
    for p_hand in sample:
        p_score = best_hand_score(list(p_hand), community_cards)
        if ai_score >= p_score:   # win or tie counts
            wins += 1

    return wins / len(sample)


# ── Main AI class / Основной класс ИИ ───────────────────────────────────────

class AIPlayer:
    def __init__(self, hole_cards: list):
        self.hole_cards = hole_cards
        self.folded     = False

    def decide(
        self,
        community_cards: list,
        entropy: float,
        possible_hand_count: int,
        stage: str,
    ) -> tuple:
        """
        Returns (action, reasoning_dict).
        action: 'continue' | 'fold'

        Multi-factor decision process:
          1. Calculate equity via Monte-Carlo simulation
          2. Analyse board danger (flush/straight draws)
          3. Adjust equity threshold by stage + board danger
          4. Determine rational action: equity ≥ adjusted_threshold → continue
          5. Apply smart bluff only if entropy is high AND in semi-bluff zone
          6. In low-entropy mode: fully rational (no bluffing at all)

        Многофакторный процесс решения:
          1. Расчёт эквити методом Монте-Карло
          2. Анализ опасности борда (флэш/стрит-дро)
          3. Корректировка порога эквити по этапу + опасности борда
          4. Рациональное действие: эквити ≥ порог → продолжить
          5. Умный блеф только при высокой энтропии И пограничном эквити
          6. При низкой энтропии: полностью рациональный режим (без блефа)
        """
        # 1. Equity / Эквити
        equity = calculate_equity(self.hole_cards, community_cards)

        # 2. Board danger / Опасность борда
        danger = _board_danger(community_cards)

        # 3. Adjusted threshold / Скорректированный порог
        base_threshold = STAGE_EQUITY_THRESHOLD.get(stage, 0.50)
        adj_threshold  = min(base_threshold + danger * 0.3, 0.75)
        # danger shifts threshold up by up to +0.15 (danger max = 0.5 × 0.3)
        # опасность повышает порог до +0.15 (макс. опасность = 0.5 × 0.3)

        # 4. Rational action / Рациональное действие
        rational_action = "continue" if equity >= adj_threshold else "fold"

        # 5. Bluff logic / Логика блефа
        bluff_prob  = min(entropy / MAX_CAT_ENTROPY, 1.0)
        in_bluff_zone = BLUFF_EQUITY_MIN <= equity <= BLUFF_EQUITY_MAX
        # Smart bluff: only in semi-bluff zone AND entropy high enough
        # Умный блеф: только в зоне полублефа И при достаточно высокой энтропии
        can_bluff     = in_bluff_zone and entropy >= LOW_ENTROPY_CUTOFF
        is_bluffing   = can_bluff and (random.random() < bluff_prob)

        # 6. Low-entropy mode: override all randomness
        # Режим низкой энтропии: отключаем любую случайность
        if entropy < LOW_ENTROPY_CUTOFF:
            is_bluffing = False

        if is_bluffing:
            action = "fold" if rational_action == "continue" else "continue"
        else:
            action = rational_action

        # Hand info for display / Информация о руке для отображения
        score_idx, _ = best_hand_score(self.hole_cards, community_cards)
        hand_name     = hand_rank_name((score_idx, ()))

        reasoning = {
            "stage":            stage,
            "hand_name":        hand_name,
            "score_index":      score_idx,
            "equity":           equity,
            "board_danger":     danger,
            "base_threshold":   base_threshold,
            "adj_threshold":    adj_threshold,
            "rational_action":  rational_action,
            "entropy":          entropy,
            "bluff_probability": bluff_prob,
            "in_bluff_zone":    in_bluff_zone,
            "can_bluff":        can_bluff,
            "is_bluffing":      is_bluffing,
            "action":           action,
            "possible_hands":   possible_hand_count,
        }

        return action, reasoning
