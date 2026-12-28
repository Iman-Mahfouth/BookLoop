// Shows an empty field early, next to the field. The final check is always in rules/.
for (const form of document.querySelectorAll("form")) {
  form.addEventListener("submit", (event) => {
    for (const field of form.querySelectorAll("[data-empty]")) {
      const box = field.closest("label").querySelector(".error");
      const isEmpty = field.value.trim() === "";
      box.textContent = isEmpty ? field.dataset.empty : "";
      box.hidden = !isEmpty;
      if (isEmpty) {
        event.preventDefault();
        field.focus();
        return;
      }
    }
  });
}

// Shows how the deposit would be shared while the admin fills in the decision.
for (const line of document.querySelectorAll(".shares")) {
  const form = line.closest("form");
  const { kind, saved, deposit } = line.dataset;
  const [owner, borrower] = line.querySelectorAll("b");
  const amountNow = () => {
    const data = new FormData(form);
    const result = data.get("result");
    if (form.querySelector('[name="result"]') && !result) return null;
    let cameBack = data.get("returned") || line.dataset.return;
    if (kind === "Book not returned" && result === "accepted" && line.dataset.return !== "yes") cameBack = "no";
    if (cameBack === "no") return Number(deposit);
    if (cameBack !== "yes") return null;
    if (result !== "accepted" || kind === "Book not returned") return Number(saved);
    const amount = data.get("amount").trim();
    const total = Number(saved) + Number(amount);
    return /^\d+$/.test(amount) && total <= Number(deposit) ? total : null;
  };
  const show = () => {
    const amount = amountNow();
    owner.textContent = amount === null ? "?" : `${amount}₪`;
    borrower.textContent = amount === null ? "?" : `${deposit - amount}₪`;
  };
  form.addEventListener("input", show);
  show();
}

// Keeps what the user typed in the other forms when one form is sent, or when the page changes.
// The key has the start time of the website, so an old text does not come back after a restart.
const draftKey = `draft-${document.body.dataset.started}-${document.querySelector('[name="user"]').value}`;
const textFields = [...document.querySelectorAll("textarea")];
const nameOf = (field) => {
  const complaint = field.form.elements.complaint;
  const id = complaint?.type === "hidden" ? complaint.value : "";
  return `${field.form.getAttribute("action")} ${id} ${field.name}`;
};
let sentForm = null;

const draft = JSON.parse(sessionStorage.getItem(draftKey) || "{}");
for (const field of textFields) {
  if (field.value === "" && draft[nameOf(field)]) field.value = draft[nameOf(field)];
}

addEventListener("submit", (event) => {
  if (event.defaultPrevented) return;
  sentForm = event.target;
  if (event.submitter?.classList.contains("start-over")) {
    sessionStorage.clear();
    textFields.length = 0;
  }
});
addEventListener("pagehide", () => {
  const unsent = textFields.filter((field) => field.form !== sentForm && field.value.trim());
  sessionStorage.setItem(draftKey, JSON.stringify(Object.fromEntries(unsent.map((field) => [nameOf(field), field.value]))));
});
