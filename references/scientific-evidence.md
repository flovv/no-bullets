# Scientific Evidence Behind Visual Storytelling Slides

This reference grounds the `visual-storytelling-pptx` skill in peer-reviewed cognitive science, HCI, neuroscience, and recent arXiv research.

---

## 1. Cognitive Load & Multimedia Learning
- **Mayer's Redundancy & Modality Principles (Mayer & Moreno, 2003; Mayer, 2009):** Spoken narration and on-screen text compete for the same verbal working-memory channel. Dense bullet slides read aloud overload working memory; **visuals + spoken narration** consistently outperform text-heavy slides.
- **Coherence & Spatial Contiguity (Mayer):** Removing irrelevant "seductive details" and placing labels **directly adjacent** to visual elements (instead of in a distant legend) reduces extraneous cognitive load.
- **Audience Gaze Splitting (arXiv:[2611.35758v1](https://arxiv.org/abs/2611.35758v1)):** Eye-tracking across 71 live oral presentations shows audience attention splits sharply when slides visually compete with the speaker.

## 2. Data Visualization Perception, Direct Labeling & Memorability
- **Perceptual Encoding Hierarchy (Cleveland & McGill, 1984):** Position along a common scale (aligned bars, line charts, dot plots) is decoded far more accurately than angles or areas (pie/donut charts).
- **Direct Labeling Wins for Humans and AI (ChatBCG, arXiv:[2407.12875v1](https://arxiv.org/abs/2407.12875v1)):** Multimodal models and human readers alike suffer steep accuracy drops when forced to estimate values from unlabeled axes; direct endpoint and bar-tip labels eliminate estimation errors.
- **Beyond Dogmatic Minimalism — The "Useful Junk" Nuance (Bateman et al., CHI 2010; arXiv:[2009.02634v1](https://arxiv.org/abs/2009.02634v1); arXiv:[2109.10132v3](https://arxiv.org/abs/2109.10132v3)):** Decorative noise (3D bars, heavy grids, moiré patterns) harms comprehension, **but** purposeful, story-aligned editorial imagery boosts long-term recall (2–3 weeks later) without reducing accuracy.
- **Visual Memorability Features (arXiv:[1808.00607v2](https://arxiv.org/abs/1808.00607v2)):** Across 1,142 visualizations, low clutter, distinct focal structure, restrained color count, and human/emotional interest correlate strongly with memorability.

## 3. Neuroscience & Character-Oriented Storytelling
- **Dramatic Arc Neurochemistry (Zak, *Cerebrum*, PMC4445577):** Character-driven narratives with tension and resolution trigger **cortisol** (sustained attention) and **oxytocin** (empathy, trust, and cooperative action). Fact-only decks without a human arc produce weaker behavioral follow-through.
- **Character-Oriented Data Storytelling (arXiv:[2308.07557v1](https://arxiv.org/abs/2308.07557v1)):** Anchoring quantitative evidence around a concrete protagonist (person, patient, customer, or cohort) bridges emotional engagement and analytical rigor.

## 4. Closed-Loop Aesthetic Self-Improvement
- **EvoPresent (arXiv:[2510.05571v2](https://arxiv.org/abs/2510.05571v2)):** Automated slide pipelines face a built-in trade-off between visual aesthetics and content density, and *“there is no way to improve it when you cannot evaluate it right.”* Coupling deck generation with an explicit **aesthetic + structural defect evaluator** (`audit_deck.py` + `visual_critique.py`) enables reliable iterative self-correction.
- **Human-AI Collaboration (arXiv:[2401.14010v4](https://arxiv.org/abs/2401.14010v4); arXiv:[2503.02631v2](https://arxiv.org/abs/2503.02631v2)):** AI excels at visual scaffolding, clean chart rendering, and defect checking while humans steer narrative intent and emotional stakes.
