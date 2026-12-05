# Edward Tufte Guidelines for Data Visualization on Slides

Synthesized from *The Visual Display of Quantitative Information*, *Envisioning Information*, *Beautiful Evidence*, and *The Cognitive Style of PowerPoint*.

---

## 1. Maximize the Data-Ink Ratio

$$\text{Data-Ink Ratio} = \frac{\text{Ink devoted to non-redundant data}}{\text{Total ink used in the graphic}}$$

Every pixel on a chart must earn its place. Start from a blank canvas and add *only* what helps the viewer see the truth:

- **Erase non-data ink:** Remove chart boxes/borders, top and right spines, heavy background fills, thick gridlines, drop shadows, and decorative icons.
- **Erase redundant data ink:** Never show both a y-axis tick scale *and* data labels on every bar—pick direct data labels and drop the redundant y-axis entirely.
- **Direct labeling over legends:** Place series names directly at the end of lines or next to bars. Legends force the eye to ping-pong back and forth between the key and the data.

---

## 2. Eliminate Chartjunk

Tufte identified three enemies of visual clarity:
1. **Unintentional optical art** (moiré patterns, cross-hatching, vibrating stripes).
2. **The Grid** (heavy dark gridlines that imprison the data). If reference lines are needed at all, make them whisper-light (`#E5E7EB`, 0.5 pt).
3. **The Duck** (self-promoting decoration—3D bars, glossy gradients, clipart icons stretched into bars, exploding pie slices).

### Hard Bans
- **No 3D charts** of any kind.
- **No pie charts or donut charts** (area and angle are perceptually inaccurate; use sorted horizontal bar charts, slopegraphs, or a single bold proportion callout instead).
- **No dual-axis charts** that distort correlation.

---

## 3. Six Principles of Graphical Integrity

1. **Proportionality:** Physical visual size must be directly proportional to the numerical quantity (bar charts MUST start at zero; never truncate bar baselines).
2. **Lie Factor $\approx 1.0$:**
   $$\text{Lie Factor} = \frac{\text{Size of effect shown in graphic}}{\text{Size of effect in data}}$$
   Keep Lie Factor between `0.95` and `1.05`.
3. **Clear, thorough, direct labeling:** Annotate the key inflection point directly on the chart (*"Pricing simplified -> +41% conversion"*).
4. **Show data variation, not design variation:** Keep scales, typography, and colors consistent across charts.
5. **Standardize units over time:** Use inflation-adjusted dollars, per-capita rates, or indexed baselines when comparing across time or unequal groups.
6. **Never quote data out of context:** Always include units, timeframe, and a subtle source footnote (`8–10 pt`, muted gray).

---

## 4. High-Signal Tufte Chart Patterns for Slides

| Pattern | When to Use | Why It Works on Slides |
|---|---|---|
| **Direct-Labeled Line Chart** | Trends over time (1–4 series) | Gray out context series; highlight the hero series in 1 accent color with endpoint values and 1 narrative annotation. |
| **Sorted Horizontal Bar Chart** | Comparing categories / rankings | Easy horizontal reading, direct value labels at bar tips, zero y-axis clutter, highlight the focal bar. |
| **Slopegraph** | Before vs. After across 3–8 items | Instantly shows both rank changes and magnitude shifts in two columns—pure data, zero axes. |
| **Small Multiples** | Comparing 4–9 segments over the same time/scale | Identical axes and scale across a clean grid let the audience spot outliers and patterns in 2 seconds without spaghetti lines. |
| **Sparklines** | Compact KPI tables or metric strips | Word-sized, axis-free trend lines inline with headline numbers—high information density without visual noise. |
| **Range-Frame Scatterplot** (`scatter`) | Correlation, trade-offs, or outliers across 2 variables | Axes trimmed strictly to `[min, max]` encode range directly into the frame; direct labels call out key outliers. |
| **Dumbbell / Gap Chart** (`dumbbell`) | Before vs. After or Target vs. Actual across 5–10 items | Higher data-ink ratio than grouped bars—two clean dots + hairline + direct delta column. |
| **Waterfall / Bridge** (`waterfall`) | Explaining how A became B (revenue/cost/margin bridge) | Floating bars + whisper-thin connectors show drivers cleanly without cluttered stacked bars. |
| **Bullet Graph** (`bullet`) | Actual vs. Target across performance bands | Stephen Few's Tufte-aligned replacement for gauges and speedometers. |

---

## 5. Grayscale by Default, Color for Meaning

- Render baseline/context data in calm neutral grays (`#9CA3AF`, `#D1D5DB`).
- Reserve **one intentional accent color** (e.g., terracotta `#C84B31`, deep indigo `#2563EB`, or forest `#1B6B50`) strictly for the data point, line, or bar that carries the story's insight.
- Use pre-attentive contrast so the viewer understands the chart's takeaway in **under 3 seconds**.

---

## 6. The Tufte Test (Pre-Export Checklist)

Before finalizing any data slide, ask:
1. **Data-Ink:** Can I erase any line, box, grid, or label without losing meaning? If yes, erase it.
2. **Integrity:** Does the visual magnitude match the numerical magnitude (Lie Factor $\approx 1.0$)?
3. **Directness:** Can the audience read every series without hunting for a separate legend?
4. **Annotation:** Does a concise callout explain *why* the key peak, drop, or gap matters?
5. **Context:** Are units, time range, and data source cleanly stated?
