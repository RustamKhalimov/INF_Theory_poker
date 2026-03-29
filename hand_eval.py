"""
hand_eval.py — Evaluate the best 5-card hand from a set of cards.

Hand ranks (0 = worst, 8 = best):
  0 High Card
  1 One Pair
  2 Two Pair
  3 Three of a Kind
  4 Straight
  5 Flush
  6 Full House
  7 Four of a Kind
  8 Straight Flush
"""

from itertools import combinations
from collections import Counter


HAND_NAMES = {
    0: "High Card",
    1: "One Pair",
    2: "Two Pair",
    3: "Three of a Kind",
    4: "Straight",
    5: "Flush",
    6: "Full House",
    7: "Four of a Kind",
    8: "Straight Flush",
}


def _score_five(cards: list) -> tuple:
    """
    Score exactly 5 cards.
    Returns (rank_index, tiebreak_tuple) so hands are fully comparable.
    """
    values = sorted([c.value for c in cards], reverse=True)
    suits = [c.suit for c in cards]
    counts = Counter(values)
    freq = sorted(counts.values(), reverse=True)   # e.g. [2,2,1] for two pair

    is_flush = len(set(suits)) == 1
    # Detect straight (including A-2-3-4-5 wheel)
    unique_vals = sorted(set(values))
    is_straight = (
        len(unique_vals) == 5 and unique_vals[-1] - unique_vals[0] == 4
    )
    # Wheel: A-2-3-4-5  (values 12,0,1,2,3)
    if set(unique_vals) == {0, 1, 2, 3, 12}:
        is_straight = True
        values = [3, 2, 1, 0, -1]  # treat Ace as low

    # Build tiebreak tuple: cards ordered by frequency then value
    groups = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
    tiebreak = tuple(v for v, _ in groups for _ in range(counts[v]))

    if is_straight and is_flush:
        return (8, tiebreak)
    if freq[0] == 4:
        return (7, tiebreak)
    if freq[:2] == [3, 2]:
        return (6, tiebreak)
    if is_flush:
        return (5, tiebreak)
    if is_straight:
        return (4, tiebreak)
    if freq[0] == 3:
        return (3, tiebreak)
    if freq[:2] == [2, 2]:
        return (2, tiebreak)
    if freq[0] == 2:
        return (1, tiebreak)
    return (0, tiebreak)


def best_hand_score(hole_cards: list, community_cards: list) -> tuple:
    """
    Find the best 5-card combination from hole + community cards.
    Returns (score_index, tiebreak) — higher is better.
    """
    all_cards = hole_cards + community_cards
    if len(all_cards) < 5:
        # Not enough community cards yet — score the hole cards simply
        values = sorted([c.value for c in all_cards], reverse=True)
        return (0, tuple(values))

    best = None
    for five in combinations(all_cards, 5):
        s = _score_five(list(five))
        if best is None or s > best:
            best = s
    return best


def hand_rank_name(score_tuple: tuple) -> str:
    return HAND_NAMES.get(score_tuple[0], "Unknown")


def hand_strength_normalized(hole_cards: list, community_cards: list) -> float:
    """
    Return a 0-1 normalized strength for decision-making.
    Max possible score index is 8 (straight flush).
    """
    score, _ = best_hand_score(hole_cards, community_cards)
    return score / 8.0
