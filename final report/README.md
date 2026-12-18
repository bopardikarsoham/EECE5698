# Bopardikar: Union-Find Quantum Error Decoder on the Alveo U280 (Final Report)

EECE 5698, Soham Bopardikar. The report is [`Bopardikar_Final_Report.md`](Bopardikar_Final_Report.md); the slides are
`Bopardikar_Final_Presentation.pptx`. `Bopardikar_Preliminary_Report.md` is the earlier
version of the report, before the section on HLS optimizations was added.

Two union-find surface-code decoders written in C++ for Vitis HLS, run on an AMD Alveo
U280: a sequential decoder (v9c, code distance d = 3 to 17) and a parallel decoder with
one unit per node and edge (d = 3, 5, 7, and d = 11 decoded 2 rounds at a time). Every
card run matched the C++ reference decoder bit for bit.

**Status: done.** Section 8 of the report lists what I would do with more time.

## How to run

All commands run from this folder.

### 1 Tools and settings

| Item | Value |
|---|---|
| FPGA board | AMD Alveo U280, Open Cloud Testbed (CloudLab) |
| Platform | `xilinx_u280_gen3x16_xdma_1_202211_1` (part `xcu280-fsvh2892-2L-e`) |
| Hardware tools | Vitis HLS and Vitis (`v++`) 2023.1; XRT 2.15 on the FPGA node |
| Clocks | v9c: 300 MHz (d ≤ 11), 223.8 MHz (d ≤ 17 build). Parallel: d = 3 300 MHz, d = 5 250 MHz, d = 7 133.4 MHz (asked 250, lowered by `v++`), d = 11 window 250 MHz |
| Kernels | `qec_decoder` (`src/kernel/qec_decoder.cpp`, v9c) and `par_decoder` (`src/par/par_decoder.cpp`, parallel) |
| Software | g++ or clang (C++17); Python 3.10+ with `requirements.txt` (Stim 1.16, PyMatching 2.4, NumPy, Matplotlib) |

### 2 Inputs, golden outputs and bitstreams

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
  `python/gen_data.py` (see "Data, accuracy and CPU comparison" below); the seed is fixed (5698), so they are identical.
- **Output.** The card writes one predicted logical flip per shot (plus per-stage
  counters for v9c and a step count per shot for the parallel design). The host compares
  every prediction with the golden output and prints `PASS` only if all of them match.
- **Bitstreams** (`.xclbin`, about 50 MB each): the `bitstreams/` subfolder of this folder,
  https://github.com/bopardikarsoham/EECE5698/tree/final-report/final%20report/bitstreams
  (`v9c_bit.xclbin` sequential d ≤ 11, `v9c_big.xclbin` sequential d ≤ 17,
  `par_d3p003.xclbin`, `par_d5c250.xclbin`, `opt_d7.xclbin` and `d11r2.xclbin` parallel).
  They can also be rebuilt with the commands below.

### 3 Software check (any machine, about 1 minute)

```bash
make check_all      # reference decoder vs golden outputs:  check_all: 4 / 4 cases PASS
make kernel_csim    # the v9c kernel source compiled with g++:  kernel_tb: 4 / 4 cases PASS
```

### 4 Sequential design (v9c): bitstream and card run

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

### 5 Parallel design: d = 7 and d = 11 (2 rounds per decode)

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

### 6 Data, accuracy and CPU comparison (Python and g++)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python python/gen_data.py --code surf_z --d 11 --rounds 2 --p 0.003 --shots 100000 --out data/surf_z_d11r2_p0.003_n100000
.venv/bin/python python/sweep.py --codes surf_z --ds 5 7 9 11 --ps 0.003 0.005 --shots 1000000 --out results/sweep_1m.csv
make build/sw/kernel_tb && ./build/sw/kernel_tb --time --per-shot 100000 tests/par_cases/surf_z_d7_p0.003_n100000
.venv/bin/python python/plot_final.py                # writes the figures to final/figures/ (copied into figures/ here)
```

The CPU numbers in section 4.5 of the report come from the last g++ command (Apple M3, one core) and
PyMatching's `decode_batch`; they are listed in `results/cpu_compare_m3.txt`.

## Files

| Path | What it is |
|---|---|
| `src/uf_core.h`, `src/golden.cpp` | Reference union-find decoder; writes the golden outputs |
| `src/uf_fast.h`, `src/kernel/qec_decoder.cpp` | Sequential FPGA decoder (v9c) and its HLS kernel |
| `src/par/par_decoder.cpp`, `src/par/par_tb.cpp` | Parallel HLS kernel (`-D PAR_FUSED -D PAR_NOPIPE -D PAR_UNIT` for d = 7 and 11) and testbench |
| `src/host/host.cpp`, `src/host/par_host.cpp` | XRT host programs; check every shot against the golden output |
| `python/gen_data.py` | Stim simulation: graph, shots, true answers, PyMatching predictions |
| `python/gen_par_graph.py` | Writes the graph wired into the parallel kernel (`src/par/par_graph.h`) |
| `tools/par_model.cpp` | Cycle model of the parallel decoder; writes `par_expected.bin` |
| `hls/hw_session.sh`, `hls/build_par_hw.sh`, `hls/build_par_final.sh` | Bitstream builds and card runs |
| `python/sweep.py`, `python/score.py` | Accuracy against PyMatching |
| `python/plot_final.py` | Figures in `figures/` |
| `results/resources_all.csv` | Routed resources of every design |
| `results/hw/` | Card logs, routed utilization and timing reports of every bitstream |
| `results/cpu_compare_m3.txt` | CPU against FPGA timing |
| `results/sweep_1m.csv` | Accuracy, 1 million shots per point |

## Code not written by me

Stim, PyMatching, NumPy and Matplotlib; AMD Vitis HLS / Vitis 2023.1 and XRT; the U280
platform. All decoder, kernel, host, testbench and analysis code was written for this
project.

## Use of AI

I used Claude in the final project. It helped me with setup, debugging, explaining
concepts and checking my work. I planned the designs, wrote the observations, and
decided what to try.
