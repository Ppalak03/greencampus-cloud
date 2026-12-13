(function () {
  var dataElement = document.getElementById("analytics-data");
  if (!dataElement || typeof Chart === "undefined") return;
  var data = JSON.parse(dataElement.textContent);

  var green = "#2e7d32";
  var greenSoft = "rgba(46, 125, 50, 0.15)";
  var shades = ["#1b5e20", "#2e7d32", "#43a047", "#66bb6a", "#81c784", "#a5d6a7", "#388e3c", "#c8e6c9"];

  function colors(count) {
    var list = [];
    for (var i = 0; i < count; i++) list.push(shades[i % shades.length]);
    return list;
  }

  function axisOptions(title, horizontal) {
    var valueAxis = { beginAtZero: true, title: { display: true, text: title } };
    var options = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } };
    options.scales = horizontal ? { x: valueAxis } : { y: valueAxis };
    if (horizontal) options.indexAxis = "y";
    return options;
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
        fill: true, tension: 0.25, pointRadius: 2, spanGaps: false
      }]
    },
    options: axisOptions("kWh per day", false)
  });

  draw("buildingChart", {
    type: "bar",
    data: {
      labels: data.buildings.labels,
      datasets: [{ label: "kWh", data: data.buildings.values, backgroundColor: colors(data.buildings.labels.length) }]
    },
    options: axisOptions("Total kWh", true)
  });

  draw("shareChart", {
    type: "doughnut",
    data: {
      labels: data.share.labels,
      datasets: [{ data: data.share.values, backgroundColor: colors(data.share.labels.length) }]
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } }
  });

  draw("monthlyChart", {
    type: "bar",
    data: {
      labels: data.monthly.labels,
      datasets: [{ label: "kWh", data: data.monthly.values, backgroundColor: green }]
    },
    options: axisOptions("kWh per month", false)
  });
})();