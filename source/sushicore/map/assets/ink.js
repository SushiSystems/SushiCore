// ink.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The colours of the map. */
const INK = {
  text: "#e4e4e4", muted: "#9a9a9a", focus: "#ffffff", out: "#338ced", in: "#e76624",
  band: "rgba(255,255,255,0.028)", rim: "rgba(255,255,255,0.10)", file: "#2b2d31", quiet: "#262626",
  violation: "#eb6263", waste: "#d9b13b", advice: "#9887ef", ground: "#1e1e1e",
};
/** The shape a severity is marked with, so that it is not told by colour alone. */
const MARK = {violation: "\u25B2", waste: "\u25CB", advice: "\u25C6"};
const FONT = 'system-ui, "Segoe UI", sans-serif';

/** Returns the fill of a module by the share of the repository that rests on it, from 0 to 1. */
function weightFill(weight) {
  const mix = (from, to) => Math.round(from + (to - from) * weight);
  return `rgb(${mix(43, 92)},${mix(45, 104)},${mix(49, 128)})`;
}
