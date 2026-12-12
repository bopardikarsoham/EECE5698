# Bopardikar: A Union-Find Quantum Error Decoder on the Alveo U280 (Final Report)

EECE 5698, Soham Bopardikar.

**GitHub repository:** https://github.com/bopardikarsoham/EECE5698 (branch `final-report`,
folder `final report/`). All code, inputs, golden outputs, reports and results are there;
the bitstreams are attached to the repository's `final` release (section 7.2).

**Status: done.** Both designs run on the U280 and every planned result is in this report.
Nothing further is planned for the semester; section 6 lists what I would do with more time.

## 1. The problem

A quantum computer protects its data with an error-correcting code. The leading choice,
the **surface code**, measures parity checks on a grid of qubits once per **round**,
about every microsecond. A classical **decoder** reads which checks fired (the
**syndrome**) and infers which errors most likely happened. It has to keep up with the
machine: about **1 µs of decoding per round**, with a bounded worst case, or
unprocessed rounds pile up [2, 3, 4]. The code distance d sets how many errors can be
corrected; a d × d grid measured for d rounds gives a decoding graph of about d³ nodes
(1,320 detectors and 6,718 edges at d = 11).

The most accurate practical decoder, minimum-weight perfect matching (MWPM, PyMatching
[7, 8]), is hard to put in hardware. **Union-find** [5, 6] is almost as accurate and uses
only simple operations (grow clusters, merge them, peel a spanning forest), so it suits
an FPGA.

**Goal.** Build a weighted union-find decoder for the rotated surface code on an AMD
Alveo U280 (Open Cloud Testbed), and measure four things set out in the proposal:

1. **Correct:** the card's output equals a C++ reference decoder, bit for bit, on every shot.
2. **Accurate:** the logical error rate is close to MWPM.
3. **Fast:** latency per round against the 1 µs budget, mean and tail.
4. **Scale:** chip area and clock, and the largest d that fits.

Data come from the Stim simulator [9]: circuit-level noise of strength p on every
operation, d rounds, Z-memory experiments.

## 2. Two designs

**Sequential decoder (v9c, `src/uf_fast.h`, `src/kernel/qec_decoder.cpp`).** One engine
walks the clusters, handling a defect's edges 12 at a time. The graph is **loaded at run
time**, so one bitstream decodes every d up to 17 and any noise model. It went through
nine versions (section 4.1); the final one, v9c, keeps the graph and all per-node and
per-edge state in on-chip RAM, splits the edge frontier into 12 banks so 12 lanes write
in parallel, and returns per-stage loop counters with every prediction, so the time on
the card can be broken down by stage.

**Parallel decoder (`src/par/`).** One processing element per node and per edge, as in
Helios [11, 12] and Collision Clustering [13]. The graph is **wired in at synthesis
time** (`python/gen_par_graph.py`), so each bitstream serves one d and noise rate. Every
node holds its cluster label and labels flood along grown edges; cluster parity is passed
up and down a forest using only neighbour wires; the boundary is split into virtual
nodes so no node has more than 12 inputs. The whole decode is one state machine that
issues one step per clock.

Both designs grow clusters exactly as the C++ reference does, so their clusters are
identical. The parallel design may peel a different spanning forest, which changes a few
predictions but not the accuracy (Table 3).

## 3. How the results were checked

- **Bit-exactness.** Every hardware run compares every prediction with a golden output
  (`expected_pred.bin` from the reference decoder; `par_expected.bin` for the parallel
  design, from `tools/par_model.cpp`). v9c passes all 43 standard cases and all 18
  large ones (d = 13–17) on the card: about 1.9 million shots, none different
  (`results/hw/bit_v6_v9c/`). The parallel bitstreams pass every case they were run on:
  2.2 million shots at d = 3, 5 and 7, p = 0.001 to 0.01 (`results/hw/card_par/`,
  `results/hw/par_d7/`).
- **Time.** For v9c it is the kernel time measured on the card for one call over all shots, divided
  by the number of shots. Per round = per shot / d. The tail (p99.9) is estimated from
  each shot's work counted on the card × the case's measured cycles per unit of work.
  The parallel kernel counts its own state-machine cycles for every shot, so its mean
  and tail are measured directly; its wall time (launch and I/O included) is reported
  as well.
