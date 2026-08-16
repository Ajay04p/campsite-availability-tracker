const form = document.getElementById("search-form");
const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");

const today = new Date().toISOString().slice(0, 10);
document.getElementById("start_date").min = today;
document.getElementById("end_date").min = today;

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const place = document.getElementById("place").value.trim();
  const startDate = document.getElementById("start_date").value;
  const endDate = document.getElementById("end_date").value;

  statusEl.textContent = "Searching...";
  resultsEl.innerHTML = "";

  const params = new URLSearchParams({ place, start_date: startDate, end_date: endDate });
  try {
    const res = await fetch(`/api/search?${params}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Search failed (${res.status})`);
    }
    const data = await res.json();
    renderResults(data, startDate, endDate);
  } catch (err) {
    statusEl.textContent = err.message;
  }
});

function renderResults(data, startDate, endDate) {
  if (!data.campgrounds.length) {
    statusEl.textContent = `No campgrounds found near "${data.place}".`;
    return;
  }
  statusEl.textContent = `${data.campgrounds.length} campground(s) found near "${data.place}".`;

  for (const cg of data.campgrounds) {
    const card = document.createElement("div");
    card.className = "card";

    const hasAvailability = cg.available_site_count > 0;
    const sitesHtml = cg.available_sites
      .map((s) => `<a class="site-pill" href="${s.booking_url}" target="_blank" rel="noopener">${s.site_name}</a>`)
      .join("");

    card.innerHTML = `
      <h3>${cg.facility_name}</h3>
      <p class="muted">${hasAvailability ? `${cg.available_site_count} site(s) available` : "Fully booked for these dates"}</p>
      <div class="site-list">${sitesHtml}</div>
      ${hasAvailability ? "" : watchFormHtml(cg)}
    `;
    resultsEl.appendChild(card);

    if (!hasAvailability) {
      const watchForm = card.querySelector(".watch-inline");
      watchForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const email = watchForm.querySelector("input[type=email]").value;
        const button = watchForm.querySelector("button");
        button.disabled = true;
        button.textContent = "Saving...";
        try {
          const res = await fetch("/api/watches", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              facility_id: cg.facility_id,
              facility_name: cg.facility_name,
              start_date: startDate,
              end_date: endDate,
              email,
            }),
          });
          if (!res.ok) throw new Error("Could not create watch");
          button.textContent = "Watching ✓";
        } catch {
          button.disabled = false;
          button.textContent = "Watch for cancellation";
        }
      });
    }
  }
}

function watchFormHtml(cg) {
  return `
    <form class="watch-inline">
      <input type="email" placeholder="your@email.com" required>
      <button type="submit">Watch for cancellation</button>
    </form>
  `;
}
