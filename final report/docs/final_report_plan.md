# Final report: instructor feedback and plan

## Feedback on Project Update 2 (Prof. Leeser)

> very nice report and very nice update. you should include the resource breakdown for
> your designs (number of LUTs, BRAM usage, ...) Are you using DSPs?
>
> For your final report bring your results together in fewer tables and include a table
> of resource utilization for your final design.

## 1. Resource utilization of every routed design

Routed, kernel only (Vivado `report_accelerator_utilization`). Percentages are of the
resources left to user kernels on the `xilinx_u280_gen3x16_xdma_1_202211_1` platform:
1,182,463 LUTs, 2,442,694 registers, 1,819 BRAM (36 Kb), 960 URAM, 9,020 DSP. All
numbers are in `results/resources_all.csv`, with the report each comes from.

| Design | Graph | Max d | Clock (MHz) | LUT | LUT as memory | Registers | BRAM (36 Kb) | URAM | DSP | On the card |
|---|---|---|---|---|---|---|---|---|---|---|
| v2 | loaded at run time | 11 | 300 | 10,526 (0.89%) | 1,249 | 12,002 | 96 | 0 | 4 | yes |
| v6 | loaded at run time | 11 | 300 | 12,104 (1.03%) | 1,311 | 13,551 (0.56%) | 114 (6.3%) | 1 | 6 | yes |
| **v9c** | loaded at run time | 11 | 300 | **22,033 (1.87%)** | 2,155 | 18,214 (0.75%) | **208 (11.4%)** | 1 | **6 (0.07%)** | yes |
| v9c | loaded at run time | 11 | 348.5 | 21,930 (1.86%) | 2,271 | 19,230 (0.79%) | 208 (11.4%) | 1 | 6 | yes |
| v9c, large limits | loaded at run time | 17 | 223.8 | 22,559 (1.91%) | 1,498 | 18,528 (0.76%) | 691 (38.0%) | 0 | 6 | yes |
| parallel | wired in | 3 | 346.5 | 10,465 (0.88%) | 660 | 5,601 (0.23%) | 2 (0.11%) | 0 | 0 | not yet |
| **parallel** | wired in | 5 | 250 | **52,456 (4.44%)** | 750 | 18,393 (0.75%) | 4 (0.22%) | 0 | **0** | not yet |

What the table shows:

- **The sequential decoder is limited by BRAM, not logic.** It keeps the graph and the
  per-node and per-edge state in on-chip RAM, so BRAM grows with the largest graph it
  must hold (208 blocks for d ≤ 11, 691 for d ≤ 17) while LUTs stay at about 22k.
- **The parallel decoder is the opposite.** Its state lives in registers and its graph
  is wires, so BRAM stays at 2–4 blocks (the input and output buffers) and LUTs grow
  with the number of edges: 134 per edge at d = 3 (78 edges), 104 at d = 5 (502).

## 2. DSPs: what the 6 are for

The decoder itself uses **no DSPs**: union-find only adds, compares and follows pointers.
The parallel design uses 0.

The sequential kernel's 6 DSPs are three multipliers in its **input and output address
arithmetic** (HLS: `mul_25ns_28s_53` 2 DSP, `mul_32s_28s_32` 3 DSP, `mul_7ns_12s_12`
1 DSP; `results/hw/synth_v7_v9/v9c/hls_prj/sol1/syn/report/qec_decoder_csynth.rpt`).
They multiply by `det_words`, the number of 32-bit words per shot, which depends on the
graph loaded at run time, so HLS cannot turn them into shifts
(`src/kernel/qec_decoder.cpp`: `s0 * det_words`, `nb * det_words`, `t * det_words`).
A fixed stride of `MAX_DET_WORDS` words per shot would remove them, at the cost of
moving padded data.

## 3. Fewer tables

The Update 2 report has 13 tables. Plan for the final report:

1. **Designs and resources**: the table above, cut to the final designs (v9c at 300 and
   348.5 MHz, v9c with large limits, and the parallel design), with clock and timing.
2. **Latency against d**: one table, rows d = 3 … 17, columns for v9c (measured mean
   and p99.9 per round) and the parallel design (on the card, once measured), at
   p = 0.001 and 0.003.
3. **Accuracy**: union-find vs PyMatching logical errors (the 1-million-shot sweep),
   with the parallel design's errors on the same shots.
4. **Against published decoders**: one table with latency per round, LUTs, clock and
   whether the graph is fixed, for ours, Helios, Collision Clustering and Micro Blossom.

The version history (v1 → v9c) moves to one sentence plus a small figure, and the
per-stage cycle breakdown to one table or a stacked bar.
