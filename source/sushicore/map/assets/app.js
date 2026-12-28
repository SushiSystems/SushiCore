// app.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The window: joins the screen with what a person can do to it. */
class App {
  /** Builds the parts over the page's data. */
  constructor(data) {
    const tree = new Tree(data.repository, data.nodes, data.modules, data.includes);
    this.screen = new Screen({tree, data, findings: new Findings(tree, data)});
    this.journey = new Journey(this.screen);
    this.spotlight = new Spotlight(this.screen);
    this.unplugging = new Unplugging(this.screen, document.getElementById("banner"));
    this.acts = Object.assign({}, ...[this.journey, this.spotlight, this.unplugging].map(part => part.acts()));
  }

  /** Shows the first picture and listens. */
  start() {
    const {screen, journey} = this;
    document.getElementById("search").placeholder = `Search ${screen.tree.repository}   ( / )`;
    screen.open({
      hover: node => screen.hover(node),
      select: node => journey.select(Math.max(0, node)),
      enter: node => journey.goTo(Math.max(0, node)),
      focus: node => journey.focus(node),
      covered: () => screen.panel.width(),
    });
    listenToControls(this);
  }
}

new App(JSON.parse(document.getElementById("data").textContent)).start();
