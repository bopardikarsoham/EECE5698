# Bopardikar: A Union-Find Quantum Error Decoder on the Alveo U280 (Final Report)

EECE 5698, Soham Bopardikar.

**GitHub repository:** https://github.com/bopardikarsoham/EECE5698 (branch `final-report`,
folder `final report/`). All code, inputs, golden outputs, reports and results are there;
the bitstreams are in the folder's `bitstreams/` subfolder:
https://github.com/bopardikarsoham/EECE5698/tree/final-report/final%20report/bitstreams. Step-by-step commands are in
the folder's `README.md`.

**Slides:** `Bopardikar_Final_Presentation.pptx` in the same folder,
https://github.com/bopardikarsoham/EECE5698/blob/final-report/final%20report/Bopardikar_Final_Presentation.pptx.
The talk follows this report in short form: background for non-specialists, the two
designs, results (correctness, speed, a CPU comparison, chip area, d = 11), lessons and
future work; its backup slides hold the d = 7 build story, accuracy and the comparison
with published decoders. All numbers in the slides come from this report.

**Status: done.** Both designs run on the U280 and every planned result is in this report.
The demo was held on December 18; section 8 lists what I would do with more time.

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

### 2.1 Sequential decoder

**Sequential decoder (v9c, `src/uf_fast.h`, `src/kernel/qec_decoder.cpp`).** One engine
walks the clusters, handling a defect's edges 12 at a time. The graph is **loaded at run
time**, so one bitstream decodes every d up to 17 and any noise model. It went through
nine versions (sections 4.2 and 5.1); the final one, v9c, keeps the graph and all per-node and
per-edge state in on-chip RAM, splits the edge frontier into 12 banks so 12 lanes write
in parallel, and returns per-stage loop counters with every prediction, so the time on
the card can be broken down by stage.

### 2.2 Parallel decoder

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

**The algorithm, in pseudo-code** (both designs compute this; they differ in how):

```
clusters = one per fired check (defect)
while some cluster has odd parity:            # odd = unmatched defect inside
    grow every odd cluster by one unit along its boundary edges
    merge clusters joined by a fully grown edge   (union-find: union by size, path compression)
peel: build a spanning forest of each cluster, then walk it leaves-first,
      flipping an edge whenever the node below it is still unmatched
prediction = parity of flipped edges that cross the logical operator
```

The sequential design runs this loop over lists of defects and edges; the parallel design
gives every node and edge its own small circuit, so a whole growth step, merge or peel
level happens in one or a few clock cycles for the whole graph at once.

### 2.3 What exactly is parallel in the parallel design, and what it buys

The sequential design is one engine that walks through the work item by item, like one
clerk going down a list. The parallel design builds a small circuit for every node
(check) and every edge of the decoding graph and lets all of them act in the same clock
cycle, like every cell of a spreadsheet updating at once. Each circuit only talks to its
direct neighbours over wires. Stage by stage:

