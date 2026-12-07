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

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled) return;
  if (!question.value.trim()) {
    status.textContent = "Enter a question to search the playbook.";
    question.focus();
    return;
  }
  submit.disabled = true;
  results.hidden = true;
  status.textContent = "Looking through the playbook…";
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question.value, strategy: strategy.value }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The request failed.");
    render(result);
    status.textContent = result.notice || (result.mode === "ollama"
      ? "Local model selected the evidence." : "Extractive mode selected the evidence.");
  } catch (error) {
    status.textContent = error.message;
  } finally {
    submit.disabled = false;
  }
});

document.querySelectorAll(".examples button").forEach(button => {
  button.addEventListener("click", () => {
    question.value = button.textContent;
    form.requestSubmit();
  });
});

fetch("/api/health")
  .then(response => response.json())
  .then(config => {
    document.querySelector("#mode").textContent = config.model
      ? "Local model · " + config.model : "Offline demo";
  })
  .catch(() => {});
