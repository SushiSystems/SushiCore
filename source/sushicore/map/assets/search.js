// search.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Finds modules, folders and files by name or path as a person types, and hands over the choice. */
function listenToSearch(input, list, tree, choose) {
  const update = () => {
    const query = input.value.trim().toLowerCase();
    const found = [];
    for (let i = 1; query && i < tree.size; i++) {
      const name = tree.name[i].toLowerCase(), at = name.indexOf(query);
      if (at < 0 && !tree.path[i].toLowerCase().includes(query)) continue;
      const sort = tree.isTest(i) ? 3 : tree.kind[i] === MODULE ? 0 : tree.kind[i] === FOLDER ? 1 : 2;
      found.push([(name === query ? 0 : at === 0 ? 1 : at > 0 ? 2 : 3) * 10 + sort, i]);
    }
    found.sort((a, b) => a[0] - b[0] || tree.path[a[1]].length - tree.path[b[1]].length);
    list.innerHTML = found.slice(0, 14).map(([, i]) =>
      `<li data-node="${i}">${escapeHtml(tree.name[i])}<small>${escapeHtml(tree.path[i])}</small></li>`).join("");
    list.hidden = !found.length;
  };
  const pick = item => {
    list.hidden = true;
    input.value = "";
    input.blur();
    choose(Number(item.dataset.node));
  };
  input.addEventListener("input", update);
  input.addEventListener("keydown", event => {
    if (event.key === "Enter" && list.firstElementChild && !list.hidden) pick(list.firstElementChild);
    if (event.key === "Escape") {
      list.hidden = true;
      input.blur();
    }
  });
  list.addEventListener("click", event => {
    const item = event.target.closest("li");
    if (item) pick(item);
  });
}
