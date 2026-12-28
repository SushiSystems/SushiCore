// focus_page.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** How many rows a side of the focus view shows before the rest is asked for. */
const ROWS_SHOWN = 14;

/** Writes the focus view as HTML: a card for the node, its users on the left, what it depends on at the right. */
class FocusPage {
  /** Keeps the tree, the data and the findings. */
  constructor({tree, data, findings}) {
    this.tree = tree;
    this.data = data;
    this.findings = findings;
  }

  /** Returns the page of a node with some relations; `whole` tells which sides show every row. */
  html(node, relations, whole) {
    return `<div class="columns"><svg aria-hidden="true"></svg>`
      + this.side("in", "Used by", relations.ends(false), node, whole.in) + this.middle(node)
      + this.side("out", "Depends on", relations.ends(true), node, whole.out) + `</div>`;
  }

  /** Returns one side: its rows under the folder each lies in, the strongest first. */
  side(name, title, rows, node, isWhole) {
    const visible = isWhole ? rows : rows.slice(0, ROWS_SHOWN), folders = new Map();
    const most = Math.max(1, ...rows.map(row => row.count));
    for (const row of visible) {
      const path = this.tree.path[row.node], folder = path.split("/").slice(0, -1).join("/");
      if (!folders.has(folder)) folders.set(folder, []);
      folders.get(folder).push(this.row(name, row, most, node));
    }
    const groups = [...folders].map(([folder, items]) => `<h4>${escapeHtml(folder || "/")}</h4>${items.join("")}`);
    const hidden = rows.length - visible.length;
    return `<section class="side ${name}"><h3>${title} <span>${rows.length}</span></h3>`
      + (rows.length ? groups.join("") : `<p class="empty">Nothing.</p>`)
      + (hidden ? `<button data-more="${name}">Show ${hidden} more</button>` : "") + `</section>`;
  }

  /** Returns one far end with a bar as long as its share of the includes. */
  row(side, {node, count, where}, most, middle) {
    const [from, to] = side === "in" ? [node, middle] : [middle, node];
    const severity = this.findings.between(from, to);
    return `<button class="end" data-focus="${node}" data-side="${side}" data-share="${Math.max(count, 0.5) / most}"`
      + ` data-severity="${severity}" title="${escapeHtml(where)}">`
      + (severity ? `<i class="mark ${severity}">${MARK[severity]}</i>` : "")
      + `<b>${escapeHtml(this.tree.label(node))}</b><span class="count">${count || "CMake"}</span>`
      + `<span class="bar" style="width:${Math.max(2, 100 * count / most)}%"></span></button>`;
  }

  /** Returns the card of the node in the middle: what it is, its findings and its busiest files. */
  middle(node) {
    const tree = this.tree, module = tree.module.get(node), path = tree.path[node];
    const findings = this.findings.at(node), facts = module ? module.kind : tree.kind[node] === FILE ? "file" : "folder";
    const brief = this.data.briefs[path];
    return `<section class="middle"><h2>${escapeHtml(tree.label(node))}</h2><p class="path">${escapeHtml(path)}</p>`
      + `<p>${facts}${tree.kind[node] === FILE ? "" : ` \u00B7 ${tree.files[node]} files`}</p>`
      + (brief ? `<p>${escapeHtml(brief)}</p>` : "")
      + `<p><button data-do="map">Show on the map</button><button data-do="docs">Read</button></p>`
      + (findings.length ? `<h4>Findings</h4>` + findings.map(one => this.finding(one)).join("") : "")
      + (tree.kind[node] === FILE ? "" : this.files(node)) + `</section>`;
  }

  /** Returns one finding as a row that opens it. */
  finding(one) {
    const severity = this.findings.severity(one);
    return `<button class="row" data-finding="${this.findings.all.indexOf(one)}"><i class="mark ${severity}">${MARK[severity]}</i>`
      + `<b>${escapeHtml(this.findings.card.get(one.rule).title)}</b><small>${escapeHtml(one.message)}</small></button>`;
  }

  /** Returns the files of a node that the most files outside it include. */
  files(node) {
    const tree = this.tree, counts = new Map();
    for (const [from, to] of this.data.includes) {
      if (tree.inside(to, node) && !tree.inside(from, node)) counts.set(to, (counts.get(to) || 0) + 1);
    }
    const busiest = [...counts].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 8);
    if (!busiest.length) return "";
    return `<h4>Files others include</h4>` + busiest.map(([file, count]) =>
      `<button class="file" data-focus="${file}">${escapeHtml(tree.name[file])}<span class="count">${count}</span></button>`).join("");
  }
}
