// The table of entries, least drag first.
import type { Outline } from "./tunnel/types.ts";

/** The referee's score of a shape. */
export interface Official {
  /** Mean drag over the referee's positions of the body on the grid. */
  drag: number;
  /** Largest minus smallest drag among those positions. */
  spread: number;
}

export interface Entry {
  id: string;
  name: string;
  /** Drag in the quick tunnel of this page. */
  drag: number;
  /** Null for a shape the visitor has just drawn: the referee has not seen it. */
  official: Official | null;
  /** Null for the bare cargo. */
  points: Outline | null;
}

/**
 * Fills the table body. `yours` is the visitor's own shape, highlighted among the entries.
 * `bare` is the entry of the cargo alone, which every drag is compared with.
 */
export function renderBoard(
  body: HTMLElement,
  entries: readonly Entry[],
  yours: Entry | null,
  bare: Entry,
  onShow: (entry: Entry) => void,
): void {
  const ranked = yours ? [...entries, yours] : [...entries];
  ranked.sort((a, b) => a.drag - b.drag);

  body.replaceChildren(...ranked.map(entry => {
    const change = 100 * (entry.drag / bare.drag - 1);
    const versusCargo = entry === bare ? "" : (change > 0 ? "+" : "−") + Math.abs(change).toFixed(0) + " %";

    const show = document.createElement("button");
    show.textContent = "show";
    show.addEventListener("click", () => onShow(entry));

    const row = document.createElement("tr");
    if (entry === yours) row.className = "you";
    // Half the spread: how far one position of the body on the grid lies from the mean at most.
    const official = entry.official
      ? entry.official.drag.toFixed(3) + " ±" + (entry.official.spread / 2).toFixed(3)
      : "";
    row.append(cell(entry.name), cell(entry.drag.toFixed(3), "d"), cell(official, "d"), cell(versusCargo, "g"), cell(show));
    return row;
  }));
}

function cell(content: string | HTMLElement, className?: string): HTMLTableCellElement {
  const td = document.createElement("td");
  if (className) td.className = className;
  td.append(content);
  return td;
}
