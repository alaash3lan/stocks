const API_BASE = "/api";

document.addEventListener("DOMContentLoaded", () => {
  loadDashboard();
});

function showSection(sectionId) {
  document
    .querySelectorAll(".content-section")
    .forEach((el) => el.classList.add("hidden"));
  document.getElementById(sectionId).classList.remove("hidden");
  document
    .querySelectorAll("nav a")
    .forEach((el) => el.classList.remove("active"));

  // Highlight active nav
  if (sectionId === "dashboard")
    document.querySelector("nav a:nth-child(1)").classList.add("active");
  if (sectionId === "islamic") {
    document.querySelector("nav a:nth-child(2)").classList.add("active");
    loadIslamicList();
  }
}

async function loadDashboard() {
  try {
    const response = await fetch(`${API_BASE}/summary`);
    if (!response.ok) throw new Error("No data found");
    const data = await response.json();

    // Update Stats
    document.getElementById("countStrongBuy").textContent =
      data.summary.strong_buy_signals;
    document.getElementById("countBuy").textContent = data.summary.buy_signals;
    document.getElementById("countNeutral").textContent = data.summary.neutral;

    // Render Top Picks
    const grid = document.getElementById("topPicksGrid");
    grid.innerHTML = "";

    data.top_picks.forEach((stock) => {
      const card = document.createElement("div");
      card.className = "stock-card";
      card.onclick = () => loadStockDetail(stock.symbol);
      card.innerHTML = `
                <div class="card-header">
                    <div class="symbol">${stock.symbol}</div>
                    <div class="badge strong-buy">STRONG BUY</div>
                </div>
                <div class="price">${stock.price.toFixed(
                  2
                )} <small>EGP</small></div>
                <div class="pattern-info">
                    <span class="pattern-name"><i class="fa-solid fa-bolt"></i> ${
                      stock.pattern
                    }</span>
                    <div class="target-info">
                        <span>Target: ${stock.target}</span>
                        <span style="color: var(--accent-green)">+${
                          stock.potential_gain_pct
                        }%</span>
                    </div>
                </div>
            `;
      grid.appendChild(card);
    });
  } catch (error) {
    console.error(error);
    document.getElementById("topPicksGrid").innerHTML =
      '<p style="color: var(--text-secondary)">No scan data available. Run a scan first.</p>';
  }
}

async function loadIslamicList() {
  const tbody = document.querySelector("#islamicTable tbody");
  tbody.innerHTML = '<tr><td colspan="5">Loading...</td></tr>';

  try {
    const response = await fetch(`${API_BASE}/islamic`);
    const data = await response.json();

    tbody.innerHTML = "";
    data.compliant_stocks.forEach((stock) => {
      const row = `
                <tr>
                    <td>${stock.symbol}</td>
                    <td>${stock.name}</td>
                    <td>${stock.sector}</td>
                    <td><span class="badge buy">${
                      stock.debt_ratio
                        ? stock.debt_ratio.toFixed(1) + "%"
                        : "N/A"
                    }</span></td>
                    <td>${stock.market_cap_formatted}</td>
                </tr>
            `;
      tbody.innerHTML += row;
    });
  } catch (error) {
    tbody.innerHTML = '<tr><td colspan="5">Error loading list.</td></tr>';
  }
}

async function searchStock() {
  const symbol = document.getElementById("stockSearch").value;
  if (!symbol) return;
  loadStockDetail(symbol);
}

