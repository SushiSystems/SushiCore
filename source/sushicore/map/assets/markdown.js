// markdown.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns a text with the characters HTML reads as markup replaced. */
function escapeHtml(text) {
  return text.replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
}

/** Renders the subset of Markdown the repositories' pages use; links into the tree select a node. */
class Markdown {
  /** Keeps the tree and the folder of the page, against which its links are read. */
  constructor(tree, path) {
    this.tree = tree;
    this.folder = path.split("/").slice(0, -1);
  }

  /** Returns one line of text with its code, links and bold rendered. */
  inline(text) {
    const codes = [];
    let out = escapeHtml(text).replace(/`([^`]+)`/g, (_, code) => `\u0000${codes.push(code) - 1}\u0000`);
    out = out.replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1");
    out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, target) => this.link(label, target));
    out = out.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
    return out.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[i]}</code>`);
  }

  /** Returns a link outward as it is, one into the repository as a node, and any other as text. */
  link(label, target) {
    if (/^https?:/.test(target)) return `<a href="${target}" target="_blank" rel="noopener">${label}</a>`;
    const parts = this.folder.slice();
    for (const part of target.split("#")[0].split("/")) {
      if (part === "..") parts.pop();
      else if (part && part !== ".") parts.push(part);
    }
    const node = this.tree.byPath.get(parts.join("/"));
    return node === undefined ? label : `<a href="#" data-node="${node}">${label}</a>`;
  }

  /** Returns a whole page as HTML. */
  render(source) {
    const lines = source.replace(/\r/g, "").replace(/<!--[\s\S]*?-->/g, "").split("\n");
    const html = [];
    let i = 0;
    const cells = line => line.trim().replace(/^\||\|$/g, "").split("|").map(c => this.inline(c.trim()));
    while (i < lines.length) {
      const line = lines[i];
      let m;
      if (/^\s*```/.test(line)) {
        const code = [];
        for (i++; i < lines.length && !/^\s*```/.test(lines[i]); i++) code.push(lines[i]);
        i++;
        html.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
      } else if ((m = line.match(/^(#{1,6})\s+(.*)/))) {
        const level = Math.min(4, m[1].length);
        html.push(`<h${level}>${this.inline(m[2].replace(/\s*\{#[^}]*\}\s*$/, ""))}</h${level}>`);
        i++;
      } else if (line.trim().startsWith("|") && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1] || "")) {
        const head = cells(line).map(c => `<th>${c}</th>`).join("");
        const body = [];
        for (i += 2; i < lines.length && lines[i].trim().startsWith("|"); i++) {
          body.push(`<tr>${cells(lines[i]).map(c => `<td>${c}</td>`).join("")}</tr>`);
        }
        html.push(`<table><thead><tr>${head}</tr></thead><tbody>${body.join("")}</tbody></table>`);
      } else if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
        const tag = /^\s*\d/.test(line) ? "ol" : "ul", items = [];
        while (i < lines.length && (/^\s*([-*]|\d+\.)\s+/.test(lines[i]) || (/^\s+\S/.test(lines[i]) && items.length))) {
          const item = lines[i].match(/^\s*(?:[-*]|\d+\.)\s+(.*)/);
          if (item) items.push(item[1]); else items[items.length - 1] += " " + lines[i].trim();
          i++;
        }
        html.push(`<${tag}>${items.map(t => `<li>${this.inline(t)}</li>`).join("")}</${tag}>`);
      } else if (/^>/.test(line)) {
        const quote = [];
        for (; i < lines.length && /^>/.test(lines[i]); i++) quote.push(lines[i].replace(/^>\s?/, ""));
        html.push(`<blockquote>${this.inline(quote.join(" "))}</blockquote>`);
      } else if (!line.trim()) {
        i++;
      } else {
        const text = [];
        for (; i < lines.length && lines[i].trim() && !/^(#{1,6}\s|\s*```|>|\s*([-*]|\d+\.)\s)/.test(lines[i])
               && !(text.length && lines[i].trim().startsWith("|")); i++) text.push(lines[i].trim());
        html.push(`<p>${this.inline(text.join(" "))}</p>`);
      }
    }
    return `<div class="doc">${html.join("\n")}</div>`;
  }
}