- **Accuracy** is scored on the same shots for every decoder: the fraction of shots whose
  predicted logical flip differs from the true one recorded by Stim.
- **Resources** are from the routed design (Vivado, kernel only), not HLS estimates;
  the HLS estimates were 2.3–4.3× too high.

## 4. Results

### 4.1 Resources (Table 1)

Routed, kernel only. Percentages are of what the U280 platform leaves to user kernels
(1,182,463 LUTs, 2,442,694 registers, 1,819 BRAM of 36 Kb, 960 URAM, 9,020 DSP).
Source: `results/resources_all.csv`.

| Design | Graph | Max d | Clock (MHz) | LUT | LUT as memory | Registers | BRAM (36 Kb) | URAM | DSP | On the card |
|---|---|---|---|---|---|---|---|---|---|---|
| **v9c** | loaded at run time | 11 | 300 (met) | **22,033 (1.9%)** | 2,155 | 18,214 (0.75%) | **208 (11.4%)** | 1 | **6** | yes |
| v9c | loaded at run time | 11 | 348.5 | 21,930 (1.9%) | 2,271 | 19,230 (0.79%) | 208 (11.4%) | 1 | 6 | yes |
| v9c, large limits | loaded at run time | 17 | 223.8 | 22,559 (1.9%) | 1,498 | 18,528 (0.76%) | 691 (38.0%) | 0 | 6 | yes |
| **parallel** (p = 0.003 graph) | wired in | 3 | 300 (met) | 10,437 (0.9%) | 660 | 5,600 (0.23%) | 2 (0.1%) | 0 | 0 | yes |
| **parallel** (p = 0.003 graph) | wired in | 5 | 250 (met) | **52,456 (4.4%)** | 750 | 18,393 (0.75%) | 4 (0.2%) | 0 | **0** | yes |
| **parallel** (p = 0.003 graph) | wired in | 7 | 133.4 (asked 250) | **105,926 (9.0%)** | 969 | 41,529 (1.70%) | 2 (0.1%) | 0 | **0** | yes |
| **parallel**, d = 11 window of 2 rounds | wired in | 11 | 250 (met) | **61,616 (5.2%)** | 873 | 27,174 (1.11%) | 6 (0.3%) | 0 | **0** | yes |

**The two designs run out of different resources.** The sequential decoder is
**BRAM-bound**: LUTs stay at about 22k whatever d is, but BRAM grows with the largest
graph it must hold (208 blocks for d ≤ 11, 691 for d ≤ 17), and the larger memory cost
it its clock (300 → 223.8 MHz). The parallel decoder is **LUT-bound**: its state lives
in registers and its graph is wires, so BRAM stays at 2–4 blocks (only the input and
output buffers) while LUTs grow with the number of edges: about 135 per edge at d = 3,
105 at d = 5, and 68 at d = 7 after the rework of section 5 (68 again for the d = 11
window: 61,616 LUTs for 910 edges).

![Figure 1](figures/fig_resources.png)

*Figure 1. Routed LUTs and BRAM of the final designs (`results/resources_all.csv`).*

**DSPs.** The decoding itself uses none: union-find only adds, compares and follows
pointers, and the parallel design uses 0. v9c's 6 DSPs are three multipliers in its
input/output address arithmetic. They multiply by the number of 32-bit words per shot,
which depends on the graph loaded at run time, so HLS cannot reduce them to shifts
(`mul_25ns_28s_53`, `mul_32s_28s_32`, `mul_7ns_12s_12` in the v9c synthesis report).

### 4.2 Latency against code distance (Table 2)

