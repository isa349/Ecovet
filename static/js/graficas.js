// ============================================================
//  Graficas con Chart.js (datos desde las APIs de Flask)
// ============================================================
(function () {
  const COL = {
    verde: "#3f7d4e",
    azul: "#2f6f9f",
    cafe: "#8a5a34",
    cafeClaro: "#b98a5e",
    verdeClaro: "#6fae7d",
    azulClaro: "#69a8cf",
  };

  function gridColor() {
    return getComputedStyle(document.body).getPropertyValue("--border") || "rgba(0,0,0,.1)";
  }
  function textColor() {
    return getComputedStyle(document.body).getPropertyValue("--text") || "#333";
  }

  let ganChart, tipoChart, topChart;

  async function loadGanancias(periodo) {
    const r = await fetch("/api/ganancias?periodo=" + periodo);
    const d = await r.json();
    const ctx = document.getElementById("chart-ganancias");
    if (ganChart) ganChart.destroy();
    ganChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels: d.labels,
        datasets: [
          { label: "Ventas", data: d.ventas, backgroundColor: COL.azul, borderRadius: 4 },
          { label: "Ganancia", data: d.ganancia, backgroundColor: COL.verde, borderRadius: 4 },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { labels: { color: textColor() } } },
        scales: {
          x: { ticks: { color: textColor() }, grid: { color: gridColor() } },
          y: { ticks: { color: textColor() }, grid: { color: gridColor() } },
        },
      },
    });
  }

  async function loadTipo() {
    const r = await fetch("/api/ventas_por_tipo");
    const d = await r.json();
    const ctx = document.getElementById("chart-tipo");
    if (tipoChart) tipoChart.destroy();
    tipoChart = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels: d.labels,
        datasets: [{ data: d.data, backgroundColor: [COL.cafe, COL.verde, COL.azul, COL.cafeClaro] }],
      },
      options: { responsive: true, plugins: { legend: { labels: { color: textColor() } } } },
    });
  }

  async function loadTop() {
    const r = await fetch("/api/top_productos");
    const d = await r.json();
    const ctx = document.getElementById("chart-top");
    if (topChart) topChart.destroy();
    topChart = new Chart(ctx, {
      type: "bar",
      data: { labels: d.labels, datasets: [{ label: "Importe", data: d.data, backgroundColor: COL.cafe, borderRadius: 4 }] },
      options: {
        indexAxis: "y",
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: textColor() }, grid: { color: gridColor() } },
          y: { ticks: { color: textColor() }, grid: { color: gridColor() } },
        },
      },
    });
  }

  document.getElementById("periodo").addEventListener("change", (e) => loadGanancias(e.target.value));

  loadGanancias(document.getElementById("periodo").value);
  loadTipo();
  loadTop();
})();
