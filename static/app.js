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

// Shows how the deposit is shared while the admin types the owner's part.
for (const line of document.querySelectorAll(".shares")) {
  const field = document.querySelector(`[name="${line.dataset.for}"]`);
  const [owner, borrower] = line.querySelectorAll("b");
  const show = () => {
    const amount = Number(field.value);
    const isRight = /^\d+$/.test(field.value.trim()) && amount <= Number(line.dataset.deposit);
    owner.textContent = isRight ? `${amount}₪` : "?";
    borrower.textContent = isRight ? `${line.dataset.deposit - amount}₪` : "?";
  };
  field.addEventListener("input", show);
  show();
}

// Keeps what the user typed in the other forms when one form is sent, or when the page changes.
// The key has the start time of the website, so an old text does not come back after a restart.
const draftKey = `draft-${document.body.dataset.started}-${document.querySelector('[name="user"]').value}`;
const textFields = [...document.querySelectorAll("textarea")];
let sentForm = null;

const draft = JSON.parse(sessionStorage.getItem(draftKey) || "{}");
for (const field of textFields) {
  if (field.value === "" && draft[field.name]) field.value = draft[field.name];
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
  sessionStorage.setItem(draftKey, JSON.stringify(Object.fromEntries(unsent.map((field) => [field.name, field.value]))));
});