Mean latency per round in µs, with the estimated p99.9 in brackets. v9c: measured on
the card (300 MHz for d ≤ 11, 223.8 MHz for d ≥ 13; 10,000 or 200,000 shots per case;
`results/hw/bit_v6_v9c/hw_v9c.csv`, `hw_v9c_big.csv`). Parallel: d = 3, 5 and 7 are
measured on the card (100,000 shots each, 0 mismatches; the kernel counts its own
state-machine steps for every shot, so the p99.9 is measured, not estimated;
`results/hw/card_par/`, `results/hw/par_d7/`). At d = 3 and 5 one step is one clock. The
d = 7 design is built without pipelining its state machine (`-DPAR_NOPIPE`), so one step
takes 2–3 clocks (HLS schedule); its mean is therefore given as the measured wall time
per shot (1.9408 µs, kernel launch and I/O included), an upper bound, and its p99.9 as the
range for 2–3 clocks per step. d = 9: steps from the generated design (g++,
100,000 shots, 0 mismatches) assuming one step per clock at 250 MHz, which d = 7 shows is
optimistic for the larger designs. d = 11: measured on the card with a **sliding window**
[4] of 2 rounds per decode (240 detectors, 910 edges; 100,000 windows, 0 mismatches against
the C++ reference on the same window graph, 250 MHz met; `results/hw/par_d11r2/`). Its mean
is the wall time per window (0.7348 µs, launch and I/O included) divided by 2 rounds; its
p99.9 is the range for 2–3 clocks per step (286 steps). It decodes a different, smaller
problem than the whole-block rows above, so it is not directly comparable to them.

| d | v9c, p = 0.001 | v9c, p = 0.003 | Parallel, p = 0.003 | Parallel vs v9c, p = 0.003 |
|---|---|---|---|---|
| 3 | 0.07 (1.27) | 0.14 (1.56) | **0.012 (0.10)**, card, 300 MHz | 11.5× |
| 5 | 0.15 (1.46) | 0.37 (2.19) | **0.037 (0.20)**, card, 250 MHz | 10× |
| 7 | 0.28 (1.52) | 0.76 (2.89) | **≤ 0.28 (0.82–1.22)**, card, 133.4 MHz | ≥ 2.7× |
| 9 | 0.46 (1.87) | 1.26 (3.66) | 0.067 (151.9 steps, simulation, 250 MHz assumed) | (~19×) |
| 11 | **0.68 (1.89)** | 1.90 (4.59) | **≤ 0.37 (1.14–1.72)**, card, 2-round window, 250 MHz (whole block: too large for HLS as written) | (≥ 5×, different method) |
| 13 | 1.30 (2.91) | 3.68 (7.58) | — | |
| 15 | 1.74 (3.32) | 4.90 (9.20) | — | |
| 17 | 2.19 (3.82) | 6.35 (10.57) | — | |

![Figure 2](figures/fig_latency_d.png)

*Figure 2. Mean latency per round against d. v9c is measured on the card (300 MHz up to
d = 11, 223.8 MHz from d = 13, which causes the step there). Parallel design: measured on
the card at d = 3, 5 and 7 (d = 7: wall time per shot including kernel launch and I/O);
diamond: d = 11 decoded 2 rounds at a time, wall time per round.*

What it shows:

- **v9c meets the 1 µs/round budget on the mean up to d = 11 at p = 0.001** (0.68 µs)
  **but not in the tail** (about 1.9 µs at p99.9), and its time per shot grows about as
  d³: it handles defects and edges one at a time, and both grow with the size of the
  graph.
- **The parallel design is 10–12× faster on the card at d = 3 and 5, and at least 2.7×
  at d = 7.** In steps it scales well (about d² per shot, against d³ for v9c), but at
  d = 7 each step costs 2–3 clocks and the routed clock fell to 133.4 MHz, so the measured
  gap narrowed instead of widening. Its mean stays well under the budget at every d
  measured (at most 0.28 µs per round at d = 7, all I/O included); its d = 7 p99.9 is
  0.82–1.22 µs per round, around the budget.
- **d = 11 runs on the card when decoded 2 rounds at a time.** The whole d = 11 block is
  too large for HLS as written, but a 2-round window (240 detectors, 910 edges) builds,
  meets 250 MHz, uses 5.2% of the LUTs and decodes at 0.37 µs per round on the mean, I/O
  included, with 0 mismatches in 100,000 windows. Its p99.9 (1.14–1.72 µs per round) is
  just over the budget. Only each window is checked; combining windows over a long run
  (with a buffer region, as in [4]) and its effect on accuracy were not tested.
- The v9c numbers include reading the shots from memory and writing the results; the
  parallel numbers count the decoder's state machine only. With I/O and the kernel
  launch included, the parallel d = 5 bitstream decodes 100,000 shots in 23.3 ms on the
  card, 0.233 µs per shot (0.047 µs per round), still 8× faster than v9c's 1.86 µs.
