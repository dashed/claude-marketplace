# Render a chart

Render each `.mmd` file that you show with the npm package `pele@1.9.0`, and give the user the SVG. Install Pele once, outside the repo. Write each SVG next to its `.mmd` file, with the same name. The API is at https://pele.run/api. Pass `{ limit: 1_000_000, outputLimit: 8_000_000, maxEdges: 10_000 }` as the options of `render`. Pele's defaults are smaller than a chart of 500 states can be. When Pele throws a `PeleError`, show the user the Mermaid text and the error.

## Colors

Pele ignores Mermaid `theme` and `themeVariables`. Set its `--pele-*` CSS variables on `.pele`. https://pele.run/theming lists them. The command gives each state the color class of its group, such as `class sN teal`. It marks each bad state with `class sN breaks` or `class sN mayBreak`, each state on the shortest path to a bug with `class sN bugPath`, and each state that a PROPERTY counterexample repeats forever with `class sN repeats`. Pele puts these classes on the state's node. Color the classes with CSS. The Chart key in `report.md` names each look by its color, so keep the looks it names: a fill for each group, red text for `breaks`, orange text for `mayBreak`, a blue border for `bugPath`, and a dashed border for `repeats`.

The `.mmd` file has a `classDef` line for each class it uses, so that any Mermaid viewer shows what the key names. Pele writes each `classDef` as a `style` attribute on the node, and a `style` attribute wins over a normal CSS rule. So the rules below use `!important`. Without it, a dark theme keeps the light colors. One state can have a group, a bug mark, `bugPath` and `repeats` at once, and for each property the later rule wins. So each look is a property that no later rule sets: a group sets the fill, a bug mark the text and the border, `bugPath` the border's color, over a bug mark's, and `repeats` only the dashes. Keep the rules in this order. `notes/statechart/spock/chart_key.spock` in the marketplace repo checks every set of marks that one state can carry.

These colors are suggestions. They are the colors of the old skill. Put them in a `<style>` element at the start of each SVG. Each SVG then follows the light or dark setting of the viewer.

```css
.pele {
  --pele-bg: #ffffff;
  --pele-fg: #1c1c1c;
  --pele-muted: #656565;
  --pele-line: #808080;
  --pele-surface: #fcfcfc;
  --pele-surface-alt: #f1f1f1;
  --pele-border: #c9c9c9;
}
.pele .blue rect { fill: #c3e0ff !important; }
.pele .orange rect { fill: #f0d3bf !important; }
.pele .purple rect { fill: #e3d5ff !important; }
.pele .yellow rect { fill: #f0dcbf !important; }
.pele .teal rect { fill: #bfe3df !important; }
.pele .tan rect { fill: #e5d9ce !important; }
.pele .pink rect { fill: #ffcbe6 !important; }
.pele .breaks rect {
  stroke: #e72e3b !important;
  stroke-width: 2.5px !important;
}
.pele .breaks text {
  fill: #cd2834 !important;
}
.pele .mayBreak rect {
  stroke: #e8730c !important;
  stroke-width: 2.5px !important;
}
.pele .mayBreak text {
  fill: #b85a06 !important;
}
.pele .bugPath rect {
  stroke: #1680f3 !important;
  stroke-width: 3px !important;
}
.pele .repeats rect {
  stroke-width: 3px !important;
  stroke-dasharray: 6 3 !important;
}
@media (prefers-color-scheme: dark) {
  .pele {
    --pele-bg: #1f1f1f;
    --pele-fg: #f5f5f5;
    --pele-muted: #acacac;
    --pele-line: #939393;
    --pele-surface: #121212;
    --pele-surface-alt: #2c2c2c;
    --pele-border: #4e4e4e;
  }
  .pele .blue rect { fill: #1b3857 !important; }
  .pele .orange rect { fill: #573117 !important; }
  .pele .purple rect { fill: #3c2e57 !important; }
  .pele .yellow rect { fill: #573d17 !important; }
  .pele .teal rect { fill: #174641 !important; }
  .pele .tan rect { fill: #3d3127 !important; }
  .pele .pink rect { fill: #57233e !important; }
  .pele .breaks rect {
    stroke: #cf2b35 !important;
  }
  .pele .breaks text {
    fill: #ff6463 !important;
  }
  .pele .mayBreak rect {
    stroke: #d0700f !important;
  }
  .pele .mayBreak text {
    fill: #ffa257 !important;
  }
  .pele .bugPath rect {
    stroke: #116dd2 !important;
  }
}
```
