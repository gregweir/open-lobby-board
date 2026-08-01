"use strict";
const THEMES = {
  coastal: {
    bg:"#e6f0f5", cardBg:"#ffffff", ink:"#222222", slate:"#2b3a42",
    sea:"#5d7d7a", brass:"#b08d4f", muted:"#6b6b6b", oat:"#e8e0d0", cream:"#f5f1e8"
  },
  "warm-inn": {
    bg:"#f3ece0", cardBg:"#fbf6ec", ink:"#3a2c20", slate:"#4a3526",
    sea:"#b06a4f", brass:"#c9a24a", muted:"#8a7a66", oat:"#e8ddc8", cream:"#f5efe2"
  },
  slate: {
    bg:"#1f272b", cardBg:"#2b363b", ink:"#e8eded", slate:"#f1eadb",
    sea:"#6f918e", brass:"#c6a05a", muted:"#9aa7ac", oat:"#33414a", cream:"#2b363b"
  },
  light: {
    bg:"#ffffff", cardBg:"#f4f6f8", ink:"#1a1a1a", slate:"#243b4a",
    sea:"#3b6a8f", brass:"#c08800", muted:"#5a6a73", oat:"#eef1f4", cream:"#f4f6f8"
  }
};
const EDITABLE_SLOTS = ["bg","cardBg","ink","slate","sea","brass","muted"];
const SLOT_LABELS = {
  bg:"Background", cardBg:"Card background", ink:"Body text", slate:"Headings",
  sea:"Accent (primary)", brass:"Accent (highlight)", muted:"Muted text"
};