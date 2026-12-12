#!/bin/bash
# build_par_final.sh - builds the final parallel bitstreams (d = 7, and d = 11 decoded
# 2 rounds at a time) exactly as they were built for the card runs in the report.
#
#   hls/build_par_final.sh <case_dir> <name> [mhz]      run from the repository root
#
#   hls/build_par_final.sh tests/par_cases/surf_z_d7_p0.003_n100000   opt_d7
#   hls/build_par_final.sh tests/par_cases/surf_z_d11r2_p0.003_n100000 d11r2
#
# Steps: generate src/par/par_graph.h from <case_dir>/graph.txt (16 slice modules,
# narrow labels, boundary split into virtual nodes of 8 edges), run Vitis HLS to an .xo
# (PAR_FUSED + PAR_NOPIPE + PAR_UNIT, 250 MHz target), then v++ --link with the default
# strategy. Writes build/<name>.xo and build/<name>.xclbin. Needs Vitis / Vitis HLS 2023.1
# and the U280 platform. d = 7 took about 2 h of HLS and 7 h of linking (needs ~24 GB RAM);
# d = 11 (2 rounds) about 1 h and 2.5 h.
set -e
CASE=${1:?usage: build_par_final.sh <case_dir> <name> [mhz]}
NAME=${2:?usage: build_par_final.sh <case_dir> <name> [mhz]}
MHZ=${3:-250}
PLATFORM=/opt/xilinx/platforms/xilinx_u280_gen3x16_xdma_1_202211_1/xilinx_u280_gen3x16_xdma_1_202211_1.xpfm

python3 python/gen_par_graph.py "$CASE/graph.txt" --out src/par/par_graph.h \
    --modules --chunks 16 --narrow --split-boundary 8
mkdir -p build
cat > build/$NAME.tcl <<EOF
open_project -reset build/${NAME}_hls
set_top par_decoder
add_files src/par/par_decoder.cpp -cflags "-D PAR_FUSED -D PAR_NOPIPE -D PAR_UNIT -I src/par"
open_solution -reset -flow_target vitis solution
set_part xcu280-fsvh2892-2L-e
create_clock -period ${MHZ}MHz -name default
config_dataflow -strict_mode warning
config_rtl -deadlock_detection sim
config_interface -m_axi_conservative_mode=1
config_interface -m_axi_addr64
config_interface -m_axi_auto_max_ports=0
config_export -format xo -ipname par_decoder -output build/$NAME.xo
csynth_design
export_design
exit
EOF
vitis_hls -f build/$NAME.tcl
v++ -t hw --platform $PLATFORM --kernel_frequency $MHZ \
    --link build/$NAME.xo -o build/$NAME.xclbin
echo "built build/$NAME.xclbin (the link summary gives the clock v++ reached)"
