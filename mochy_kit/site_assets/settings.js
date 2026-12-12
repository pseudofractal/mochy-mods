// Search and folding for a theme's settings page. The settings are embedded in the page as JSON
// (#settings-data), so the page works from a file:// URL as well as from a server.
(() => {
  const groups = JSON.parse(document.getElementById("settings-data").textContent);
  const themeId = document.body.dataset.theme;
  const query = document.getElementById("query");
  const results = document.getElementById("results");
  const count = document.getElementById("count");
  const fold = document.getElementById("fold");
  const collapsedKey = `collapsed:${themeId}`;

  // A subsequence match may spread over at most this many times the term's length, so a short
  // term doesn't match scattered letters across a whole description.
  const MAX_SPREAD = 2;
  const SUBSTRING_SCORE = 100;
  const WORD_START_BONUS = 20;
  const SUBSEQUENCE_SCORE = 60;
  const GAP_PENALTY = 2;
  // How much a match in each field counts: a hit in the name beats one in the description.
  const FIELD_WEIGHTS = { label: 3, key: 2, group: 1.5, option: 1.2, default: 1, description: 1 };

  let collapsed = new Set(JSON.parse(localStorage.getItem(collapsedKey) || "[]"));

  const escapeHtml = (text) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  function isWordStart(text, index) {
    if (index === 0) return true;
    const previous = text[index - 1];
    const isCamelHump = text[index] !== text[index].toLowerCase() && previous === previous.toLowerCase();
    return /[\s\-_(./]/.test(previous) || isCamelHump;
  }

  // The best match of [term] (lower case) in [text]: a substring, or else the tightest in-order
  // run of its letters. Returns { score, positions } or null.
  function fuzzyMatch(term, text) {
    const lower = text.toLowerCase();
    const at = lower.indexOf(term);
    if (at !== -1) {
      const positions = Array.from(term, (_, offset) => at + offset);
      return { score: SUBSTRING_SCORE + (isWordStart(text, at) ? WORD_START_BONUS : 0), positions };
    }
    let best = null;
    for (let start = lower.indexOf(term[0]); start !== -1; start = lower.indexOf(term[0], start + 1)) {
      const positions = [start];
      for (const letter of term.slice(1)) {
        const next = lower.indexOf(letter, positions[positions.length - 1] + 1);
        if (next === -1) break;
        positions.push(next);
      }
      if (positions.length < term.length) break;
      const span = positions[positions.length - 1] - start + 1;
      if (span > term.length * MAX_SPREAD) continue;
      const score = SUBSEQUENCE_SCORE - (span - term.length) * GAP_PENALTY + (isWordStart(text, start) ? WORD_START_BONUS : 0);
      if (!best || score > best.score) best = { score, positions };
    }
    return best;
  }

  function searchFields(group, setting) {
    return [
      { kind: "label", text: setting.label },
      { kind: "key", text: setting.key },
      { kind: "group", text: group.title },
      { kind: "default", text: setting.default },
      { kind: "description", text: setting.description },
      ...setting.options.map((option, index) => ({ kind: "option", text: option.label, index })),
    ];
  }

  // Every term has to match some field. The score adds each term's best weighted field match;
  // the highlights collect every field each term matched in.
  function scoreSetting(group, setting, terms) {
    const fields = searchFields(group, setting);
    const highlights = new Map();
    let total = 0;
    for (const term of terms) {
      let bestForTerm = 0;
      for (const field of fields) {
        const match = fuzzyMatch(term, field.text);
        if (!match) continue;
        bestForTerm = Math.max(bestForTerm, match.score * FIELD_WEIGHTS[field.kind]);
        const id = field.kind === "option" ? `option${field.index}` : field.kind;
        const marked = highlights.get(id) || new Set();
        match.positions.forEach((position) => marked.add(position));
        highlights.set(id, marked);
      }
      if (bestForTerm === 0) return null;
      total += bestForTerm;
    }
    return { score: total, highlights };
  }

  function marked(text, positions) {
    if (!positions) return escapeHtml(text);
    return Array.from(text, (character, index) =>
      positions.has(index) ? `<mark>${escapeHtml(character)}</mark>` : escapeHtml(character)).join("");
  }

  function renderSetting(setting, highlights = new Map(), groupTitle = null) {
    const options = setting.options.map((option, index) => {
      const swatch = option.colour ? `<span class="swatch" style="background:${option.colour}"></span>` : "";
      return `<li>${swatch}${marked(option.label, highlights.get(`option${index}`))}</li>`;
    }).join("");
    const group = groupTitle ? ` · ${marked(groupTitle, highlights.get("group"))}` : "";
    return `<article>
      <header><h3>${marked(setting.label, highlights.get("label"))}</h3><code>${marked(setting.key, highlights.get("key"))}</code></header>
      <div class="meta small">${setting.type} · default <b>${marked(setting.default, highlights.get("default"))}</b>${group}</div>
      ${setting.description ? `<p>${marked(setting.description, highlights.get("description"))}</p>` : ""}
      ${options ? `<ul class="options">${options}</ul>` : ""}
    </article>`;
  }

  function renderGroups() {
    results.innerHTML = groups.map((group) => `<details data-title="${escapeHtml(group.title)}"${collapsed.has(group.title) ? "" : " open"}>
      <summary>${escapeHtml(group.title)}<span class="small">${group.settings.length}</span></summary>
      ${group.settings.map((setting) => renderSetting(setting)).join("")}
    </details>`).join("");
    results.querySelectorAll("details").forEach((section) => section.addEventListener("toggle", () => {
      if (section.open) collapsed.delete(section.dataset.title);
      else collapsed.add(section.dataset.title);
      localStorage.setItem(collapsedKey, JSON.stringify([...collapsed]));
      updateFold();
    }));
  }

  // While searching, matches are one list ranked by score, each naming its section.
  function renderMatches(terms) {
    const matches = [];
    for (const group of groups) {
      for (const setting of group.settings) {
        const result = scoreSetting(group, setting, terms);
        if (result) matches.push({ group, setting, ...result });
      }
    }
    matches.sort((a, b) => b.score - a.score);
    results.innerHTML = matches.map((match) => renderSetting(match.setting, match.highlights, match.group.title)).join("")
      || `<div class="empty">grep: no settings match "${escapeHtml(query.value)}"</div>`;
    return matches.length;
  }

  function updateFold() {
    const searching = query.value.trim() !== "";
    fold.hidden = searching;
    fold.textContent = collapsed.size === groups.length ? "[expand all]" : "[collapse all]";
  }

  function render() {
    const terms = query.value.toLowerCase().split(/\s+/).filter(Boolean);
    const total = groups.reduce((sum, group) => sum + group.settings.length, 0);
    if (terms.length) {
      count.textContent = `${renderMatches(terms)}/${total}`;
    } else {
      renderGroups();
      count.textContent = `${total}`;
    }
    updateFold();
  }

  fold.addEventListener("click", () => {
    collapsed = collapsed.size === groups.length ? new Set() : new Set(groups.map((group) => group.title));
    localStorage.setItem(collapsedKey, JSON.stringify([...collapsed]));
    render();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "/" && document.activeElement !== query) {
      event.preventDefault();
      query.focus();
    } else if (event.key === "Escape" && document.activeElement === query) {
      query.value = "";
      render();
    }
  });
  query.addEventListener("input", render);

  render();
})();
