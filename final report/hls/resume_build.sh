#!/bin/bash
# resume_build.sh <name> <mhz> <ckpt-dir> [defines]  -- on a fresh build VM.
# Continues a parallel-decoder build from the furthest saved point:
#   bitstream saved   -> nothing to do
#   routed design     -> v++ --link --reuse_impl (writes the bitstream only, minutes)
#   HLS output (.xo)  -> v++ --link (skips HLS, hours saved)
#   nothing           -> full build (HLS + link)
# <ckpt-dir> is results/hw/ckpt/<name> copied to the VM; run from a copy of the repo
# with the matching graph in src/par/par_graph.h.
set -e
N=$1; MHZ=$2; C=$3; DEFS=$4
PF=/opt/xilinx/platforms/xilinx_u280_gen3x16_xdma_1_202211_1/xilinx_u280_gen3x16_xdma_1_202211_1.xpfm
mkdir -p build
if [ -f $C/build/$N.xclbin ]; then echo "bitstream already saved: $C/build/$N.xclbin"; exit 0; fi
XO=$C/build/$N.xo
if [ ! -f $XO ]; then
  echo "no .xo saved: running HLS"
  v++ -t hw --platform $PF -k par_decoder --kernel_frequency $MHZ -D PAR_FUSED $DEFS -I src/par \
      --compile -o build/$N.xo src/par/par_decoder.cpp
  XO=build/$N.xo
fi
DCP=$(find $C -name "*_routed.dcp" -path "*impl_1*" | head -1)
if [ -n "$DCP" ]; then
  echo "routed design saved: making the bitstream from $DCP"
  v++ -t hw --platform $PF --kernel_frequency $MHZ --link $XO --reuse_impl $DCP -o build/$N.xclbin
else
  v++ -t hw --platform $PF --kernel_frequency $MHZ --vivado.synth.jobs 8 --vivado.impl.jobs 8 \
      --link $XO -o build/$N.xclbin
fi
echo "built build/$N.xclbin"
