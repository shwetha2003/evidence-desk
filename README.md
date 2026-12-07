# Evidence Desk

Evidence Desk is a support playbook assistant that answers questions with verifiable quotes. It indexes a fictional e-commerce company's policies, retrieves relevant passages, and returns source excerpts with file names and line numbers. The interface exposes what the retriever found, even when the answer stage abstains.

## Live demo

[Open Evidence Desk on GitHub Pages](https://shwetha2003.github.io/evidence-desk/). The GitHub Pages version runs BM25, hybrid retrieval, and quote selection in the browser using the bundled demo policies. Use the Python version below for your own document folder or the optional local Ollama integration.

## Run the demo

Install Python 3.10 or newer. No packages, API key, or model download are needed for the default demo.

```bash
python server.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). On Windows, use `py` if `python` is unavailable. If the port is busy, run `python server.py --port 8080` and open port 8080 instead.

| Try asking | What to inspect |
| --- | --- |
| When do password reset links expire? | Open the citation to verify the 20-minute limit. |
| How long does expres shiping take? | Switch from Hybrid to BM25 and run the same query. |
| What is the price of a subscription? | Look at the retrieved billing passage and why it lacks evidence for the price. |

## How the pipeline works

1. **Ingest** — Split Markdown files at paragraph boundaries and keep the original file and line range. Run `python server.py --corpus path/to/docs` to index another folder of top-level Markdown files. Restart after changing files.
2. **Retrieve** — BM25 ranks exact token matches. Hybrid adds TF-IDF cosine similarity over character trigrams, then combines the rankings with reciprocal rank fusion. Trigrams can recover some misspellings and word forms. Semantic paraphrases with minimal shared wording remain difficult.
3. **Select** — The default answerer ranks individual sentences by exact and approximate term overlap. Optional local LLM mode asks a model to choose quotes from the retrieved passages, then verifies each source ID and exact text span. A verified quote can still be irrelevant or incomplete.
4. **Abstain** — If the selector finds insufficient evidence, the response includes an abstention and any candidate passages. A failed local model request falls back to the extractive selector and reports it in the interface.

## Optional local LLM

Install [Ollama](https://docs.ollama.com/), start it, and download a model your computer can run. For example:

```bash
ollama pull qwen2.5:3b
python server.py --model qwen2.5:3b
```

The app sends the question and retrieved passages to the local Ollama server on port 11434 using its [chat API](https://docs.ollama.com/api/chat). The local model integration is optional. Keep this demo on loopback. A shared deployment would need authentication, resource controls, and review of what documents users can access.

## Evaluate and test

```bash
python evaluate.py
python -m unittest discover -s tests -v
```

To evaluate a running local model, use `python evaluate.py --model qwen2.5:3b`. The output counts fallback answers, so a successful run can still include extractive results. Review the per-strategy misses before comparing model quality.

Default extractive results on the bundled dataset of 14 answerable and 4 unsupported questions:

| Strategy | Recall@3 | MRR@3 | Evidence match | Unsupported abstention |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 13/14 | 0.929 | 13/14 | 4/4 |
| Hybrid | 14/14 | 1.000 | 14/14 | 4/4 |

Recall@3 checks whether the expected passage appears in the first three results. MRR@3 rewards finding it higher in that list. Evidence match requires the expected source and phrase in a selected quote. Unsupported abstention counts unanswered questions among the four unsupported examples. This benchmark is a small, hand-authored regression set drawn from the demo corpus. Its scores describe the demo and do not estimate real-world accuracy.

## Practice the skills this project demonstrates

- Write ten new questions before changing retrieval. Include paraphrases, ambiguous wording, and questions that sound relevant but have no answer in the corpus. Keep these separate from the demo benchmark.
- Run the baseline, change one variable such as the character similarity threshold, and compare ranked passages and missed answers. Write down whether each error came from retrieval, evidence selection, or abstention.
- Run the same questions through a local model. Compare evidence match and abstention with the offline selector, then manually check whether the quotes answer the questions.

## Repository layout

| Path | Purpose |
| --- | --- |
| `retrieval.py` | Markdown parsing, citation coordinates, BM25 and hybrid retrieval |
| `answers.py` | Extractive answers, local LLM integration, and quote validation |
| `server.py` | Local HTTP server and JSON API |
| `corpus/` | Original fictional support policies |
| `benchmark.json` and `evaluate.py` | Labeled questions and comparison runner |
| `web/` | Responsive browser interface |
| `tests/` and `.github/workflows/` | Regression tests and GitHub Actions |

The API accepts `POST /api/ask` with JSON such as `{"question":"When do reset links expire?","strategy":"hybrid"}`. It returns evidence, retrieved passages, mode, and abstention status. `GET /api/health` reports the indexed passage count and model configuration.

## Publish the source on GitHub

Extract the ZIP, open the `evidence-desk` folder, and add its contents to a new GitHub repository. Include the hidden `.github` folder and `.gitignore`. GitHub Actions runs the test suite and prints the benchmark on push and pull requests. GitHub Pages serves the standalone browser demo from `docs/`.
