const DATA_URL = "./data/players.json";
const money = new Intl.NumberFormat("en-US", {
  style: "currency", currency: "EUR", maximumFractionDigits: 0
});
const body = document.querySelector("#rankings-body");
const searchInput = document.querySelector("#search");
let players = [];

function formatValue(value) {
  return typeof value === "number" && Number.isFinite(value) ? money.format(value) : "—";
}

function render() {
  const query = searchInput.value.trim().toLocaleLowerCase();
  const filtered = players.filter(player =>
    [player.name, player.club, ...(player.nationalities || [])]
      .join(" ").toLocaleLowerCase().includes(query)
  );

  body.replaceChildren();
  if (!filtered.length) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.className = "message";
    cell.textContent = players.length ? "No players match your search." : "No player data is available yet.";
    row.append(cell);
    body.append(row);
  } else {
    filtered.forEach((player, index) => {
      const row = document.createElement("tr");

      const rank = document.createElement("td");
      rank.className = "rank";
      rank.textContent = String(index + 1);

      const playerCell = document.createElement("td");
      const link = document.createElement("a");
      link.className = "player-link";
      link.textContent = player.name || "Unknown player";
      link.href = player.profileUrl || "#";
      if (player.profileUrl) {
        link.target = "_blank";
        link.rel = "noreferrer";
      }
      playerCell.append(link);
      if (player.nationalities?.length) {
        const country = document.createElement("div");
        country.className = "player-nationality";
        country.textContent = player.nationalities.join(" · ");
        playerCell.append(country);
      }

      const club = document.createElement("td");
      club.className = "club";
      club.textContent = player.club || "—";

      const position = document.createElement("td");
      position.className = "position";
      position.textContent = player.position || "—";

      const age = document.createElement("td");
      age.className = "numeric age";
      age.textContent = player.age == null ? "—" : String(player.age);

      const value = document.createElement("td");
      value.className = "market-value";
      value.textContent = formatValue(player.marketValue);

      row.append(rank, playerCell, club, position, age, value);
      body.append(row);
    });
  }
  document.querySelector("#result-count").textContent =
    `${filtered.length} player${filtered.length === 1 ? "" : "s"}`;
}

async function load() {
  try {
    const response = await fetch(DATA_URL, { cache: "no-store" });
    if (!response.ok) throw new Error(`Data request failed: ${response.status}`);
    const data = await response.json();
    players = Array.isArray(data.players) ? data.players : [];
    players.sort((a, b) => (b.marketValue ?? -1) - (a.marketValue ?? -1));
    document.querySelector("#player-count").textContent = players.length;
    document.querySelector("#last-updated").textContent = data.updatedAt
      ? `Updated ${new Date(data.updatedAt).toLocaleDateString("en-US", {
          year: "numeric", month: "short", day: "numeric"
        })}`
      : "Not updated yet";
    render();
  } catch (error) {
    console.error(error);
    body.innerHTML = '<tr><td colspan="6" class="message">Could not load the rankings. Please try again later.</td></tr>';
    document.querySelector("#player-count").textContent = "—";
    document.querySelector("#last-updated").textContent = "Update unavailable";
    document.querySelector("#result-count").textContent = "Unavailable";
  }
}

searchInput.addEventListener("input", render);
load();
