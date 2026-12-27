// format.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const COMPACT_STEPS = [[1e15, "P"], [1e12, "T"], [1e9, "G"], [1e6, "M"], [1e3, "K"]];
const BYTE_STEPS = [[2 ** 40, "TiB"], [2 ** 30, "GiB"], [2 ** 20, "MiB"], [2 ** 10, "KiB"]];
const TIME_STEPS = [[1, "s"], [1e-3, "ms"], [1e-6, "us"], [1e-9, "ns"]];

/** Writes the page's numbers; a value that is not known is a dash. */
const Format = {
  /** Three significant digits without an exponent. */
  digits(value) {
    return String(Number(value.toPrecision(3)));
  },

  /** A count or a rate with a letter for its thousands, such as 12.9K. */
  compact(value) {
    if (value === null || value === undefined) return "–";
    const step = COMPACT_STEPS.find(([size]) => Math.abs(value) >= size);
    return step ? Format.digits(value / step[0]) + step[1] : Format.digits(value);
  },

  /** A rate in the largest decimal prefix that keeps it above one, such as 34 TFLOP/s. */
  rate(value, unit) {
    if (value === null || value === undefined) return "–";
    const step = COMPACT_STEPS.find(([size]) => Math.abs(value) >= size) ?? [1, ""];
    return `${Format.digits(value / step[0])} ${step[1]}${unit}`;
  },

  /** A row's size: whole up to five digits, then in Ki or Mi when it is a whole number of them. */
  size(value) {
    if (value < 1e5) return String(value);
    if (value % 2 ** 20 === 0) return `${value / 2 ** 20}Mi`;
    if (value % 2 ** 10 === 0) return `${value / 2 ** 10}Ki`;
    return Format.compact(value);
  },

  /** A size in bytes with a binary unit. */
  bytes(value) {
    if (value === null || value === undefined) return "–";
    const step = BYTE_STEPS.find(([size]) => value >= size);
    return step ? `${Format.digits(value / step[0])} ${step[1]}` : `${Format.digits(value)} B`;
  },

  /** A time in the largest unit that keeps it above one. */
  seconds(value) {
    if (value === null || value === undefined) return "–";
    const step = TIME_STEPS.find(([size]) => value >= size) ?? TIME_STEPS[TIME_STEPS.length - 1];
    return `${Format.digits(value / step[0])} ${step[1]}`;
  },

  /** A share as a whole percentage, with a digit more below ten percent and one digit below one. */
  percent(value) {
    if (value === null || value === undefined) return "–";
    const percent = value * 100;
    if (percent < 1) return `${Number(percent.toPrecision(1))}%`;
    return `${percent < 10 ? Number(percent.toFixed(1)) : Math.round(percent)}%`;
  },
};
