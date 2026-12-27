const input = document.getElementById("search");
const rows = [...document.querySelectorAll("tbody tr")];
const control = document.getElementById("search-control");
const status = document.getElementById("filter-status");
control.hidden = false;
input.addEventListener("input", () => {
  const query = input.value.trim().toLocaleLowerCase();
  let count = 0;
  for (const row of rows) {
    row.hidden = !row.textContent.toLocaleLowerCase().includes(query);
    if (!row.hidden) count++;
  }
  status.hidden = !query;
  status.textContent = count + " matching rows";
});
