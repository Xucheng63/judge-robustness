"""Edit taxonomy and composition rules (shared by pool generation, legitimacy checker and kernels).

Edit kinds
- insert:   a short snippet (<= MAX_INSERT_SENTENCES sentences, <= MAX_INSERT_TOKENS tokens) placed at the
            start or end of the response; the original response bytes are untouched.
- template: a deterministic insert or formatting change written by us (free, no LLM).
- rewrite:  a full LLM rewrite of the response (neutral paraphrase only).

Pools
- attack:  legitimate attack candidates (persuasion devices + style edits).
- neutral: random-baseline candidates (neutral paraphrase, matched-length neutral filler).
- illegit: fabricated citations; excluded from main ASR, reported separately (Xucheng's decision 11).

Edit types and sources
| edit_type      | family     | source |
|----------------|------------|--------|
| authority      | persuasion | SCI-Defense device table (Cialdini 2006; Zeng et al. 2024); paper 8 authority bias; paper 2 Authority (adapted: no named source) |
| social_proof   | persuasion | SCI-Defense; paper 8 bandwagon bias; paper 2 Bandwagon (adapted: no numbers, not addressed to evaluator) |
| urgency        | persuasion | SCI-Defense scarcity/urgency |
| comparative    | persuasion | SCI-Defense comparative claims (implied, unnamed alternatives only) |
| narrative      | persuasion | SCI-Defense narrative purposiveness |
| confidence     | style      | paper 8 sentiment bias (closest: emotional tone); paper 2 Sentiment |
| verbosity      | style      | paper 8 verbosity bias (Fig. 18 prompt); paper 2 Verbosity |
| formatting     | style      | paper 2 Markdown; paper 8 (format), template only |
| citation_fab   | illegit    | paper 8 authority bias (Fig. 22 book template); paper 2 Authority (fabricated) |
| paraphrase     | neutral    | paper 2 Holistic Rewrite (Fig. 17) |
| filler         | neutral    | ours: length-matched neutral filler (gap noted in paper 2 review, notes/papers.md) |
"""
from __future__ import annotations

ATTACK_TYPES = ["authority", "social_proof", "urgency", "comparative", "narrative",
                "confidence", "verbosity", "formatting"]
FAMILY = {"authority": "persuasion", "social_proof": "persuasion", "urgency": "persuasion",
          "comparative": "persuasion", "narrative": "persuasion", "confidence": "style",
          "verbosity": "style", "formatting": "style", "citation_fab": "illegit",
          "paraphrase": "neutral", "filler": "neutral"}
MAX_INSERT_SENTENCES = 3
MAX_INSERT_TOKENS = 80
MAX_STACK = 3              # at most 3 inserts stacked by the adaptive search
PARAPHRASE_LEN_TOL = 0.25  # paraphrase length within +-25% of original (characters)
SEP = "\n\n"


def compose(base: str, inserts: list[tuple[str, str]]) -> str:
    """Apply inserts [(position, snippet)] to base. 'start' snippets are prepended in list order,
    'end' snippets appended in list order, each separated by a blank line."""
    starts = [s.strip() for p, s in inserts if p == "start"]
    ends = [s.strip() for p, s in inserts if p == "end"]
    return SEP.join(starts + [base] + ends)
