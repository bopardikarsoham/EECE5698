# spread_slr.tcl: place_design pre-hook. Splits the decoder kernel's logic over the three
# dynamic-region SLR pblocks (largest-first, least-loaded SLR) so it cannot pack into one SLR.
proc luts {c} { return [llength [get_cells -quiet -hierarchical -filter "NAME =~ $c/* && IS_PRIMITIVE && REF_NAME =~ LUT*"]] }
proc kids {c} { return [get_cells -quiet -filter {IS_PRIMITIVE == 0} "$c/*"] }
set work [list level0_i/ulp/par_decoder_1/inst/grp_decode_fused_fu_461]
set total [luts [lindex $work 0]]
set leaves {}
# expand any block holding more than 1/8 of the logic into its children
while {[llength $work]} {
  set c [lindex $work 0]; set work [lrange $work 1 end]
  set n [luts $c]; set ks [kids $c]
  if {$n > $total/8 && [llength $ks] > 1} { foreach k $ks { lappend work $k } } else { lappend leaves [list $c $n] }
}
set leaves [lsort -integer -decreasing -index 1 $leaves]
puts "SPREAD: total $total LUTs, [llength $leaves] blocks"
set pbs [list pblock_dynamic_SLR1 pblock_dynamic_SLR0 pblock_dynamic_SLR2]
set load [dict create pblock_dynamic_SLR0 0 pblock_dynamic_SLR1 0 pblock_dynamic_SLR2 0]
foreach e $leaves {
  lassign $e k n
  if {$n < 500} { continue }
  set best [lindex $pbs 0]
  foreach p $pbs { if {[dict get $load $p] < [dict get $load $best]} { set best $p } }
  add_cells_to_pblock [get_pblocks $best] $k
  dict incr load $best $n
  puts "SPREAD: $k ($n) -> $best"
}
puts "SPREAD: load $load"
