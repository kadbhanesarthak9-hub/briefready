const SAMPLE = "Need a modern website for my bakery quickly. It should have a menu and a contact form. No online payments.";

// Sample data only. Later this will come from the server.
const POINTS = [
  { label: "Confirmed", category: "features", text: "Menu and contact form", quote: "a menu and a contact form", question: "" },
  { label: "Confirmed", category: "features", text: "No online payments", quote: "No online payments", question: "" },
  { label: "Unclear", category: "design", text: "Style: what does modern mean?", quote: "modern", question: "" },
  { label: "Unclear", category: "deadline", text: "Deadline: how soon?", quote: "quickly", question: "" },
  { label: "Missing", category: "content", text: "Who provides the content?", quote: "", question: "" },
  { label: "Missing", category: "acceptance criteria", text: "When is the project done?", quote: "", question: "" }
];

const $ = id => document.getElementById(id);

function loadSample() {
  $("input").value = SAMPLE;
  $("status").textContent = "Sample";
  renderReview(SAMPLE, POINTS);
}

function highlightQuote(text, quote) {
  const start = text.indexOf(quote);
  if (start === -1) return;
  const mark = document.createElement("mark");
  mark.textContent = quote;
  $("original").replaceChildren(text.slice(0, start), mark, text.slice(start + quote.length));
}

function renderReview(text, points) {
  $("original").textContent = text;
  ["Confirmed", "Unclear", "Missing"].forEach(label => $(label).replaceChildren());
  points.forEach(point => {
    const container = $(point.label);
    if (!container) return;
    const item = document.createElement(point.quote ? "button" : "p");
    item.textContent = point.question ? `${point.text} — ${point.question}` : point.text;
    if (point.quote) item.onclick = () => highlightQuote(text, point.quote);
    container.append(item);
  });
  $("result").hidden = false;
}

async function analyseRequest() {
  const text = $("input").value.trim();
  $("result").hidden = true;
  if (!text) {
    $("status").textContent = "Please paste a request first.";
    return;
  }

  $("analyse").disabled = true;
  $("status").textContent = "Analysing...";
  try {
    const response = await fetch("/analyse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !Array.isArray(data.points)) {
      throw new Error(data.error || "Analysis failed. Please try again.");
    }
    $("status").textContent = "";
    renderReview(text, data.points);
  } catch (err) {
    $("status").textContent = err.message || "Could not connect to the server. Please try again.";
  } finally {
    $("analyse").disabled = false;
  }
}

$("sample").onclick = loadSample;
$("analyse").onclick = analyseRequest;
