(function () {
  var kwh = document.getElementById("consumption_kwh");
  var rate = document.getElementById("electricity_rate");
  var out = document.getElementById("cost-preview");
  if (!kwh || !rate || !out) return;

  function update() {
    var k = parseFloat(kwh.value);
    var r = parseFloat(rate.value);
    if (isNaN(k) || isNaN(r) || k < 0 || r < 0) {
      out.textContent = "—";
      return;
    }
    out.textContent = "₹" + (k * r).toLocaleString("en-IN", {
      minimumFractionDigits: 2, maximumFractionDigits: 2
    });
  }

  kwh.addEventListener("input", update);
  rate.addEventListener("input", update);
  update();
})();