async function loadStockDetail(symbol) {
  showSection("stockDetail");
  const container = document.getElementById("stockContent");
  container.innerHTML =
    '<div class="loading-spinner"><i class="fa-solid fa-circle-notch fa-spin"></i> Analyzing...</div>';

  try {
    const response = await fetch(`${API_BASE}/stock/${symbol}`);
    const data = await response.json();

    if (data.error) throw new Error(data.error);

    const stock = data.stock;
    const rec = data.recommendation;
    const risk = data.risk_management;

    let patternsHtml = "";
    data.patterns_detected.forEach((p) => {
      patternsHtml += `
                <div class="pattern-info" style="background: rgba(255,255,255,0.05)">
                    <h3>${p.pattern_name} (${p.pattern_type})</h3>
                    <p>${p.quality_explanation}</p>
                    <div style="margin-top: 10px; display: flex; gap: 20px;">
                        <span>Target: <strong>${p.target_price}</strong></span>
                        <span>Stop: <strong>${p.stop_loss}</strong></span>
                    </div>
                </div>
            `;
    });

    container.innerHTML = `
            <div class="detail-header">
                <div>
                    <h1 style="font-size: 3rem; margin-bottom: 0.5rem">${
                      stock.symbol
                    }</h1>
                    <div class="price" style="font-size: 2rem">${
                      stock.current_price
                    } EGP</div>
                </div>
                <div style="text-align: right">
                    <div class="badge ${
                      rec.signal === "STRONG BUY" ? "strong-buy" : "buy"
                    }" style="font-size: 1.2rem">${rec.signal}</div>
                    <p style="margin-top: 0.5rem; color: var(--text-secondary)">${
                      rec.time_horizon
                    }</p>
                </div>
            </div>

            <div style="display: grid; grid-template-columns: 2fr 1fr; gap: 2rem;">
                <div>
                    <h2>Detected Patterns</h2>
                    ${patternsHtml || "<p>No classical patterns detected.</p>"}
                    
                    <div class="risk-card">
                        <h3 style="color: var(--accent-red); margin-bottom: 1rem"><i class="fa-solid fa-shield-halved"></i> Risk Management Plan</h3>
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem;">
                            <div>
                                <label style="color: var(--text-secondary)">Entry Price</label>
                                <div style="font-size: 1.2rem; font-weight: 600">${
                                  risk.entry_price || "-"
                                }</div>
                            </div>
                            <div>
                                <label style="color: var(--text-secondary)">Stop Loss</label>
                                <div style="font-size: 1.2rem; font-weight: 600; color: var(--accent-red)">${
                                  risk.stop_loss || "-"
                                }</div>
                            </div>
                        </div>
                        <div style="background: rgba(0,0,0,0.2); padding: 1rem; border-radius: 8px;">
                            <strong>Exit Strategy:</strong>
                            <ul style="margin-left: 1.5rem; margin-top: 0.5rem; color: var(--text-secondary)">
                                ${
                                  risk.exit_strategy
                                    ? risk.exit_strategy
                                        .map((s) => `<li>${s}</li>`)
                                        .join("")
                                    : "<li>No strategy available</li>"
                                }
                            </ul>
                        </div>
                    </div>
                </div>
                
                <div>
                    <div class="stock-card">
                        <h3>Analysis Summary</h3>
                        <p style="margin-top: 1rem; line-height: 1.6">${
                          rec.reasoning
                        }</p>
                        <div style="margin-top: 1.5rem">
                            <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem">
                                <span>Confidence</span>
                                <span>${rec.confidence}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem">
                                <span>Volume Spike</span>
                                <span>${
                                  data.volume_analysis.volume_spike
                                    ? "✅ Yes"
                                    : "❌ No"
                                }</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
  } catch (error) {
    container.innerHTML = `<p style="color: var(--accent-red)">Error: ${error.message}</p>`;
  }
}

async function runAction(actionType) {
  // Create Loading Overlay
  const overlay = document.createElement("div");
  overlay.className = "loading-overlay";
  overlay.innerHTML = `
        <div class="loading-content">
            <i class="fa-solid fa-satellite-dish fa-spin"></i>
            <h2>Processing Request...</h2>
            <p>This may take a few minutes. Please wait.</p>
        </div>
    `;
  document.body.appendChild(overlay);

  const endpoint = `/api/${actionType}`;

  try {
    const response = await fetch(endpoint, { method: "POST" });
    const data = await response.json();

    if (data.error) throw new Error(data.error);

    alert(`✅ Success: ${data.message}`);

    // Refresh data
    if (actionType === "run_scan") loadDashboard();
    if (actionType === "generate_islamic_list") loadIslamicList();
  } catch (error) {
    alert(`❌ Error: ${error.message}`);
  } finally {
    document.body.removeChild(overlay);
  }
}
