// toolbar.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Shows on the page's toolbar what the map holds and which of its switches are on. */
class Toolbar {
  /** Keeps the page the toolbar is written on. */
  constructor(document) { this.document = document; }

  /** Names the repository in the search box and counts its problems on their button. */
  describe(repository, problems) {
    this.document.getElementById("search").placeholder = `Search ${repository}   ( / )`;
    const count = problems.cycles.length + problems.undeclared.length + problems.unused.length;
    this.document.getElementById("problems").textContent = `Problems ${count}`;
  }

  /** Marks the button of the depth the map is held at. */
  showLevel(mode) {
    for (const button of this.document.querySelectorAll("[data-level]")) {
      button.classList.toggle("on", button.dataset.level === mode);
    }
  }

  /** Marks the switch with the id `name` as on or off. */
  showSwitch(name, on) { this.document.getElementById(name).classList.toggle("on", on); }
}
