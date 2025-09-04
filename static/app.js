// Simple helper to send JSON
async function jsonFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const msg = await res.text();
    throw new Error(msg || res.statusText);
  }
  return res.json();
}

document.addEventListener("click", async (e) => {
  // Toggle done
  if (e.target.classList.contains("js-toggle")) {
    const tr = e.target.closest("tr");
    const id = tr.getAttribute("data-id");
    try {
      await jsonFetch(`/api/todos/${id}/toggle`, { method: "POST" });
      // reload for simplicity to refresh styles & stats
      location.reload();
    } catch (err) {
      alert("Failed to toggle task.");
    }
  }

  // Delete
  if (e.target.classList.contains("js-delete")) {
    e.preventDefault();
    const tr = e.target.closest("tr");
    const id = tr.getAttribute("data-id");
    if (!confirm("Delete this task?")) return;
    try {
      await jsonFetch(`/api/todos/${id}`, { method: "DELETE" });
      tr.remove();
    } catch (err) {
      alert("Failed to delete task.");
    }
  }
});

// Edit forms inside modals
document.addEventListener("submit", async (e) => {
  if (e.target.classList.contains("js-edit-form")) {
    e.preventDefault();
    const form = e.target;
    const modal = form.closest(".modal");
    const tr = modal.closest("td").closest("tr");
    const id = tr.getAttribute("data-id");

    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());

    try {
      await jsonFetch(`/api/todos/${id}`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      location.reload();
    } catch (err) {
      alert("Failed to save changes.");
    }
  }
});
