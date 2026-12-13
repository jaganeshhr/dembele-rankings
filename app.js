const DATA_URL = "./data/players.json";
const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
const body = document.querySelector("#rankings-body");
const searchInput = document.querySelector("#search");
const sortSelect = document.querySelector("#sort");
let players = [];

function initials(name) {
  return (name || "?").trim().split(/\s+/).slice(0, 2).map(part => part[0] || "").join("").toUpperCase();
}
function formatValue(value) {
  return Number.isFinite(value) ? money.format(value) : "—";
}
function render() {
  const query = searchInput.value.trim().toLocaleLowerCase();
  const sort = sortSelect.value;
  const filtered = players.filter(player =>
    [player.name, player.club, ...(player.nationalities || [])].join(" ").toLocaleLowerCase().includes(query)
  );
  filtered.sort((a, b) => {
    if (sort === "name") return a.name.localeCompare(b.name);
    if (sort === "age") return (a.age ?? 999) - (b.age ?? 999);
    return (b.marketValue ?? -1) - (a.marketValue ?? -1);
  });

  body.innerHTML = "";
  if (!filtered.length) {
    body.innerHTML = '<tr><td colspan="6" class="state-cell">No players match that search.</td></tr>';
  } else {
    filtered.forEach((player, index) => {
      const row = document.createElement("tr");
      const link = document.createElement("a");
      link.className = "player-link";
      link.href = player.profileUrl || "#";
      link.target = "_blank";
      link.rel = "noreferrer";
      const name = document.createElement("div");
      name.className = "player-name";
      name.textContent = player.name;
      const nationality = document.createElement("div");
      nationality.className = "player-nationality";
      nationality.textContent = (player.nationalities || []).join(" · ");
      const avatar = document.createElement("span");
      avatar.className = "player-avatar";
      avatar.textContent = initials(player.name);
      const info = document.createElement("div");
      info.append(name, nationality);
      link.append(info);
      const playerCell = document.createElement("div");
      playerCell.className = "player-cell";
      playerCell.append(avatar, link);
      const values = [
        { text: String(index + 1), className: "rank-number" },
        { node: playerCell },
        { text: player.club || "—", className: "club-name" },
        { text: player.position || "—", className: "position-pill" },
        { text: player.age == null ? "—" : String(player.age), className: "age-cell" },
        { text: formatValue(player.marketValue), className: "market-value" }
      ];
      values.forEach((item, cellIndex) => {
        const cell = document.createElement("td");
        if (item.node) cell.append(item.node);
        else {
          if (item.className) {
            const span = document.createElement("span");
            span.className = item.className;
            span.textContent = item.text;
            cell.append(span);
          } else cell.textContent = item.text;
        }
        if (cellIndex === 5) cell.classList.add("value-col");
        row.append(cell);
      });
      body.append(row);
    });
  }
  document.querySelector("#result-count").textContent = `${filtered.length} PLAYER${filtered.length === 1 ? "" : "S"} SHOWN`;
}
async function load() {
  try {
    const response = await fetch(DATA_URL, { cache: "no-store" });
    if (!response.ok) throw new Error(`Data request failed: ${response.status}`);
    const data = await response.json();
    players = Array.isArray(data.players) ? data.players : [];
    players.sort((a, b) => (b.marketValue ?? -1) - (a.marketValue ?? -1));
    document.querySelector("#player-count").textContent = String(players.length).padStart(2, "0");
    document.querySelector("#last-updated").textContent = data.updatedAt
      ? new Date(data.updatedAt).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" })
      : "NOT AVAILABLE";
    render();
    if (data.error) document.querySelector("#error-state").hidden = false;
  } catch (error) {
    console.error(error);
    body.innerHTML = '<tr><td colspan="6" class="state-cell">Rankings are not available yet.</td></tr>';
    document.querySelector("#error-state").hidden = false;
    document.querySelector("#result-count").textContent = "DATA UNAVAILABLE";
  }
}
searchInput.addEventListener("input", render);
sortSelect.addEventListener("change", render);
load();