- **The parallel design meets the budget in the tail as well:** at d = 5, p = 0.003 its
  measured p99.9 is 0.20 µs per round and its worst shot of 100,000 took 471 cycles
  (0.38 µs per round), where v9c's p99.9 is 2.19 µs. A second run of 1,000,000 new
  shots gave the same numbers (mean 46.69 cycles, p99.9 252, worst 502, 0 mismatches).
- **Across noise rates** (the same d = 5 bitstream on shots at other p; the graph is the
  same, only its weights were set for p = 0.003; 100,000 shots each, 0 mismatches): mean
  0.014, 0.037, 0.059 and 0.108 µs per round at p = 0.001, 0.003, 0.005 and 0.01, about
  10× faster than v9c at every p. Even at p = 0.01, ten times the noise of a good
  machine, the slowest of 100,000 shots took 0.50 µs per round. The d = 3 bitstream
  behaves the same way: 10–15× faster than v9c on the mean and 12–19× on the p99.9 at
  every p (`results/hw/card_par/par_card_summary.csv`).

**Where v9c's time goes** (d = 11, p = 0.001, counted on the card): of 2,241 measured
cycles per shot, the decoder loops account for 1,883 (84%). The largest stage is the
peeling search, 473 cycles (25%), whose initiation interval of 6 comes from a real
dependence: a node put on the queue in one step can be taken off in the next.

**From v1 to v9c** (d = 11, p = 0.001, same card and clock): 2,499 µs per shot for the
first direct HLS port, 7.47 µs for v9c, a **334× speed-up** from restructuring control
flow and memory (work proportional to the shot instead of the graph, pipelining every
loop to one iteration per clock, 12 parallel lanes with banked memories). Figure 3 shows
the steps.

![Figure 3](figures/fig_versions.png)

*Figure 3. Measured µs per shot on the U280, d = 11, p = 0.001, 300 MHz
(`results/hw/hw_sweep*.csv`, `results/hw/bit_v6_v9c/hw_v9c.csv`).*

### 4.3 Accuracy (Table 3)

Logical error rate, 1,000,000 shots per point (`results/sweep_1m.csv`), and the parallel
design against the sequential reference on the same shots.

| d | p | Union-find | MWPM (PyMatching) | Union-find / MWPM | Parallel vs reference (errors, same shots) |
|---|---|---|---|---|---|
| 5 | 0.003 | 0.364% | 0.334% | 1.09 | 3,661 vs 3,629 (1M shots, on the card) |
| 7 | 0.003 | 0.165% | 0.148% | 1.11 | 153 vs 155 (100k shots) |
| 9 | 0.003 | 0.071% | 0.060% | 1.18 | |
| 11 | 0.003 | 0.025% | 0.021% | 1.19 | 23 vs 25 (100k shots) |
| 5 | 0.005 | 1.51% | 1.40% | 1.08 | |
| 11 | 0.005 | 0.559% | 0.443% | 1.26 | |

Union-find makes 8–26% more logical errors than exact matching, and the gap widens
slowly with d. Errors fall as d grows at both p, so the decoder is below threshold
there. The parallel design's choice of spanning forest does not change the accuracy.

### 4.4 Against published FPGA decoders (Table 4)

| Decoder | Algorithm | Graph | d | Latency per round | LUTs | Clock |
|---|---|---|---|---|---|---|
| **This work, v9c** (card) | union-find, sequential | loaded at run time | 11 | 0.49 µs (cc noise) | 22,033 | 300 MHz |
| **This work, parallel** | union-find, one unit per node/edge | wired in | 5 | 0.037 µs mean, 0.20 µs p99.9 (card) | 52,456 | 250 MHz |
| Collision Clustering [13] | union-find variant | wired in | 11 | 0.11 µs | 4,600 | 401–449 MHz |
| Helios [12] | union-find, one unit per node/edge | wired in | 17 | 0.024 µs | 340,084 (d = 13) | — |
| Micro Blossom [14] | MWPM, FPGA + ARM core | wired in | 13 | 0.8 µs per block | 553,000 | 62 MHz |

"cc noise" approximates Collision Clustering's milder noise model (two-qubit gates and
measurements at p = 0.001, other operations at p/10; `python/gen_data.py --noise cc`).
Published numbers are from each paper and use their own conditions, so this table
compares orders of magnitude, not exact ratios.

