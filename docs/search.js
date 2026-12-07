import { passages, stopWords } from "./corpus.js";

function terms(text) {
  return (text.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []).filter(word => !stopWords.has(word));
}

function grams(word) {
  const chars = [...`^${word}$`];
  return chars.slice(0, -2).map((_, index) => chars.slice(index, index + 3).join(""));
}

function count(items) {
  const totals = new Map();
  for (const item of items) totals.set(item, (totals.get(item) ?? 0) + 1);
  return totals;
}

const tokens = passages.map(passage => terms(passage.text));
const wordCounts = tokens.map(count);
const wordFrequency = count(wordCounts.flatMap(row => [...row.keys()]));
const averageLength = tokens.reduce((sum, row) => sum + row.length, 0) / tokens.length;
const gramCounts = tokens.map(row => count(row.flatMap(grams)));
const gramFrequency = count(gramCounts.flatMap(row => [...row.keys()]));

function vector(counts) {
  const entries = [...counts].map(([gram, frequency]) => {
    const idf = 1 + Math.log((1 + passages.length) / (1 + (gramFrequency.get(gram) ?? 0)));
    return [gram, (1 + Math.log(frequency)) * idf];
  });
  const norm = Math.sqrt(entries.reduce((sum, [, weight]) => sum + weight ** 2, 0)) || 1;
  return new Map(entries.map(([gram, weight]) => [gram, weight / norm]));
}

const documentVectors = gramCounts.map(vector);

function bm25(query, index) {
  const normalization = 1.2 * (0.25 + 0.75 * tokens[index].length / averageLength);
  return query.reduce((score, word) => {
    const count = wordCounts[index].get(word);
    if (!count) return score;
    const frequency = wordFrequency.get(word);
    const idf = Math.log(1 + (passages.length - frequency + 0.5) / (frequency + 0.5));
    return score + idf * count * 2.2 / (count + normalization);
  }, 0);
}

function rank(scores, minimum) {
  return scores.map((score, index) => ({ score, index }))
    .filter(item => item.score >= minimum && item.score > 0)
    .sort((a, b) => b.score - a.score || a.index - b.index);
}

function retrieve(query, strategy) {
  const rankings = [rank(passages.map((_, index) => bm25(query, index)), 0)];
  if (strategy === "hybrid") {
    const queryVector = [...vector(count(query.flatMap(grams)))];
    rankings.push(rank(documentVectors.map(doc =>
      queryVector.reduce((sum, [gram, weight]) => sum + weight * (doc.get(gram) ?? 0), 0)
    ), 0.22));
  }
  const fused = new Map();
  for (const ranking of rankings) {
    ranking.forEach(({ index }, rank) => fused.set(index, (fused.get(index) ?? 0) + 1 / (21 + rank)));
  }
  return [...fused].sort((a, b) => b[1] - a[1] || a[0] - b[0])
    .slice(0, 3).map(([index]) => passages[index]);
}

function similarity(first, second) {
  if (first === second) return 1;
  if (Math.min(first.length, second.length) < 4) return 0;
  const a = new Set(grams(first));
  const b = new Set(grams(second));
  const shared = [...a].filter(gram => b.has(gram)).length;
  const score = 2 * shared / (a.size + b.size);
  return score >= 0.55 ? score : 0;
}

export function answer(question, strategy) {
  const query = [...new Set(terms(question))].sort();
  const hits = retrieve(query, strategy);
  const candidates = [];
  for (const passage of hits) {
    for (const quote of passage.text.split(/(?<=[.!?])\s+/)) {
      const words = [...new Set(terms(quote))];
      const matches = query.map(term => words.reduce((best, word) => Math.max(best, similarity(term, word)), 0));
      const score = matches.reduce((sum, value) => sum + value, 0);
      if (score > 0 && matches.filter(value => value > 0).length >= Math.min(2, query.length)) {
        candidates.push({ source: passage.id, quote, score });
      }
    }
  }
  const evidence = candidates.sort((a, b) => b.score - a.score).slice(0, 2)
    .map(({ source, quote }) => ({ source, quote }));
  return { evidence, passages: hits, abstained: !evidence.length,
    message: "I couldn't find enough evidence in the playbook to answer that." };
}
