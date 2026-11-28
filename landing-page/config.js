// The only setting for the landing page: where the ZeroFile app lives.
//   Local (docker compose):  http://localhost:8080
//   Local (npm run dev):     http://localhost:5173
//   Production:              https://app.zerofile.in
window.ZEROFILE_APP_URL = "http://localhost:8080";

// Turns every <a data-app="/check"> into a link to that app page.
document.addEventListener("DOMContentLoaded", function () {
  var base = String(window.ZEROFILE_APP_URL || "").replace(/\/$/, "");
  document.querySelectorAll("a[data-app]").forEach(function (a) {
    a.href = base + "/#" + a.getAttribute("data-app");
  });
  var year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();
});
