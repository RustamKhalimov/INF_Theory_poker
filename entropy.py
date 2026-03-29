"""
entropy.py — Uncertainty model for the AI's possible hands.

Core idea:
  - The AI's hole cards are hidden from the player.
  - From the player's perspective, any 2-card combination
    from the remaining UNSEEN cards is equally likely.
    "Unseen" = full deck minus player's hole cards minus community cards.
  - We group those combinations by hand-strength category
    to build a probability distribution P(X = hand_rank).
  - Shannon entropy H(X) measures how uncertain the player
    (or us, the analyst) is about what the AI actually holds.

As community cards are revealed, two things happen:
  1. Fewer unseen cards → fewer possible AI hands
  2. Score categories differentiate more → distribution sharpens
  → H(X) drops over time (information is gained).
"""

import math
from itertools import combinations
from collections import Counter

from hand_eval import best_hand_score
from deck import RANKS, SUITS


def _full_deck_cards():
    """Return all 52 Card objects."""
    from deck import Card
    return [Card(r, s) for s in SUITS for r in RANKS]


def unseen_cards(known_cards: list) -> list:
    """
    Return all cards NOT in known_cards.
    known_cards = player's hole + community cards (cards visible to player).
    The AI's hole cards are unknown to the player, so they are part of 'unseen'.
    """
    known_set = set((c.rank, c.suit) for c in known_cards)
    return [c for c in _full_deck_cards()
            if (c.rank, c.suit) not in known_set]


def compute_possible_hands(known_cards: list) -> list:
    """
    Enumerate all possible 2-card AI hands from unseen cards.

    known_cards: cards the player can see (their own hole + community)

    Returns list of (card1, card2) tuples — each a possible AI hand.
    As more community cards are revealed, this list shrinks.

    Pre-flop:  C(52-2, 2) = C(50,2) = 1225 possible hands
    After flop: C(50-3, 2) = C(47,2) = 1081 possible hands
    After turn: C(47-1, 2) = C(46,2) = 1035 possible hands
    After river: C(46-1, 2) = C(45,2) = 990 possible hands
    """
    pool = unseen_cards(known_cards)
    return list(combinations(pool, 2))


def build_distribution(possible_hands: list, community_cards: list) -> dict:
    """
    Map each hand-strength category to its probability.

    Steps:
      1. Score each possible hand against current community cards.
      2. Count occurrences of each score category (0–8).
      3. Normalise counts → probabilities.

    Returns {score_index: probability}
    """
    total = len(possible_hands)
    if total == 0:
        return {}

    category_counts = Counter()
    for hand in possible_hands:
        score, _ = best_hand_score(list(hand), community_cards)
        category_counts[score] += 1

    distribution = {cat: count / total
                    for cat, count in category_counts.items()}
    return distribution


def shannon_entropy(distribution: dict) -> float:
    """
    H(X) = -sum p(x) * log2(p(x))

    Zero-probability events contribute 0 (convention: 0*log2(0)=0).
    """
    h = 0.0
    for p in distribution.values():
        if p > 0:
            h -= p * math.log2(p)
    return h


def raw_combination_entropy(n_combinations: int) -> float:
    """
    If all individual hand combinations are equally likely:
    H = log2(n_combinations)  — maximum possible entropy.

    This decreases monotonically as more community cards are revealed,
    clearly demonstrating information gain over time.

    Pre-flop max: log2(1225) ≈ 10.26 bits
    River   max: log2(990)  ≈  9.95 bits
    """
    if n_combinations <= 1:
        return 0.0
    return math.log2(n_combinations)


def entropy_from_hands(possible_hands: list, community_cards: list) -> tuple:
    """
    Returns (distribution, categorical_entropy, raw_entropy).

    categorical_entropy: H over hand-strength categories (0-8).
      Shows how certain we are about *what kind* of hand the AI holds.
      Starts low (all "high card" pre-flop), rises mid-game as categories
      diversify, then may drop at river as best hands crystallize.

    raw_entropy: H = log2(count), assuming each specific combo equally likely.
      Monotonically decreases pre-flop → river, showing information gain.
    """
    dist = build_distribution(possible_hands, community_cards)
    cat_h = shannon_entropy(dist)
    raw_h = raw_combination_entropy(len(possible_hands))
    return dist, cat_h, raw_h
