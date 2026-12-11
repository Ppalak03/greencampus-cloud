(function () {
  var dataElement = document.getElementById("chart-data");
  if (!dataElement || typeof Chart === "undefined") return;
  var data = JSON.parse(dataElement.textContent);

  var green = "#2e7d32";
  var greenSoft = "rgba(46, 125, 50, 0.15)";
  var shades = ["#1b5e20", "#2e7d32", "#43a047", "#66bb6a", "#81c784", "#a5d6a7"];

  function options(axisTitle) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, title: { display: true, text: axisTitle } }
      }
    };
  }

  function draw(id, config) {
    var canvas = document.getElementById(id);
    if (canvas) new Chart(canvas, config);
  }

  draw("dailyChart", {
    type: "line",
    data: {
      labels: data.daily.labels,
      datasets: [{
        label: "kWh", data: data.daily.values,
        borderColor: green, backgroundColor: greenSoft,
        fill: true, tension: 0.3, pointRadius: 2
      }]
    },
    options: options("kWh per day")
  });

  draw("monthlyChart", {
    type: "bar",
    data: {
      labels: data.monthly.labels,
      datasets: [{ label: "kWh", data: data.monthly.values, backgroundColor: green }]
    },
    options: options("kWh per month")
  });

  draw("buildingChart", {
    type: "bar",
    data: {
      labels: data.buildings.labels,
      datasets: [{
        label: "kWh", data: data.buildings.values,
        backgroundColor: data.buildings.labels.map(function (_, i) { return shades[i % shades.length]; })
      }]
    },
    options: options("Total kWh")
  });
})();