| Stage | Sequential v9c: one engine | Parallel: one unit per node and edge | Parallel cost |
|---|---|---|---|
| Grow | Visits every boundary edge of every odd cluster, 12 edges per clock | Every edge unit checks whether an end belongs to an odd cluster and grows its own counter, all at once | 1 step per growth round, however many clusters there are |
| Merge (which cluster is each node in?) | Union-find data structure: find and union one edge at a time, following pointers in on-chip RAM | Every node keeps a cluster label and copies the smallest label among its neighbours across fully grown edges, so labels flood through each cluster | Steps = the widest cluster's diameter, all clusters at once |
| Parity (is a cluster still odd?) | Counted at each cluster's root | Passed up a spanning forest along the wires, one level per step | Steps = forest depth |
| Peel (which edges to flip) | A search queue, node by node (the largest stage, 25% of v9c's cycles, section 4.2) | Every node at the same depth of the forest decides at once | Steps = forest depth |

**What it buys** (p = 0.003, measured on the card):

| d | v9c, cycles per shot (incl. I/O, 300 MHz) | Parallel, steps per shot (decoder only) | Time per round, v9c → parallel |
|---|---|---|---|
| 3 | 126 | 10.9 | 0.14 → 0.012 µs |
| 5 | 558 | 46.7 | 0.37 → 0.037 µs |
| 7 | 1,591 | 94.5 | 0.76 → ≤ 0.28 µs (incl. I/O; 2–3 clocks per step at 133 MHz) |

- **Speed:** about 10× at d = 3 and 5. The sequential engine's work grows with the number
  of defects and edges it must visit, about d³; the parallel design's steps grow only
  with the size of the largest cluster, about d².
- **Worst case:** a shot with many errors makes the sequential engine visit more items,
  but in the parallel design all clusters grow at the same time, so the slowest shots
  stay short: at d = 5 the slowest 1 in 1,000 shots takes 0.20 µs per round against
  2.19 µs for v9c. This matters most, because a late answer stalls the quantum computer.
- **Cost:** the hardware grows with the graph (about 68 LUTs per edge), the graph is
  wired in so each bitstream serves one code, and the few signals that still reach every
  unit (the central state machine's controls, "is any cluster still odd?") are long
  chip-wide wires that limited the clock and, at d = 7, the routing (section 6).

### 2.4 What runs in hardware and what in software

| Step | Where | What |
|---|---|---|
| Test data | Software (Python), once | Stim [9] simulates the circuit and 100,000 to 1,000,000 shots with their true answers; PyMatching [7, 17] gives the accuracy baseline |
| Golden outputs | Software (C++), once | My reference union-find decoder (`src/uf_core.h`); `tools/par_model.cpp` for the parallel design's forest |
| Host | Software (C++, XRT [19]) on the FPGA node's CPU | Loads graph and shots into card memory, starts the kernel, reads the predictions back, compares every one |
| Decoder | **Hardware** (U280) | The decoder kernel compiled by Vitis HLS; returns one predicted logical flip per shot plus its own cycle or stage counts |

Only the decoder is in hardware: it is the part that must keep up with the 1 µs rounds,
worst case included. Simulation, golden outputs and checking run once per case and have
no deadline, so they stay in software.

### 2.5 Baselines

| Baseline | What it is | Used for |
|---|---|---|
| CPU, same algorithm | My C++ union-find decoder (the v9c source) on one core of an Apple M3 laptop | Hardware vs software speed (section 4.5) |
| CPU, best public decoder | PyMatching 2 [7, 8] (exact matching), same machine | Speed (4.5) and accuracy (4.3) |
| v1 | The reference decoder ported to HLS unchanged: 2,499 µs per shot at d = 11, p = 0.001 on the card | What the sequential optimizations gained (334×, section 4.2) |
| v9c | The final sequential design | Baseline for the parallel design (Table 2) |
| Published FPGA decoders | Helios [12], Collision Clustering [13], Micro Blossom [14] | Context (section 4.4) |

## 3. How the code was tested, and the experimental setup

- **Bit-exactness.** Every hardware run compares every prediction with a golden output
  (`expected_pred.bin` from the reference decoder; `par_expected.bin` for the parallel
  design, from `tools/par_model.cpp`). v9c passes all 43 standard cases and all 18
  large ones (d = 13–17) on the card: about 1.9 million shots, none different
  (`results/hw/bit_v6_v9c/`). The parallel bitstreams pass every case they were run on:
  2.4 million shots at d = 3, 5, 7 and d = 11 (2 rounds per decode), p = 0.001 to 0.01
  (`results/hw/card_par/`, `results/hw/par_d7/`, `results/hw/par_d11r2/`). Over the whole
  project the card decoded about 10.2 million shots in 372 runs with 0 mismatches.
- **Before hardware.** Every design change was first checked in g++ (the kernel source
  compiled as ordinary C++) against the golden outputs on every shot, then in Vitis HLS
  C simulation and C/RTL co-simulation (200 shots), and only then built.
- **Time.** For v9c it is the kernel time measured on the card for one call over all shots, divided
  by the number of shots. Per round = per shot / d. The tail (p99.9) is estimated from
  each shot's work counted on the card × the case's measured cycles per unit of work.
  The parallel kernel counts its own state-machine cycles for every shot, so its mean
  and tail are measured directly; its wall time (launch and I/O included) is reported
  as well.
- **Accuracy** is scored on the same shots for every decoder: the fraction of shots whose
  predicted logical flip differs from the true one recorded by Stim.
- **Resources** are from the routed design (Vivado, kernel only), not HLS estimates;
  the HLS estimates were 2.3–4.5× too high.

**Experimental setup.** Every result follows the same steps (exact commands in the
folder's `README.md`):

1. **Data:** Stim [9] (`python/gen_data.py`) generates the surface-code circuit with
   circuit-level noise p on every operation, d rounds (2 for the d = 11 window), a fixed
   seed (5698), and writes the decoding graph, the shots and the true answers; PyMatching
   decodes the same shots.
2. **Golden outputs:** the C++ reference decoder (and `tools/par_model.cpp` for the
   parallel design) decodes every shot.
3. **Software check:** the kernel source compiled with g++ must match on every shot.
4. **HLS:** Vitis HLS 2023.1 C simulation, synthesis and C/RTL co-simulation on the Open
   Cloud Testbed build VM; part `xcu280-fsvh2892-2L-e`.
5. **Bitstream:** `v++` 2023.1 links the kernel into the U280 platform
   `xilinx_u280_gen3x16_xdma_1_202211_1` at the target clock (300 MHz for v9c, 250 MHz
   for the parallel design; `v++` lowers it if timing fails).
6. **Card run:** the XRT host on the FPGA node (XRT 2.15) runs all shots of a case in one
   kernel call, reads the predictions and counters back and compares every prediction
   with the golden output. Time per shot = kernel time / shots; per round = per shot / d.
7. **CPU baseline:** the same decoder source and PyMatching on one core of an Apple M3
   laptop, same shots.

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
105 at d = 5, and 68 at d = 7 after the rework of section 6 (68 again for the d = 11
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

### 4.6 Design trade-offs: area against speed (Pareto graph)

![Figure 4](figures/fig_pareto.png)

*Figure 4. Every design measured on the card, p = 0.003: chip area (the design's
largest routed resource: BRAM for v9c, LUTs for the parallel design) against mean time
per round. Arrows go from v9c to the parallel design for the same code.*

| Trade-off | Sequential v9c | Parallel |
|---|---|---|
| Speed (mean per round, d = 5) | 0.37 µs | 0.037 µs |
| Worst case (p99.9 per round, d = 5) | 2.19 µs | 0.20 µs |
| Area | 11.4% (BRAM-bound, same for every d ≤ 11) | 0.9% (d = 3) to 9.0% (d = 7) of LUTs |
| Flexibility | One bitstream for any d ≤ 17 and any noise model (graph loaded at run time) | One bitstream per code and noise rate (graph wired in) |
| Build time | About 2 hours | 2 to 9 hours, growing with d |
| Largest code on the card | d = 17 | d = 7 whole; d = 11 in 2-round windows |

For a fixed code the parallel design is better on both axes of Figure 4: faster and
smaller at every d, so v9c is not on the Pareto front for speed and area. What v9c buys
is flexibility: one bitstream serves every code size and noise model, which matters while
the hardware and noise are still changing. The optimizations behind both designs are
listed in section 5.

## 5. HLS optimizations: what worked and what did not

Besides restructuring the algorithm, both designs depend on HLS directives, memory
choices and build settings. Each change below was checked bit-exact against the golden
outputs before it was kept. Cycle and II figures for v1 to v9c come from HLS synthesis
and C/RTL co-simulation (`results/hw/synth_v7_v9/`); everything else is routed or
measured on the card.

### 5.1 Sequential decoder (v9c)

**What worked:**

- **`PIPELINE II=1` on every inner loop** (growth, frontier scan, merges, compaction,
  cleanup). v5 brought the last three slow loops to II = 1 (19.0 → 13.4 µs per shot at
  d = 11, p = 0.001).
- **`DEPENDENCE inter false`, only where provably safe.** HLS assumes that two writes to
  the same array may collide and lengthens the II. For example, the growth step writes
  `support[e]` for distinct edges, because every edge enters the frontier at most once.
  In v9c the same directive on the growth step's append-only lists, with two edges taken
  per step, brought that loop from II = 2 to 1.
- **Restructuring read-modify-write recurrences** so they pipeline. Cluster compaction
  became two passes: one writes owner positions, the second only reads them.
- **Fixed edge slots with `ARRAY_PARTITION dim=2 complete`.** Every detector's edges sit in
  12 fixed slots, each its own memory, so all 12 are read in one clock (12 lanes).
- **Banked frontier (`ARRAY_PARTITION cyclic`).** The frontier list is split into 12
  banks, one memory each, so each bank gets exactly one write per step at a position fixed
  in hardware. This took the frontier loop from **II = 12 to II = 1**, the largest single
  gain between v8 and v9c.
- **Replicated state in true dual-port RAM (`BIND_STORAGE type=ram_t2p`).** The state the
  12 lanes read (support, parent, active) is kept in 6 copies, each with 2 ports, giving
  12 read ports. Every write updates all copies.
- **Burst I/O through the `m_axi` ports.** Shots are read and results written 64 at a time,
  and detector bits are unpacked one per cycle (v4: 20.8 → 19.0 µs per shot).
- **Breaking a long combinational chain.** v9 had a 12-deep chain of compares on a value
  carried between iterations of an II = 1 loop: 13.7 ns estimated, which fails 300 MHz.
  Computing the minimum as a tree within the step (v9c) brought it back to 2.85 ns.
- **Clock target.** v9c built at 350 MHz closed at 348.5 MHz (`v++` lowered it by 0.4%),
  6.87 µs per shot instead of 7.47 µs at 300 MHz: 8% faster, less than the 14% the clock
  alone would give, because the tighter target deepened some pipelines. 400 MHz was out of
  reach: the lane design's critical path stays at about 2.85 ns whatever the target.

**What did not work:**

- **Lanes without banking (v7, v8).** Reading 12 edge slots at once with 6 replicated RAMs
  still left the frontier loop at II = 12, because the 12 lanes appended to one list at
  positions known only at run time, so HLS serialized the writes. v8 took 14% *more*
  co-simulation cycles than v6 and doubled the LUT estimate. Banking (above) fixed it.
- **The peeling search stays at II = 6** (down from 8 by precomputing each node's grown-edge
  mask and inlining the helper). The rest is a true dependence: a node queued in one step
  can be taken off the queue in the next. No directive removes it; it needs several trees
  peeled at once (section 6).

### 5.2 Memory: BRAM, URAM or registers

| Design | Where the state lives | Why |
|---|---|---|
| Sequential v9c | **BRAM**: 208 blocks (11.4%) for d ≤ 11, 691 (38.0%) for d ≤ 17; HLS placed one small array in 1 URAM | The graph is loaded at run time, so it needs real memory sized for the largest code. The 12 lanes need many independent ports, which small 36 Kb BRAMs give (6 copies × 2 ports); the 288 Kb URAM blocks have fewer, wider ports and would waste most of their capacity on these small replicated arrays |
| Parallel | **Registers**: every node's label, parity and growth state is fully partitioned into flip-flops (`ARRAY_PARTITION complete` with `UNROLL`); only 2–6 BRAM, for I/O buffers | Every node and edge must be read and written in the same clock, which only registers allow. 41,529 flip-flops at d = 7 (1.7% of the chip) |

**URAM was not explored deliberately**, and it is the main untried option. The d ≤ 17
sequential build is where it would matter: its larger BRAM arrays dropped the clock from
300 to 223.8 MHz (section 6). The large single-port arrays, such as the graph's edge
table, could move to URAM (`BIND_STORAGE type=ram_2p impl=uram`), leaving BRAM for the
replicated lane state; whether this recovers the clock is untested.

### 5.3 Parallel decoder

**What worked:**

- **`ARRAY_PARTITION complete` and `UNROLL`** on all per-node and per-edge arrays and
  loops: the generated graph becomes one circuit per node and edge.
- **`INLINE off` on 16 slice modules** (`gen_par_graph.py --modules --chunks 16`). With
  everything inlined into one function, HLS ran out of memory at 79 GB on d = 7. Keeping
  16 slices as separate modules cut it to 24 GB, and HLS finished.
- **Registering one global OR** ("did any node join this forest level?"). At d = 5 every
  failing path ran through it. One extra cycle per forest raised the routed clock from
  213.7 to 250 MHz (d = 3: 300 → 346.5 MHz).
- **Removing chip-wide logic instead of fighting it in placement.** Unit-step growth
  (`-DPAR_UNIT`) removes the global minimum over all edges, and narrow labels (`--narrow`,
  9 bits instead of 16 at d = 7) shrink every comparator. Together they cut the d = 7 HLS
  estimate from 841,222 to 477,475 LUTs and let it route (section 6).
- **Lowering the clock target.** At d = 5 routing failed at a 300 MHz target, and at 275 MHz
  `v++` lowered the clock to 250.6 MHz; a 250 MHz target met timing. The d = 11 window met
  its 250 MHz target.

**What did not work:**

- **Pipelining the state machine at II = 1 for large graphs.** At d = 7 the II = 1
  schedule did not converge in HLS, so the final designs use `-DPAR_NOPIPE`, which takes
  2–3 clocks per step. This, with the 133.4 MHz clock, is why d = 7 is only 2.7× faster
  than v9c instead of about 10×.
- **Vivado placement strategies for d = 7** (the SSI "spread logic" implementation
  strategies). The first d = 7 design used 16% of the LUTs, but the tools packed it into one die
  at 61% and routing failed (congestion level 7) under every strategy. All logic sat in
  one flattened state machine, so spreading could not split it. Only the design changes
  above fixed it.
- **A 3-round d = 11 window**: routing failed under both link strategies tried.
- **HLS estimates as a guide**: routed LUTs were 2.3–4.5× lower than estimated, and clocks
  were off in both directions (d = 7: 228.6 MHz estimated, 133.4 MHz routed), so every
  decision above was checked on a routed build.

## 6. What limits each design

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

## 7. Lessons learned

- **What worked:** checking every answer against a reference at every stage (g++, HLS
  simulation, card) caught bugs early, so the card runs had no surprises in correctness;
  the on-card counters showed exactly where time went and drove the 334× speed-up.
- **What surprised me:**
  - the limit was wiring, not logic: the first d = 7 parallel design used 16% of the
    LUTs but could not be routed, because the tools packed it into one die;
  - one chip-wide signal set the clock: registering a single global OR took d = 5 from
    213.7 to 250 MHz;
  - HLS estimates were 2.3–4.5× too high on LUTs and wrong in both directions on clock;
  - the one-worker FPGA design is only about as fast as a laptop core: the speed comes
    from parallelism, not from being on an FPGA.
- **What I would do differently:**
  - give every node its own control from the start, as Helios [12] does, instead of one
    central state machine, to avoid chip-wide wires;
  - take a small design all the way to a routed bitstream early instead of trusting
    estimates;
  - plan around build time: d = 7 took 2 hours of HLS and 7 hours of linking, and needed
    up to 79 GB of memory before the design was split; in total about 110 build-hours
    are logged for about 8 minutes of decoding on the card.

## 8. Conclusions and future work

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

**Rest of the term.** The project is complete: both designs and all results are in the
repository, and the demo with Prof. Leeser was held on December 18 (all three final
bitstreams run live on a U280 in the Open Cloud Testbed).

**With more time.** Joining the d = 11 windows over long runs with a buffer region [4] and
measuring the accuracy cost; a per-node module instantiated in a loop instead of generated straight-
line code, so HLS can build d ≥ 11; a tiled parallel design for d = 17; several shots in
flight for throughput; URAM for the large arrays of the d ≤ 17 sequential build, to
recover its clock (section 5.2); and an on-chip sequential unit next to the parallel one to reach
MWPM accuracy without a CPU, as Micro Blossom does with an ARM core.

## 9. Inputs, outputs and how to run

**Repository:** https://github.com/bopardikarsoham/EECE5698, branch `final-report`,
folder `final report/`. The folder's `README.md` has the exact commands for every step;
in summary:

| Step | Machine | Tool | Time |
|---|---|---|---|
| Software check of both decoders | Any (g++, make) | `make check_all`, `make kernel_csim` | 1 min |
| New data (optional; seed fixed) | Any (Python 3.10+, Stim 1.16, PyMatching 2.4) | `python/gen_data.py` | minutes |
| Sequential bitstream | OCT build VM, Vitis 2023.1 | `hls/hw_session.sh bitstream` | 2 h |
| Parallel bitstream (d = 7, d = 11 window) | Build machine, Vitis 2023.1, 24 GB RAM | `hls/build_par_final.sh <case> <name>` | 3.5–9 h |
| Card run | OCT FPGA node, XRT 2.15 | `build/host` (v9c) or `build/par_host` (parallel) | seconds |
| Figures | Any (Python) | `python/plot_final.py` | seconds |

**Inputs.** All input data are simulated with Stim [9]; there is no external dataset.
Each test case is a directory: `graph.txt` (the decoding graph: one line per edge with
its two detectors, weight and whether it flips the logical bit), `dets.bin` (the shots,
one bit per detector), `obs.bin` (the true logical flips), `pymatching_pred.bin`,
`meta.json` (code, d, rounds, p, seed, sizes), and the golden outputs (`expected_pred.bin`
or `sw_pred.bin` from the reference decoder, `par_expected.bin` for the parallel design).
The cases used for the card runs are in the repository (`tests/cases/`,
`tests/par_cases/`): https://github.com/bopardikarsoham/EECE5698/tree/final-report/final%20report/tests.
Larger cases (up to 1,000,000 shots) are regenerated identically from the fixed seed.

**Outputs.** The card writes one predicted logical flip per shot (plus per-stage counters
for v9c and a cycle count per shot for the parallel design). The host prints `PASS` only
if every prediction equals the golden output, then the time per shot and, for the
parallel design, the mean, p99, p99.9 and maximum cycles per shot.

**Bitstreams** (about 50 MB each): folder `final report/bitstreams/`,
https://github.com/bopardikarsoham/EECE5698/tree/final-report/final%20report/bitstreams (`v9c_bit.xclbin`,
`v9c_big.xclbin`, `par_d3p003.xclbin`, `par_d5c250.xclbin`, `opt_d7.xclbin`,
`d11r2.xclbin`).

## 10. Where the code and data come from

All decoder, kernel, host, testbench and analysis code was written for this project.
External tools and libraries, unmodified: Stim [9, 18], PyMatching [7, 8, 17], NumPy and
Matplotlib, AMD Vitis HLS / Vitis 2023.1 and XRT 2.15 (the host follows the standard XRT
native-API pattern), and the U280 platform `xilinx_u280_gen3x16_xdma_1_202211_1`.
All input data are simulated with Stim. The hardware is the Open Cloud Testbed's U280 [16].
All figures are my own plots of my own measurements.

## 11. Use of AI

I used Claude in the final project. It helped me with setup, debugging, explaining
concepts and checking my work. I planned the designs, wrote the observations, and
decided what to try.

## 12. References

[1] A. G. Fowler, M. Mariantoni, J. M. Martinis, and A. N. Cleland, "Surface codes: Towards practical large-scale quantum computation," *Phys. Rev. A*, vol. 86, Art. no. 032324, 2012.
[2] B. M. Terhal, "Quantum error correction for quantum memories," *Rev. Mod. Phys.*, vol. 87, pp. 307–346, 2015.
[3] F. Battistel *et al.*, "Real-time decoding for fault-tolerant quantum computing: Progress, challenges and outlook," *Nano Futures*, vol. 7, Art. no. 032003, 2023.
[4] L. Skoric, D. E. Browne, K. M. Barnes, N. I. Gillespie, and E. T. Campbell, "Parallel window decoding enables scalable fault tolerant quantum computation," *Nature Commun.*, vol. 14, Art. no. 7040, 2023.
[5] N. Delfosse and N. H. Nickerson, "Almost-linear time decoding algorithm for topological codes," *Quantum*, vol. 5, Art. no. 595, 2021.
[6] S. Huang, M. Newman, and K. R. Brown, "Fault-tolerant weighted union-find decoding on the toric code," *Phys. Rev. A*, vol. 102, Art. no. 012419, 2020.
[7] O. Higgott, "PyMatching: A Python package for decoding quantum codes with minimum-weight perfect matching," *ACM Trans. Quantum Comput.*, vol. 3, no. 3, Art. no. 16, 2022.
[8] O. Higgott and C. Gidney, "Sparse blossom: Correcting a million errors per core second with minimum-weight matching," *Quantum*, vol. 9, Art. no. 1600, 2025.
[9] C. Gidney, "Stim: A fast stabilizer circuit simulator," *Quantum*, vol. 5, Art. no. 497, 2021.
[10] P. Das *et al.*, "AFS: Accurate, fast, and scalable error-decoding for fault-tolerant quantum computers," in *Proc. IEEE Int. Symp. High-Performance Comput. Archit. (HPCA)*, 2022, pp. 259–273.
[11] N. Liyanage, Y. Wu, A. Deters, and L. Zhong, "Scalable quantum error correction for surface codes using FPGA," in *Proc. IEEE Int. Conf. Quantum Comput. Eng. (QCE)*, 2023, pp. 916–927.
[12] N. Liyanage, Y. Wu, S. Tagare, and L. Zhong, "FPGA-based distributed union-find decoder for surface codes," *IEEE Trans. Quantum Eng.*, vol. 5, 2024.
[13] B. Barber *et al.*, "A real-time, scalable, fast and resource-efficient decoder for a quantum computer," *Nature Electron.*, vol. 8, p. 84, 2025.
[14] Y. Wu, N. Liyanage, and L. Zhong, "Micro Blossom: Accelerated minimum-weight perfect matching decoding for quantum error correction," in *Proc. ACM Int. Conf. Archit. Support Program. Lang. Oper. Syst. (ASPLOS)*, 2025, pp. 639–654.
[15] AMD, *Vitis High-Level Synthesis User Guide* (UG1399), v2023.1. [Online]. Available: https://docs.amd.com/r/2023.1-English/ug1399-vitis-hls (accessed Dec. 7, 2026).
[16] Open Cloud Testbed (OCT), hosted on CloudLab. [Online]. Available: https://www.cloudlab.us (accessed Dec. 7, 2026).
[17] O. Higgott *et al.*, *PyMatching* (software), v2.4. [Online]. Available: https://github.com/oscarhiggott/PyMatching (accessed Dec. 12, 2026).
[18] C. Gidney, *Stim* (software), v1.16. [Online]. Available: https://github.com/quantumlib/Stim (accessed Dec. 12, 2026).
[19] AMD, *XRT: Xilinx Runtime documentation*. [Online]. Available: https://xilinx.github.io/XRT/ (accessed Dec. 12, 2026).