The sequential decoder is 3–4.5× slower than Collision Clustering but is the only
design here that decodes every d and noise model with one bitstream. The parallel
design reaches the speed class of Helios and Collision Clustering, at a higher LUT cost
per edge than Helios (52k at d = 5 against Helios's 11k).

### 4.5 Totals on the card, and a CPU comparison

**Totals.** Over the whole project the card decoded about 10.2 million shots in 372
runs, about 1 GB of input (one bit per detector), in about 8 minutes of kernel time;
every run matched its reference with 0 mismatches. The final designs alone: v9c 1.92
million shots (d = 3 to 17) and the parallel design 2.4 million (d = 3, 5, 7 and the
d = 11 window), about 0.5 GB in 44 s.

**Against a CPU** (Apple M3 laptop, one core, p = 0.003, 100,000 shots;
`results/cpu_compare_m3.txt`). Mean µs per shot:

| d | My decoder, CPU | PyMatching [7], CPU (batch) | v9c, card | Parallel, card (incl. I/O) |
|---|---|---|---|---|
| 5 | 1.957 (p99.9 19.5) | 0.805 | 1.860 | **0.233** (p99.9 1.0) |
| 7 | 7.331 (p99.9 50.1) | 2.623 | 5.303 | **1.941** |
| 11 | 49.2 | 12.455 (1.13 per round) | 20.9 (1.90 per round) | **0.37 per round** (2-round window) |

The one-worker design is only about as fast as the same algorithm on a 4 GHz CPU core;
the gain comes from the parallel design: 8× faster than the CPU running the same decoder
at d = 5 on the mean and 19× on the p99.9, and faster than PyMatching at every size
measured. A faster CPU or more cores raise throughput, not the latency of one decode;
hand-written FPGA designs ([12], [13]) are about 10× faster than these HLS designs, so a
best-against-best comparison would widen the gap rather than close it.

## 5. What limits each design

1. **Sequential: one dependence in the peeling search** (25% of cycles, II = 6), and
   per-shot work that grows as d³. Further speed needs several trees peeled at once.
2. **Sequential: BRAM sets the clock at large d.** The d ≤ 17 build needs 38% of BRAM and
   loses 25% of its clock.
3. **Parallel: chip-wide reductions set the clock.** At d = 5 every failing path ran
   through one global "did any node join this level?" OR (9 logic levels, 84% of the
   delay in routing). Registering it costs one cycle per forest and raised the clock
   from 213.7 to 250 MHz at d = 5 (300 → 346.5 MHz at d = 3).
4. **Parallel: wiring, then HLS, limit the size.** The first d = 7 design ran HLS out of
   memory (79 GB) until the generated graph was split into 16 slice modules (24 GB). It then
   used about 16% of the chip's LUTs but was packed into one of the three dies at 61% and
   could not be routed (congestion level 7) under any strategy tried. The cause was
   chip-wide signals: a global minimum over all 1,558 edges every growth step, and the
   central state machine's controls. Two changes, both bit-exact in simulation at
   d = 3, 5, 7 and 11, fixed it: **unit-step growth** (every cluster grows one unit per step,
   removing the global minimum; steps per shot at d = 7 fell from 104.2 to 94.5) and
   **narrow labels** (9 bits instead of 16 at d = 7). HLS estimates fell by about a third
   (d = 7: 841,222 → 477,475 LUTs), and the design routed: 105,926 LUTs (68 per edge),
   0 wrong answers in 100,000 shots on the card. The cost is speed: timing closed only at
   133.4 MHz; the placed design (decoder plus platform shell) uses 12,351 die-to-die wires. At d = 11 the generated
   code still defeats HLS (more than seven hours without finishing), although it passes in
   g++. Decoding d = 11 a window of 2 rounds at a time avoids this: 910 edges instead of
   6,718, it builds, meets 250 MHz in 61,616 LUTs and runs on the card with 0 mismatches. A 3-round window (360 detectors, 1,598 edges) passed in simulation but failed routing
   under both link strategies tried (conflicted nets after about 6 hours;
   `results/hw/par_d11r3_fail/`), so the window size is itself limited by wiring.
5. **HLS estimates are not a guide for these designs**: routed LUTs were 2.3–4.5× lower than
   estimated (d = 7: 477,475 estimated, 105,926 routed), and the routed clocks differed from
   the estimates in both directions (d = 7: 228.6 MHz estimated, 133.4 MHz routed).

## 6. Conclusions

- Two union-find surface-code decoders run on the U280 and match their references bit
  for bit: the sequential one on about 1.9 million shots for d = 3 to 17, the parallel
  one on 2.4 million shots for d = 3, 5, 7 and d = 11 decoded 2 rounds at a time.
- The sequential design, sped up 334× over a direct HLS port, meets the 1 µs/round
  budget on the mean up to d = 11 at p = 0.001, in under 2% of the chip's LUTs, but not
  in the tail, and its d³ growth rules it out for larger codes.
- A parallel design with one unit per node and edge is **10× faster than v9c on the card**
  at d = 5, at every noise rate tested (p = 0.001 to 0.01), and **meets the 1 µs/round
  budget even on its slowest shot** (0.50 µs per round at p = 0.01). At d = 7 it runs on
  the card with 0 wrong answers, at most 0.28 µs per round on the mean, at least 2.7×
  faster than v9c. The costs are a fixed graph and LUTs that grow with the code, and
  **its limits are wiring, not logic**: chip-wide signals set the clock at d = 5 and
  blocked routing at d = 7 until removed, and the routed d = 7 design reached only
  133.4 MHz. Decoding d = 11 in 2-round windows instead runs at 250 MHz in 5.2% of the
  LUTs, at 0.37 µs per round on the mean, about 3× faster than PyMatching on a laptop core.
- The card numbers are measured, not modelled, including the parallel design's tail:
  its kernel counts its own cycles for every shot.
- Union-find costs 8–26% more logical errors than exact matching.

**Future work.** Joining the d = 11 windows over long runs with a buffer region [4] and
measuring the accuracy cost; a per-node module instantiated in a loop instead of generated straight-
line code, so HLS can build d ≥ 11; a tiled parallel design for d = 17; several shots in
flight for throughput; and an on-chip sequential unit next to the parallel one to reach
MWPM accuracy without a CPU, as Micro Blossom does with an ARM core.

## 7. Input, output and how to run

### 7.1 Tools and settings

| Item | Value |
|---|---|
| FPGA board | AMD Alveo U280, Open Cloud Testbed (CloudLab) [16] |
| Platform | `xilinx_u280_gen3x16_xdma_1_202211_1` (part `xcu280-fsvh2892-2L-e`) |
| Hardware tools | Vitis HLS and Vitis (`v++`) 2023.1; XRT 2.15 on the FPGA node |
| Clocks | v9c: 300 MHz (d ≤ 11), 223.8 MHz (d ≤ 17 build). Parallel: d = 3 300 MHz, d = 5 250 MHz, d = 7 133.4 MHz (asked 250, lowered by `v++`), d = 11 window 250 MHz |
| Kernels | `qec_decoder` (`src/kernel/qec_decoder.cpp`, v9c) and `par_decoder` (`src/par/par_decoder.cpp`, parallel) |
| Software | g++ or clang (C++17); Python 3.10+ with `requirements.txt` (Stim 1.16, PyMatching 2.4, NumPy, Matplotlib) |

### 7.2 Inputs, golden outputs and bitstreams

- **Inputs and golden outputs** are in the repository (all small):
  `tests/cases/` (sequential design) and `tests/par_cases/` (parallel design:
  `surf_z_d5_p0.003_n100000`, `surf_z_d7_p0.003_n100000` and the d = 11 window
  `surf_z_d11r2_p0.003_n100000`). Link:
  https://github.com/bopardikarsoham/EECE5698/tree/final-report/final%20report/tests
- Each case is a directory: `graph.txt` (the decoding graph: one line per edge with its
  two detectors, weight and whether it flips the logical bit), `dets.bin` (the shots,
  one bit per detector), `obs.bin` (the true logical flips), `pymatching_pred.bin`,
  `meta.json` (code, d, rounds, p, seed, sizes), and the golden outputs
  `expected_pred.bin` / `sw_pred.bin` (reference decoder) and `par_expected.bin`
  (parallel design). Larger cases (up to 1,000,000 shots) are regenerated with
  `python/gen_data.py` (section 7.6); the seed is fixed (5698), so they are identical.
- **Output.** The card writes one predicted logical flip per shot (plus per-stage
  counters for v9c and a step count per shot for the parallel design). The host compares
  every prediction with the golden output and prints `PASS` only if all of them match.
- **Bitstreams** (`.xclbin`, about 50 MB each, too large for the repository): the
  repository's `final` release,
  https://github.com/bopardikarsoham/EECE5698/releases/tag/final
  (`v9c_bit.xclbin` sequential d ≤ 11, `v9c_big.xclbin` sequential d ≤ 17,
  `par_d3p003.xclbin`, `par_d5c250.xclbin`, `opt_d7.xclbin` and `d11r2.xclbin` parallel).
  They can also be rebuilt with the commands below.

### 7.3 Software check (any machine, about 1 minute)

```bash
make check_all      # reference decoder vs golden outputs:  check_all: 4 / 4 cases PASS
make kernel_csim    # the v9c kernel source compiled with g++:  kernel_tb: 4 / 4 cases PASS
```

### 7.4 Sequential design (v9c): bitstream and card run

```bash
source /fpga/Xilinx/Vitis/2023.1/settings64.sh                     # build VM, about 2 hours
bash hls/hw_session.sh bitstream v9c src/uf_fast.h 300              # build/qec_decoder.xclbin
source /opt/xilinx/xrt/setup.sh                                     # FPGA node
make host
./build/host build/qec_decoder.xclbin tests/cases/surf_z_d3_p0.01_n100000 work.csv
```

The last line of the output must be `PASS: FPGA output vs golden`. All cases with a
summary: `bash hls/hw_session.sh run build/qec_decoder.xclbin v9c data/sweep/*`, then
`python3 python/hw_summary.py results/hw_v9c.log results/work_v9c results/hw_v9c.csv`.
For d = 13 to 17 add `KDEFS="UF_MAX_DET=5120 UF_MAX_EDGES=28672"` before the bitstream
command.

### 7.5 Parallel design: d = 7 and d = 11 (2 rounds per decode)

The graph is wired into the hardware, so each bitstream is built for one case.

```bash
C=tests/par_cases/surf_z_d7_p0.003_n100000       # or tests/par_cases/surf_z_d11r2_p0.003_n100000
# 1. golden output for the parallel design (any machine)
make golden && g++ -std=c++17 -O2 -DUF_MAX_DET=5120 -DUF_MAX_EDGES=28672 tools/par_model.cpp -o build/sw/par_model
./build/sw/par_model --split-boundary 8 --write-par-expected $C   # writes $C/par_expected.bin (already in the repo)
# 2. bitstream (build machine with Vitis 2023.1; d = 7: about 9 hours and 24 GB RAM, d = 11 window: about 3.5 hours)
source /fpga/Xilinx/Vitis/2023.1/settings64.sh
bash hls/build_par_final.sh $C opt_d7            # build/opt_d7.xclbin (name it d11r2 for the d = 11 case)
# 3. run on the card (FPGA node)
source /opt/xilinx/xrt/setup.sh
g++ -std=c++17 -O2 -I/opt/xilinx/xrt/include src/host/par_host.cpp -o build/par_host -L/opt/xilinx/xrt/lib -lxrt_coreutil -lpthread
./build/par_host build/opt_d7.xclbin $C 133.4    # the third argument is the clock in MHz (250 for d11r2)
```

`build_par_final.sh` generates `src/par/par_graph.h` (`python/gen_par_graph.py --modules
--chunks 16 --narrow --split-boundary 8`), runs Vitis HLS with `-D PAR_FUSED -D
PAR_NOPIPE -D PAR_UNIT` at 250 MHz and links with `v++`. Expected output of the card run:

```
tests/par_cases/surf_z_d7_p0.003_n100000: 100000 shots, 0 mismatches, 0 not OK
state-machine cycles per shot: mean 94.49, p99 266, p99.9 381, max 645
wall time ... us for the run: 1.9408 us per shot (throughput, includes launch and I/O)
PASS
```

(d = 11 window: mean 67.70, p99.9 286, 0.7348 µs per decode.) The step counts are
exact; the µs-per-shot figures vary by a few percent between runs. The d = 3 and d = 5
bitstreams use `hls/build_par_hw.sh` with the default graph options, as in Update 2. The
kernel source can also be checked in g++ against `par_expected.bin` on every shot with
`src/par/par_tb.cpp` (add `-I$XILINX_HLS/include`, since the narrow labels use
`ap_uint`).

### 7.6 Data, accuracy and CPU comparison (Python and g++)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python python/gen_data.py --code surf_z --d 11 --rounds 2 --p 0.003 --shots 100000 --out data/surf_z_d11r2_p0.003_n100000
.venv/bin/python python/sweep.py --codes surf_z --ds 5 7 9 11 --ps 0.003 0.005 --shots 1000000 --out results/sweep_1m.csv
make build/sw/kernel_tb && ./build/sw/kernel_tb --time --per-shot 100000 tests/par_cases/surf_z_d7_p0.003_n100000
.venv/bin/python python/plot_final.py                # figures in final/figures/
```

The CPU numbers in section 4.5 come from the last g++ command (Apple M3, one core) and
PyMatching's `decode_batch`; they are listed in `results/cpu_compare_m3.txt`.

## 8. Code not written by me

All decoder, kernel, host, testbench and analysis code was written for this project.
External tools and libraries, unmodified: Stim [9], PyMatching [7, 8], NumPy and
Matplotlib, AMD Vitis HLS / Vitis 2023.1 and XRT 2.15 (the host follows the standard XRT
native-API pattern), and the U280 platform `xilinx_u280_gen3x16_xdma_1_202211_1`.

## 9. Use of AI

I used Claude in the final project. It helped me with setup, debugging, explaining
concepts and checking my work. I planned the designs, wrote the observations, and
decided what to try.

## 10. References

[1] A. G. Fowler, M. Mariantoni, J. M. Martinis, A. N. Cleland, "Surface codes: Towards practical large-scale quantum computation," *Phys. Rev. A* 86, 032324 (2012).
[2] B. M. Terhal, "Quantum error correction for quantum memories," *Rev. Mod. Phys.* 87, 307 (2015).
[3] F. Battistel et al., "Real-time decoding for fault-tolerant quantum computing: progress, challenges and outlook," *Nano Futures* 7, 032003 (2023), arXiv:2303.00054.
[4] L. Skoric, D. E. Browne, K. M. Barnes, N. I. Gillespie, E. T. Campbell, "Parallel window decoding enables scalable fault tolerant quantum computation," *Nature Communications* 14, 7040 (2023).
[5] N. Delfosse, N. H. Nickerson, "Almost-linear time decoding algorithm for topological codes," *Quantum* 5, 595 (2021), arXiv:1709.06218.
[6] S. Huang, M. Newman, K. R. Brown, "Fault-tolerant weighted union-find decoding on the toric code," *Phys. Rev. A* 102, 012419 (2020).
[7] O. Higgott, "PyMatching: A Python package for decoding quantum codes with minimum-weight perfect matching," arXiv:2105.13082 (2021).
[8] O. Higgott, C. Gidney, "Sparse blossom: correcting a million errors per core second with minimum-weight matching," *Quantum* 9, 1600 (2025), arXiv:2303.15933.
[9] C. Gidney, "Stim: A fast stabilizer circuit simulator," *Quantum* 5, 497 (2021), arXiv:2103.02202.
[10] P. Das et al., "AFS: Accurate, fast, and scalable error-decoding for fault-tolerant quantum computers," *HPCA* (2022), pp. 259–273.
[11] N. Liyanage, Y. Wu, A. Deters, L. Zhong, "Scalable quantum error correction for surface codes using FPGA," *IEEE QCE* (2023), pp. 916–927.
[12] N. Liyanage, Y. Wu, S. Tagare, L. Zhong, "FPGA-based distributed union-find decoder for surface codes," *IEEE Trans. Quantum Eng.* 5 (2024).
[13] B. Barber et al., "A real-time, scalable, fast and resource-efficient decoder for a quantum computer," *Nature Electronics* 8, 84 (2025).
[14] Y. Wu, N. Liyanage, L. Zhong, "Micro Blossom: Accelerated minimum-weight perfect matching decoding for quantum error correction," *ASPLOS* (2025), pp. 639–654.
[15] AMD, *Vitis High-Level Synthesis User Guide* (UG1399), v2023.1. [Online]. Available: https://docs.amd.com/r/2023.1-English/ug1399-vitis-hls (accessed Dec. 7, 2026).
[16] Open Cloud Testbed (OCT), hosted on CloudLab. [Online]. Available: https://www.cloudlab.us (accessed Dec. 7, 2026).
