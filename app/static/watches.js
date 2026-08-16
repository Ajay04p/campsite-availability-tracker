const lookupForm = document.getElementById("lookup-form");
const watchList = document.getElementById("watch-list");

lookupForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = document.getElementById("lookup-email").value.trim();
  await loadWatches(email);
});

async function loadWatches(email) {
  watchList.innerHTML = "Loading...";
  const res = await fetch(`/api/watches?email=${encodeURIComponent(email)}`);
  const watches = await res.json();

  if (!watches.length) {
    watchList.innerHTML = "<p class='muted'>No watches found for this email.</p>";
    return;
  }

  watchList.innerHTML = "";
  for (const w of watches) {
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
      <h3>${w.facility_name}</h3>
      <p class="muted">${w.start_date} to ${w.end_date}</p>
      <span class="badge ${w.status}">${w.status}</span>
      ${w.status === "active" ? `<button class="secondary" data-id="${w.id}">Cancel</button>` : ""}
    `;
    watchList.appendChild(card);

    const cancelBtn = card.querySelector("button[data-id]");
    if (cancelBtn) {
      cancelBtn.addEventListener("click", async () => {
        await fetch(`/api/watches/${w.id}`, { method: "DELETE" });
        await loadWatches(email);
      });
    }
  }
}
