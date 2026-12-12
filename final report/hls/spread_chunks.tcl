# spread_chunks.tcl: place_design pre-hook (needs the kernel synthesized with
# FLATTEN_HIERARCHY none). Pins the flood_c<i> / bfs_c<i> slice modules (slice i = node
# range i of 16) to SLR0 / SLR1 / SLR2 in contiguous ranges, so the kernel is forced to
# spread over the three SLRs and only neighbouring slices cross an SLR boundary. All other
# kernel logic stays free and is pulled next to the slices it connects to.
set map {0 0 1 0 2 0 3 0 4 0 5 1 6 1 7 1 8 1 9 1 10 1 11 2 12 2 13 2 14 2 15 2}
set n 0
set load [dict create 0 0 1 0 2 0]
foreach c [get_cells -quiet -hierarchical -filter {IS_PRIMITIVE == 0 && NAME =~ level0_i/ulp/par_decoder_1/*}] {
  set leaf [lindex [split $c /] end]
  if {[regexp {(flood|bfs)_c([0-9]+)_fu_} $leaf -> kind idx]} {
    set s [dict get $map $idx]
    add_cells_to_pblock [get_pblocks pblock_dynamic_SLR$s] $c
    set k [llength [get_cells -quiet -hierarchical -filter "NAME =~ $c/* && IS_PRIMITIVE && REF_NAME =~ LUT*"]]
    dict incr load $s $k
    incr n
  }
}
puts "SPREADC: pinned $n slice modules, LUTs per SLR: $load"
if {$n == 0} { puts "SPREADC: no slice modules found (kernel flattened?)" }
