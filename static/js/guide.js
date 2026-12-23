(function () {
  const tabButtons = document.querySelectorAll(".guide-tabs [data-tab]");
  const sections = document.querySelectorAll(".guide-section[data-section]");

  function selectTab(tabKey) {
    tabButtons.forEach((btn) => {
      const active = btn.dataset.tab === tabKey;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });
    sections.forEach((sec) => {
      const show = tabKey === "all" || sec.dataset.section === tabKey;
      sec.classList.toggle("hidden", !show);
    });
  }

  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => selectTab(btn.dataset.tab));
  });
})();
