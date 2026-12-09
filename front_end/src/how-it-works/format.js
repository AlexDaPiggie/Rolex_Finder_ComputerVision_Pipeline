const FAMILY_NAMES = {
  airking: "Air-King",
  gmt_master: "GMT-Master",
  oyster_perpetual: "Oyster Perpetual",
  turn_o_graph: "Turn-O-Graph",
};

export function familyName(id) {
  return FAMILY_NAMES[id] ?? id.split("_").map((word) => word[0].toUpperCase() + word.slice(1)).join("-");
}

export function percent(share) {
  return `${(share * 100).toFixed(share < 0.1 ? 1 : 0)}%`;
}
