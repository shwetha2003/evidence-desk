"""Index plain-text passages and rank them with two sparse retrieval methods."""

from collections import Counter
from dataclasses import dataclass
from math import log, sqrt
from pathlib import Path
import re

STOP_WORDS = set("""a an and are as at be by can could do does for from has have how i in
is it me of on or our should that the their this to was what when where which who will
with would you your we need please tell about much many long""".split())


def terms(text):
    return [word for word in re.findall(r"[^\W_]+", text.casefold()) if word not in STOP_WORDS]


def trigrams(words):
    for word in words:
        padded = f"^{word}$"
        yield from (padded[i:i + 3] for i in range(len(padded) - 2))


@dataclass(frozen=True)
class Passage:
    id: str
    file: str
    title: str
    first_line: int
    last_line: int
    text: str


def load_passages(folder: Path):
    """Split each Markdown file on empty lines and preserve source coordinates."""
    for path in sorted(folder.glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        title = lines[0][2:] if lines and lines[0].startswith("# ") else path.stem
        start = 1 if lines and lines[0].startswith("# ") else 0
        text = []
        for index in range(start, len(lines) + 1):
            if index < len(lines) and lines[index].strip():
                text.append(lines[index].strip())
            elif text:
                first = index - len(text) + 1
                yield Passage(f"{path.stem}:{first}", path.name, title, first, index, " ".join(text))
                text.clear()


class Index:
    def __init__(self, passages):
        self.passages = tuple(passages)
        self.words = [Counter(terms(p.text)) for p in self.passages]
        self.lengths = [sum(counts.values()) for counts in self.words]
        self.average = sum(self.lengths) / max(1, len(self.lengths))
        self.word_df = Counter(word for counts in self.words for word in counts)
        grams = [Counter(trigrams(counts.elements())) for counts in self.words]
        self.gram_df = Counter(gram for counts in grams for gram in counts)
        self.vectors = [self.vector(counts) for counts in grams]

    def vector(self, counts):
        weights = {
            gram: (1 + log(count)) * (1 + log((1 + len(self.passages)) / (1 + self.gram_df[gram])))
            for gram, count in counts.items()
        }
        norm = sqrt(sum(weight ** 2 for weight in weights.values())) or 1
        return {gram: weight / norm for gram, weight in weights.items()}

    def bm25(self, words, index):
        counts = self.words[index]
        normalization = 1.2 * (0.25 + 0.75 * self.lengths[index] / (self.average or 1))
        score = 0.0
        for word in sorted(words & counts.keys()):
            frequency = self.word_df[word]
            idf = log(1 + (len(self.passages) - frequency + 0.5) / (frequency + 0.5))
            score += idf * counts[word] * 2.2 / (counts[word] + normalization)
        return score

    def search(self, question, strategy="hybrid", limit=3):
        words = set(terms(question))
        lexical = [(i, self.bm25(words, i)) for i in range(len(self.passages))]
        rankings = [[i for i, score in sorted(lexical, key=lambda hit: (-hit[1], hit[0])) if score > 0]]
        if strategy == "hybrid":
            query = self.vector(Counter(trigrams(sorted(words))))
            fuzzy = [(i, sum(weight * vector.get(gram, 0) for gram, weight in query.items()))
                     for i, vector in enumerate(self.vectors)]
            rankings.append([i for i, score in sorted(fuzzy, key=lambda hit: (-hit[1], hit[0])) if score >= 0.22])
        fused = Counter()
        for ranked in rankings:
            for rank, index in enumerate(ranked, 1):
                fused[index] += 1 / (20 + rank)
        return [self.passages[i] for i in sorted(fused, key=lambda i: (-fused[i], i))[:limit]]
