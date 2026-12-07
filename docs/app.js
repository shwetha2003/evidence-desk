import { answer } from "./search.js";

const form = document.querySelector("#ask");
const question = document.querySelector("#question");
const strategy = document.querySelector("#strategy");
const submit = document.querySelector("#submit");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const evidence = document.querySelector("#evidence");
const passages = document.querySelector("#passages");

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function render(result) {
  evidence.replaceChildren();
  passages.replaceChildren();
  const byId = new Map(result.passages.map(passage => [passage.id, passage]));

  if (result.abstained) evidence.append(element("p", result.message));
  for (const item of result.evidence) {
    const quote = element("blockquote", item.quote);
    const source = byId.get(item.source);
    const link = element("a", `${source.file} · lines ${source.first_line}–${source.last_line}`);
    link.href = "#source-" + encodeURIComponent(source.id);
    link.addEventListener("click", event => {
      event.preventDefault();
      const target = document.getElementById("source-" + encodeURIComponent(source.id));
      target.open = true;
      target.scrollIntoView({ block: "nearest" });
      target.querySelector("summary").focus({ preventScroll: true });
    });
    quote.append(link);
    evidence.append(quote);
  }

  if (!result.passages.length) passages.append(element("p", "No matching passages."));
  result.passages.forEach((source, index) => {
    const details = document.createElement("details");
    details.id = "source-" + encodeURIComponent(source.id);
    details.open = index === 0;
    details.append(
      element("summary", source.title),
      element("small", `${source.file} · lines ${source.first_line}–${source.last_line}`),
      element("p", source.text),
    );
    passages.append(details);
  });
  results.hidden = false;
}

form.addEventListener("submit", event => {
  event.preventDefault();
  if (!question.value.trim()) {
    status.textContent = "Enter a question to search the playbook.";
    question.focus();
    return;
  }
  render(answer(question.value.trim(), strategy.value));
  status.textContent = "Search ran in your browser.";
});

document.querySelectorAll(".examples button").forEach(button => {
  button.addEventListener("click", () => {
    question.value = button.textContent;
    form.requestSubmit();
  });
});
