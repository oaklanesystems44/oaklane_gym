/* Client-side educational calculators. No values are sent anywhere. */
(() => {
  const body = document.body;
  const locale = body.dataset.locale || "en";
  const currency = body.dataset.currency || "EUR";
  const labels = {
    total: body.dataset.totalLabel || "Indicative result",
    perMonth: body.dataset.perMonth || "per month",
    members: body.dataset.members || "members",
  };

  const read = (form, key) => {
    const element = form.querySelector(`[data-value="${key}"]`);
    const value = Number.parseFloat(element?.value || "0");
    return Number.isFinite(value) && value >= 0 ? value : 0;
  };
  const money = (value) => new Intl.NumberFormat(locale, { style: "currency", currency, maximumFractionDigits: 0 }).format(value);
  const integer = (value) => new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(Math.ceil(value));
  const set = (form, text) => {
    const result = form.querySelector("[data-result]");
    if (result) result.textContent = text;
  };

  document.querySelectorAll("form[data-calculator]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const kind = form.dataset.calculator;
      if (kind === "startup") {
        const total = Array.from({ length: 6 }, (_, index) => read(form, `start-${index}`)).reduce((sum, value) => sum + value, 0);
        set(form, `${labels.total}: ${money(total)}`);
      }
      if (kind === "monthly") {
        const total = Array.from({ length: 6 }, (_, index) => read(form, `monthly-${index}`)).reduce((sum, value) => sum + value, 0);
        set(form, `${labels.total}: ${money(total)} ${labels.perMonth}`);
      }
      if (kind === "break-even" || kind === "members") {
        const price = read(form, "price");
        const variable = read(form, "variable");
        const fixed = read(form, "fixed");
        const contribution = price - variable;
        if (contribution <= 0) {
          set(form, "Enter a membership price higher than the variable cost.");
          return;
        }
        const required = fixed / contribution;
        set(form, `${labels.total}: ${integer(required)} ${labels.members} ${labels.perMonth}`);
      }
      if (kind === "staffing") {
        const team = read(form, "fte") * read(form, "fte-cost");
        const automation = read(form, "automation") + read(form, "maintenance");
        const difference = team - automation;
        set(form, `${labels.total}: ${money(team)} ${labels.perMonth}; ${money(automation)} ${labels.perMonth}; Δ ${money(difference)} ${labels.perMonth}`);
      }
      if (kind === "comparison") {
        const franchise = read(form, "franchise-capital") + read(form, "franchise-monthly");
        const independent = read(form, "independent-capital") + read(form, "independent-monthly");
        set(form, `${labels.total}: ${money(franchise)} / ${money(independent)}. Compare scope, timing, contract and risk before drawing a conclusion.`);
      }
    });
  });

  const storageKey = (name) => `oaklane-tools-${name}`;
  document.querySelectorAll("input[data-checklist]").forEach((box, index) => {
    const name = box.dataset.checklist;
    const key = `${storageKey(name)}-${index}`;
    try { box.checked = localStorage.getItem(key) === "1"; } catch (_) { /* storage is optional */ }
    box.addEventListener("change", () => { try { localStorage.setItem(key, box.checked ? "1" : "0"); } catch (_) { /* storage is optional */ } });
  });
  document.querySelectorAll("[data-reset]").forEach((button) => {
    button.addEventListener("click", () => {
      const name = button.dataset.reset;
      document.querySelectorAll(`input[data-checklist="${name}"]`).forEach((box, index) => {
        box.checked = false;
        try { localStorage.removeItem(`${storageKey(name)}-${index}`); } catch (_) { /* storage is optional */ }
      });
    });
  });
  document.querySelector("[data-print]")?.addEventListener("click", () => window.print());
})();
