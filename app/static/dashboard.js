const facilityList = document.querySelector("#facility-list");
const chartBars = document.querySelector("#chart-bars");

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function renderFacilities(facilities) {
  facilityList.replaceChildren();
  chartBars.replaceChildren();
  const maxTarget = Math.max(...facilities.map((facility) => facility.target_kw), 1);

  facilities.forEach((facility) => {
    const percentage = Math.min((facility.generation_kw / facility.target_kw) * 100, 100);
    const row = makeElement("article", "facility-row");
    row.dataset.status = facility.status;
    const meta = makeElement("div", "facility-meta");
    const title = makeElement("div");
    title.append(makeElement("div", "facility-name", facility.name));
    title.append(makeElement("div", "facility-id", facility.id));
    const status = makeElement("span", `status-tag status-${facility.status.toLowerCase()}`, facility.status);
    meta.append(title, status);
    const output = makeElement("div", "output-row");
    output.append(makeElement("span", "", "Generation vs target"));
    output.append(makeElement("span", "output-value", `${facility.generation_kw} / ${facility.target_kw} kW`));
    const track = makeElement("div", "progress-track");
    const fill = makeElement("div", "progress-fill");
    fill.style.width = `${percentage}%`;
    track.append(fill);
    row.append(meta, output, track);
    facilityList.append(row);

    const column = makeElement("div", "chart-column");
    const stage = makeElement("div", "bar-stage");
    const target = makeElement("div", "target-bar");
    const actual = makeElement("div", "actual-bar");
    target.style.height = `${(facility.target_kw / maxTarget) * 100}%`;
    actual.style.height = `${(facility.generation_kw / maxTarget) * 100}%`;
    const value = makeElement("span", "bar-value", String(facility.generation_kw));
    value.style.bottom = `calc(${(facility.generation_kw / maxTarget) * 100}% + 5px)`;
    stage.append(target, actual, value);
    column.append(stage, makeElement("span", "bar-label", facility.name.replace(" Solar Park", "")));
    chartBars.append(column);
  });
}

async function loadDashboard() {
  try {
    const [facilitiesResponse, summaryResponse, healthResponse] = await Promise.all([
      fetch("/api/facilities"),
      fetch("/api/summary"),
      fetch("/health"),
    ]);
    if (!facilitiesResponse.ok || !summaryResponse.ok) throw new Error("Dashboard data unavailable");
    const [facilities, summary] = await Promise.all([facilitiesResponse.json(), summaryResponse.json()]);

    document.querySelector("#total-facilities").textContent = summary.total_facilities;
    document.querySelector("#total-generation").textContent = summary.total_generation_kw;
    document.querySelector("#offline-facilities").textContent = summary.offline_facilities;
    document.querySelector("#fleet-target").textContent = facilities.reduce((total, facility) => total + facility.target_kw, 0);
    document.querySelector("#facility-count").textContent = `${summary.total_facilities} SITES`;
    document.querySelector("#chart-total").textContent = summary.total_generation_kw;
    renderFacilities(facilities);

    const health = document.querySelector("#health-indicator");
    const healthy = healthResponse.ok;
    health.classList.add(healthy ? "healthy" : "unhealthy");
    health.querySelector(".health-label").textContent = healthy ? "Application healthy" : "Application unhealthy";
    document.querySelector("#updated-at").textContent = new Intl.DateTimeFormat(undefined, {
      hour: "2-digit", minute: "2-digit", second: "2-digit",
    }).format(new Date());
  } catch (error) {
    const health = document.querySelector("#health-indicator");
    health.classList.add("unhealthy");
    health.querySelector(".health-label").textContent = "Telemetry unavailable";
    facilityList.replaceChildren(makeElement("p", "loading-state", "Unable to load facility telemetry. Refresh to try again."));
  }
}

const menuToggle = document.querySelector(".menu-toggle");
menuToggle.addEventListener("click", () => {
  const expanded = menuToggle.getAttribute("aria-expanded") === "true";
  menuToggle.setAttribute("aria-expanded", String(!expanded));
  document.querySelector(".main-nav").classList.toggle("open", !expanded);
});

document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelector(".main-nav").classList.remove("open");
    menuToggle.setAttribute("aria-expanded", "false");
  });
});

loadDashboard();